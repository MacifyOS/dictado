"""D-Bus service on the session bus: dictation, live transcription and files.

GLib runs the main loop; long work happens on threads and every reply or
signal is sent back on the main loop with ``GLib.idle_add``.
"""

from __future__ import annotations

import logging
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import Any

import gi
from gi.repository import Gio, GLib

from dictado import config as config_mod
from dictado.audio import decode_file
from dictado.core.files import file_transcript_path, transcript_path
from dictado.core.pcm import RATE, Audio
from dictado.desktop import updates
from dictado.desktop.bus import BUS_NAME, ERROR, INTERFACE, OBJECT_PATH, introspection_xml
from dictado.desktop.notifications import Notifier
from dictado.engine import Engine, speech_stamps
from dictado.services.dictation import Recorder, StreamingDictation, save_dictation
from dictado.services.files import transcribe_file
from dictado.services.live import LiveTranscription

log = logging.getLogger(__name__)

PROGRESS_STEP = 0.02
"""Minimum change in file progress worth a signal."""


class DictationState(StrEnum):
    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"


class TranscriptionState(StrEnum):
    IDLE = "idle"
    RECORDING = "recording"


def _dictation_stamps(audio: Audio) -> Any:
    return speech_stamps(audio, min_silence_ms=250, pad_ms=100)


