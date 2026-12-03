"""Dictado for Windows: tray icon, global shortcut, dictation and files."""

from __future__ import annotations

import logging
import os
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

from dictado import __version__, config
from dictado.core.pcm import RATE, Audio
from dictado.core.segmentation import SpeechStamp
from dictado.core.shortcut import Action, PushToTalk
from dictado.engine import Engine, speech_stamps
from dictado.services.dictation import Recorder, StreamingDictation, save_dictation
from dictado.services.files import transcribe_file
from dictado.windows.shortcut_spec import ShortcutError, parse

log = logging.getLogger(__name__)

MUTEX_NAME = "Local\\dev.dictado.Dictado"
LOG_FILE = config.CONFIG_DIR / "dictado.log"
RELEASES_PAGE = "https://github.com/MacifyOS/dictado/releases/latest"
MEDIA_PATTERNS = "*.mp3 *.m4a *.wav *.ogg *.opus *.flac *.mp4 *.mkv *.webm *.mov"


def decode(path: Path) -> Audio:
    """Any audio or video file → 16 kHz mono, with PyAV (no ffmpeg install needed)."""
    from faster_whisper import decode_audio

    audio: Audio = decode_audio(str(path), sampling_rate=RATE)
    return audio


def _stamps(audio: Audio) -> list[SpeechStamp]:
    return speech_stamps(audio, min_silence_ms=250, pad_ms=100)