class Service:
    def __init__(self, loop: Any, cfg: config_mod.Config | None = None) -> None:
        self.loop = loop
        self.cfg = cfg or config_mod.load()
        self.engine = Engine(self.cfg.languages, self.cfg.threads, self.cfg.detect_model)
        self.notifier = Notifier()
        self.conn: Any = None
        self.dictation = DictationState.IDLE
        self.transcription = TranscriptionState.IDLE
        self.model_ready = False
        self.recorder: Recorder | None = None
        self.stream: StreamingDictation | None = None
        self.live: LiveTranscription | None = None
        self._file_lock = threading.Lock()
        self._methods: dict[str, Callable[..., Any]] = {
            "StartDictation": self.start_dictation,
            "StopDictation": self.stop_dictation,
            "CancelDictation": self.cancel_dictation,
            "Toggle": self.toggle_dictation,
            "StartTranscription": self.start_transcription,
            "StopTranscription": self.stop_transcription,
            "ToggleTranscription": self.toggle_transcription,
            "TranscribeFile": self.transcribe_file,
            "GetStatus": self.get_status,
            "Quit": self.quit,
        }

    # -- D-Bus plumbing ---------------------------------------------------------
    def register(self, conn: Any) -> None:
        self.conn = conn
        node = Gio.DBusNodeInfo.new_for_xml(introspection_xml())
        conn.register_object(OBJECT_PATH, node.interfaces[0], self._on_call, self._on_get, None)

    def emit(self, name: str, signature: str, *args: Any) -> None:
        """Emit a signal; safe from any thread."""
        GLib.idle_add(_once(partial(self._emit, name, signature, *args)))

    def _emit(self, name: str, signature: str, *args: Any) -> None:
        if self.conn:
            variant = GLib.Variant(f"({signature})", args)
            self.conn.emit_signal(None, OBJECT_PATH, INTERFACE, name, variant)

    def _props(self) -> dict[str, Any]:
        live = self.live
        return {
            "Dictation": GLib.Variant("s", str(self.dictation)),
            "Transcription": GLib.Variant("s", str(self.transcription)),
            "TranscriptPath": GLib.Variant("s", str(live.path) if live else ""),
            "TranscriptionStarted": GLib.Variant("x", int(live.started * 1000) if live else 0),
            "ModelReady": GLib.Variant("b", self.model_ready),
        }

    def _on_get(self, *args: Any) -> Any:
        return self._props().get(args[-1])

    def _state_changed(self) -> None:
        if not self.conn:
            return
        self._emit("StateChanged", "ss", str(self.dictation), str(self.transcription))
        self.conn.emit_signal(
            None,
            OBJECT_PATH,
            "org.freedesktop.DBus.Properties",
            "PropertiesChanged",
            GLib.Variant("(sa{sv}as)", (INTERFACE, self._props(), [])),
        )

    def _on_call(
        self, _conn: Any, _sender: str, _path: str, _iface: str, method: str, params: Any, inv: Any
    ) -> None:
        handler = self._methods.get(method)
        if handler is None:
            inv.return_dbus_error(f"{ERROR}.UnknownMethod", method)
            return
        try:
            inv.return_value(handler(*params.unpack()))
        except Exception as e:
            log.exception("Error in %s", method)
            inv.return_dbus_error(ERROR, str(e))

    # -- models -----------------------------------------------------------------
    def preload(self) -> None:
        """Load the models in the background so the first dictation is fast."""

        def run() -> None:
            try:
                self.engine.model(self.cfg.dictation_model)
                if self.cfg.detect_model and len(self.cfg.languages) > 1:
                    self.engine.model(self.cfg.detect_model)
            except Exception as e:
                log.exception("Could not load the model")
                self.emit("Error", "s", f"Could not load the speech model: {e}")
                return
            self.model_ready = True
            GLib.idle_add(_once(self._state_changed))
            self.check_for_update()

        threading.Thread(target=run, name="preload", daemon=True).start()

    def check_for_update(self) -> None:
        """Once a day, tell the user when a new version is out. Never installs by itself."""
        if not self.cfg.check_updates or not updates.due():
            return
        try:
            release = updates.available()
        except Exception:
            log.info("Could not check for updates", exc_info=True)
            return
        if release:
            log.info("Dictado %s is available", release.version)
            self.notifier.send(
                f"Dictado {release.version} is available",
                "Open Dictado Settings to update.",
                icon="software-update-available-symbolic",
                on_click=_open_settings,
                button="Update…",
            )

    # -- dictation --------------------------------------------------------------
    def start_dictation(self) -> None:
        if self.dictation != DictationState.IDLE:
            return
        recorder = Recorder(self.cfg.mic_source, on_level=lambda lvl: self.emit("Level", "d", lvl))
        recorder.start()
        self.recorder = recorder
        self.stream = StreamingDictation(
            self.engine, recorder.audio, self.cfg.dictation_model, find_stamps=_dictation_stamps
        )
        self.stream.start()
        self.dictation = DictationState.RECORDING
        self._state_changed()

    def stop_dictation(self) -> None:
        if self.dictation != DictationState.RECORDING or not self.recorder:
            return
        audio = self.recorder.stop()
        stream, self.recorder, self.stream = self.stream, None, None
        self.dictation = DictationState.PROCESSING
        self._state_changed()
        threading.Thread(
            target=self._finish_dictation, args=(audio, stream), name="dictation", daemon=True
        ).start()

    def _finish_dictation(self, audio: Audio, stream: StreamingDictation | None) -> None:
        text, language = "", ""
        started = time.monotonic()
        try:
            if stream:
                result = stream.finish(audio)
            else:
                result = self.engine.transcribe(audio, self.cfg.dictation_model)
            text, language = result.text, result.language
            log.info(
                "Dictation of %.1fs ready %.1fs after stopping (%s)",
                audio.size / RATE,
                time.monotonic() - started,
                language,
            )
            if text and self.cfg.save_dictations:
                save_dictation(self.cfg.dictation_path, text)
        except Exception as e:
            log.exception("Dictation error")
            self.emit("Error", "s", str(e))

        def done() -> None:
            if text:
                self._emit("DictationText", "ss", text, language)
            self.dictation = DictationState.IDLE
            self._state_changed()

        GLib.idle_add(_once(done))

    def cancel_dictation(self) -> None:
        if self.recorder:
            self.recorder.stop()
            self.recorder = None
        if self.stream:
            self.stream.cancel()
            self.stream = None
        if self.dictation == DictationState.RECORDING:
            self.dictation = DictationState.IDLE
            self._state_changed()

    def toggle_dictation(self) -> None:
        if self.dictation == DictationState.RECORDING:
            self.stop_dictation()
        elif self.dictation == DictationState.IDLE:
            self.start_dictation()

    # -- live transcription -------------------------------------------------------
    def start_transcription(self) -> Any:
        if self.live:
            return GLib.Variant("(s)", (str(self.live.path),))
        path = transcript_path(self.cfg.transcripts_path)
        self.live = LiveTranscription(
            self.engine,
            {"mic": self.cfg.dictation_model, "system": self.cfg.transcription_model},
            path,
            mic_target=self.cfg.mic_source,
            labels={"mic": self.cfg.mic_label, "system": self.cfg.system_label},
            echo_filter=self.cfg.echo_filter,
            on_line=lambda who, text, t: self.emit(
                "TranscriptLine", "ssx", who, text, int(t * 1000)
            ),
            on_error=lambda msg: self.emit("Error", "s", msg),
        )
        self.live.start()
        self.transcription = TranscriptionState.RECORDING
        self._state_changed()
        self.notifier.send(
            "Recording and transcribing",
            "Your microphone and the system audio are being recorded. Let everyone know.",
            icon="media-record-symbolic",
            urgent=True,
        )
        return GLib.Variant("(s)", (str(path),))

    def stop_transcription(self) -> Any:
        live, self.live = self.live, None
        if not live:
            return GLib.Variant("(s)", ("",))
        self.transcription = TranscriptionState.IDLE
        self._state_changed()

        def finish() -> None:
            path = live.stop()
            self.notifier.send("Transcript saved", icon="document-save-symbolic", file=path)

        threading.Thread(target=finish, name="stop-live", daemon=True).start()
        return GLib.Variant("(s)", (str(live.path),))

    def toggle_transcription(self) -> None:
        if self.live:
            self.stop_transcription()
        else:
            self.start_transcription()

    # -- files ------------------------------------------------------------------
    def transcribe_file(self, path: str) -> Any:
        src = Path(path).expanduser()
        if not src.is_file():
            raise FileNotFoundError(f"No such file: {src}")
        out = file_transcript_path(src)
        out.touch()  # reserve the name so two requests never write the same .txt
        threading.Thread(target=self._transcribe_file, args=(src, out), daemon=True).start()
        return GLib.Variant("(s)", (str(out),))

    def _transcribe_file(self, src: Path, out: Path) -> None:
        last = 0.0

        def progress(fraction: float) -> None:
            nonlocal last
            if fraction - last >= PROGRESS_STEP or fraction >= 1.0:
                last = fraction
                self.emit("FileProgress", "sd", str(src), fraction)

        with self._file_lock:
            try:
                transcribe_file(
                    self.engine,
                    self.cfg.dictation_model,
                    src,
                    decode=decode_file,
                    out=out,
                    progress=progress,
                )
            except Exception as e:
                log.exception("Error transcribing %s", src)
                self.emit("Error", "s", f"{src.name}: {e}")
                return
        self.emit("FileDone", "ss", str(src), str(out))
        self.notifier.send(f"Transcribed {src.name}", icon="document-save-symbolic", file=out)

    # -- service ------------------------------------------------------------------
    def get_status(self) -> Any:
        return GLib.Variant("(a{sv})", (self._props(),))

    def quit(self) -> None:
        GLib.idle_add(_once(self.shutdown))

    def shutdown(self) -> bool:
        if self.stream:
            self.stream.cancel()
        if self.recorder:
            self.recorder.stop()
        if self.live:
            self.live.stop()
            self.live = None
        self.loop.quit()
        return GLib.SOURCE_REMOVE  # type: ignore[no-any-return]


def _open_settings() -> None:
    subprocess.Popen([sys.executable, "-m", "dictado", "settings"])


def _once(func: Callable[[], object]) -> Callable[[], bool]:
    """Wrap `func` for ``GLib.idle_add`` so it runs a single time."""

    def run() -> bool:
        func()
        return False

    return run


def _on_unix_signal(sig: int, handler: Callable[[], bool]) -> None:
    """Run `handler` on the main loop when the process receives `sig`."""
    try:
        gi.require_version("GLibUnix", "2.0")
        from gi.repository import GLibUnix

        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, sig, handler)
    except (ImportError, ValueError):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, handler)


EXTENSION_UUID = "dictado@dictado.dev"
EXTENSION_MARKER = (
    Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    / "dictado"
    / "extension-enabled"
)


def enable_extension_once(marker: Path = EXTENSION_MARKER) -> bool:
    """Turn on Dictado's GNOME Shell extension the first time the service runs.

    A system-wide install (the .deb) cannot enable an extension for each user,
    so the service does it once. If the user turns it off later, it stays off.
    Returns whether it was enabled now.
    """
    if marker.exists():
        return False
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    try:
        shell = Gio.Settings.new("org.gnome.shell")
    except Exception:
        log.debug("GNOME Shell settings unavailable", exc_info=True)
        return False
    enabled = list(shell.get_strv("enabled-extensions"))
    if EXTENSION_UUID in enabled:
        return False
    shell.set_strv("enabled-extensions", [*enabled, EXTENSION_UUID])
    disabled = [e for e in shell.get_strv("disabled-extensions") if e != EXTENSION_UUID]
    shell.set_strv("disabled-extensions", disabled)
    log.info("Enabled the GNOME Shell extension")
    return True


def serve() -> int:
    """Run the service until it is asked to quit or receives SIGINT/SIGTERM."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    config_mod.write_default()
    just_enabled = enable_extension_once()
    loop = GLib.MainLoop()
    service = Service(loop)

    def on_name(_conn: Any, name: str) -> None:
        log.info("Service %s ready", name)
        service.preload()
        if just_enabled:
            service.notifier.send(
                "Dictado is installed",
                "Log out and back in, then hold Super+J and speak.",
                icon="dev.dictado.Dictado",
            )

    def on_lost(_conn: Any, name: str) -> None:
        log.error("Could not own %s (is another instance running?)", name)
        loop.quit()

    Gio.bus_own_name(
        Gio.BusType.SESSION,
        BUS_NAME,
        Gio.BusNameOwnerFlags.NONE,
        lambda conn, _name: service.register(conn),
        on_name,
        on_lost,
    )
    for sig in (signal.SIGINT, signal.SIGTERM):
        _on_unix_signal(sig, service.shutdown)
    loop.run()
    return 0