class WindowsApp:
    def __init__(self) -> None:
        from dictado.windows.capture import MicCapture
        from dictado.windows.keyboard import ShortcutListener
        from dictado.windows.tray import Tray

        config.write_default()
        self.cfg = config.load()
        try:
            shortcut = parse(self.cfg.windows_shortcut)
        except ShortcutError:
            log.warning("Invalid windows_shortcut %r, using Ctrl+Win+J", self.cfg.windows_shortcut)
            shortcut = parse("ctrl+win+j")
        self.shortcut_label = shortcut.label()
        self.engine = Engine(self.cfg.languages, self.cfg.threads, self.cfg.detect_model)
        self.ptt = PushToTalk()
        self.state = "Starting…"
        self.busy = False
        self.recorder: Recorder | None = None
        self.stream: StreamingDictation | None = None
        self._mic = MicCapture
        self.listener = ShortcutListener(shortcut, self._on_press, self._on_release)
        self.tray = Tray(
            f"Dictado — {self.shortcut_label}",
            [
                ("Dictate", self._toggle),
                ("Transcribe File…", self._pick_files),
                None,
                ("Open Dictations", lambda: _open(self.cfg.dictation_path)),
                ("Settings", lambda: _open(config.CONFIG_FILE)),
                ("Check for Updates…", self._check_updates),
                None,
                ("Quit Dictado", self._quit),
            ],
            status=lambda: f"Dictado {__version__} — {self.state}",
        )

    # -- lifecycle --------------------------------------------------------------------
    def run(self) -> int:
        self.tray.run(self._started)
        return 0

    def _started(self) -> None:
        self.listener.start()
        threading.Thread(target=self._preload, daemon=True).start()

    def _preload(self) -> None:
        self._set_state("Getting ready…")
        self.tray.notify("Getting ready. The first time, the speech models are downloaded.")
        try:
            for name in (self.cfg.dictation_model, self.cfg.detect_model):
                if name:
                    self.engine.model(name)
        except Exception as e:
            log.exception("Could not load the models")
            self._set_state("Could not load the speech models")
            self.tray.notify(f"Could not load the speech models: {e}")
            return
        self._set_state(f"Hold {self.shortcut_label} and speak")
        self.tray.notify(f"Ready. Hold {self.shortcut_label} and speak.")
        if self.cfg.check_updates:
            self._check_updates(quiet=True)

    def _quit(self) -> None:
        self.listener.stop()
        if self.recorder:
            self.recorder.stop()
        self.tray.stop()

    def _set_state(self, text: str, recording: bool = False) -> None:
        self.state = text
        self.tray.set_recording(recording, f"Dictado — {text}")

    # -- dictation --------------------------------------------------------------------
    def _on_press(self, now: float) -> None:
        if self.busy:
            return
        action = self.ptt.press(now)
        if action is Action.START:
            self._start()
        elif action is Action.STOP:
            self._stop()

    def _on_release(self, now: float) -> None:
        if self.ptt.release(now) is Action.STOP:
            self._stop()

    def _toggle(self) -> None:
        self._on_press(0.0)
        self._on_release(0.0)  # a tap: keeps recording until the next one

    def _start(self) -> None:
        try:
            recorder = Recorder(capture=self._mic)
            recorder.start()
        except Exception as e:
            log.exception("Could not open the microphone")
            self.ptt.cancel()
            self.tray.notify(f"Could not open the microphone: {e}")
            return
        self.recorder = recorder
        self.stream = StreamingDictation(
            self.engine, recorder.audio, self.cfg.dictation_model, find_stamps=_stamps
        )
        self.stream.start()
        self._set_state("Listening…", recording=True)

    def _stop(self) -> None:
        recorder, stream = self.recorder, self.stream
        self.recorder = self.stream = None
        if not recorder or not stream:
            return
        audio = recorder.stop()
        self.busy = True
        self._set_state("Writing…")
        threading.Thread(target=self._finish, args=(audio, stream), daemon=True).start()

    def _finish(self, audio: Audio, stream: StreamingDictation) -> None:
        from dictado.windows.keyboard import type_text

        try:
            text = stream.finish(audio).text
            if text:
                type_text(text + " ")
                if self.cfg.save_dictations:
                    save_dictation(self.cfg.dictation_path, text)
        except Exception as e:
            log.exception("Dictation failed")
            self.tray.notify(f"Dictation failed: {e}")
        finally:
            self.busy = False
            self._set_state(f"Hold {self.shortcut_label} and speak")

    # -- files ----------------------------------------------------------------------
    def _pick_files(self) -> None:
        threading.Thread(target=self._transcribe_files, daemon=True).start()

    def _transcribe_files(self) -> None:
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        names = filedialog.askopenfilenames(
            title="Transcribe Files",
            filetypes=[("Audio and video", MEDIA_PATTERNS), ("All files", "*.*")],
        )
        root.destroy()
        for name in names:
            source = Path(name)
            self.tray.notify(f"Transcribing {source.name}…")
            try:
                out = transcribe_file(self.engine, self.cfg.dictation_model, source, decode=decode)
            except Exception as e:
                log.exception("Could not transcribe %s", source)
                self.tray.notify(f"{source.name}: {e}")
                continue
            self.tray.notify(f"Saved {out.name}")
            _open(out)

    # -- updates ----------------------------------------------------------------------
    def _check_updates(self, quiet: bool = False) -> None:
        from dictado.desktop import updates

        try:
            release = updates.available() if not quiet or updates.due() else None
        except Exception:
            log.info("Could not check for updates", exc_info=True)
            if not quiet:
                self.tray.notify("Could not reach GitHub. Try again later.")
            return
        if release:
            self.tray.notify(f"Dictado {release.version} is available. Opening the download page.")
            webbrowser.open(RELEASES_PAGE)
        elif not quiet:
            self.tray.notify(f"Dictado {__version__} is up to date.")


def _open(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == "" and not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    os.startfile(path)  # type: ignore[attr-defined]  # noqa: S606 - Windows only


def _single_instance() -> Any:
    """A named mutex; None if another Dictado is already running."""
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    already_exists = 183
    return None if kernel32.GetLastError() == already_exists else handle


def main() -> int:
    config.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if "--self-test" in sys.argv:
        from dictado.windows.selftest import run

        return run()
    mutex = _single_instance()
    if mutex is None:
        return 0
    return WindowsApp().run()
