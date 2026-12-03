"""Command line: ``dictado serve | toggle | live | transcribe FILE…``.

Commands that control dictation talk to the running service over D-Bus; the
service starts by itself (D-Bus activation) on the first call.
"""

from __future__ import annotations

import argparse
import contextlib
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from dictado import __version__
from dictado.desktop.bus import BUS_NAME, INTERFACE, OBJECT_PATH

CALL_TIMEOUT_MS = 30_000

# Commands that only call a service method with no arguments.
SIMPLE_CALLS = {
    "toggle": "Toggle",
    "start": "StartDictation",
    "stop": "StopDictation",
    "cancel": "CancelDictation",
    "quit": "Quit",
}


def call(method: str, args: tuple[Any, ...] | None = None, signature: str | None = None) -> Any:
    """Call a method of the service and return its unpacked reply."""
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    params = GLib.Variant(signature, args) if signature else None
    reply = bus.call_sync(
        BUS_NAME,
        OBJECT_PATH,
        INTERFACE,
        method,
        params,
        None,
        Gio.DBusCallFlags.NONE,
        CALL_TIMEOUT_MS,
        None,
    )
    return reply.unpack() if reply else ()


def cmd_serve(_ns: argparse.Namespace) -> int:
    from dictado.desktop.service import serve

    return serve()


def cmd_settings(_ns: argparse.Namespace) -> int:
    from dictado.desktop.settings_app import main

    return main()


def cmd_transcribe(ns: argparse.Namespace) -> int:
    """Transcribe files in this process, without going through the service."""
    from dictado import config
    from dictado.audio import decode_file
    from dictado.engine import Engine
    from dictado.services.files import transcribe_file

    cfg = config.load()
    engine = Engine(cfg.languages, cfg.threads, cfg.detect_model)
    model = ns.model or cfg.dictation_model
    for name in ns.files:
        src = Path(name)
        started = time.monotonic()

        def progress(fraction: float, src: Path = src) -> None:
            print(f"\r{src.name}: {fraction * 100:5.1f} %", end="", file=sys.stderr, flush=True)

        out = transcribe_file(engine, model, src, decode=decode_file, progress=progress)
        took = time.monotonic() - started
        print(f"\r{src.name}: done in {took:.1f} s → {out}", file=sys.stderr)
        print(out)
    return 0


def cmd_bench(ns: argparse.Namespace) -> int:
    """Measure each model's speed on a file (real-time factor)."""
    from dictado import config
    from dictado.audio import decode_file
    from dictado.core.pcm import RATE
    from dictado.engine import Engine

    cfg = config.load()
    audio = decode_file(Path(ns.file))
    seconds = audio.size / RATE
    print(f"Audio: {seconds:.1f} s · threads: {cfg.threads}")
    for name in ns.models:
        engine = Engine(cfg.languages, cfg.threads, cfg.detect_model)
        started = time.monotonic()
        engine.model(name)
        load = time.monotonic() - started
        for beam in (1, 5):
            started = time.monotonic()
            result = engine.transcribe(audio, name, beam_size=beam)
            took = time.monotonic() - started
            print(
                f"{name:>16} beam={beam}: {took:6.1f} s ({took / seconds:.2f}x real time, "
                f"load {load:.1f} s) [{result.language}] {result.text[:70]}"
            )
    return 0


def cmd_download(_ns: argparse.Namespace) -> int:
    """Download the configured models (only the first time)."""
    from dictado import config
    from dictado.engine import Engine

    cfg = config.load()
    engine = Engine(cfg.languages, cfg.threads, cfg.detect_model)
    for name in cfg.models:
        print(f"Model {name}…", flush=True)
        engine.model(name)
    print("Models ready.")
    return 0


def cmd_pick(_ns: argparse.Namespace) -> int:
    """Choose files with the file portal; the service transcribes them."""
    import gi

    gi.require_version("Gtk", "4.0")
    from gi.repository import Gio, Gtk

    app = Gtk.Application(application_id="dev.dictado.Pick", flags=Gio.ApplicationFlags.NON_UNIQUE)

    def on_activate(application: Any) -> None:
        application.hold()
        media = Gtk.FileFilter(name="Audio and video")
        media.add_mime_type("audio/*")
        media.add_mime_type("video/*")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(media)
        dialog = Gtk.FileDialog(title="Transcribe Files", filters=filters, default_filter=media)

        def done(dlg: Any, res: Any) -> None:
            try:
                files = dlg.open_multiple_finish(res)
            except Exception:  # cancelled
                files = None
            for i in range(files.get_n_items() if files else 0):
                path = files.get_item(i).get_path()
                if path:
                    print(call("TranscribeFile", (path,), "(s)")[0])
            application.release()

        dialog.open_multiple(None, None, done)

    app.connect("activate", on_activate)
    return int(app.run([]))


def cmd_watch(_ns: argparse.Namespace) -> int:
    """Print the service's signals, for debugging."""
    from gi.repository import Gio, GLib

    def on_signal(*args: Any) -> None:
        print(args[4], args[5].unpack(), flush=True)

    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    bus.signal_subscribe(
        BUS_NAME, INTERFACE, None, OBJECT_PATH, None, Gio.DBusSignalFlags.NONE, on_signal
    )
    with contextlib.suppress(KeyboardInterrupt):
        GLib.MainLoop().run()
    return 0


def cmd_simple(ns: argparse.Namespace) -> int:
    call(SIMPLE_CALLS[ns.cmd])
    return 0


def cmd_live(_ns: argparse.Namespace) -> int:
    """Start the live transcript, or stop it if it is running."""
    status = call("GetStatus")[0]
    method = "StopTranscription" if status["Transcription"] == "recording" else "StartTranscription"
    print(call(method)[0])
    return 0


def cmd_status(_ns: argparse.Namespace) -> int:
    for key, value in call("GetStatus")[0].items():
        print(f"{key}: {value}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dictado", description="Private voice dictation and transcription."
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add(name: str, help_text: str, func: Callable[[argparse.Namespace], int]) -> Any:
        command = sub.add_parser(name, help=help_text)
        command.set_defaults(func=func)
        return command

    add("serve", "run the D-Bus service", cmd_serve)
    for name, help_text in (
        ("toggle", "start or stop a dictation"),
        ("start", "start a dictation"),
        ("stop", "stop the dictation and transcribe it"),
        ("cancel", "cancel the dictation"),
        ("quit", "stop the service"),
    ):
        add(name, help_text, cmd_simple)
    add("live", "start or stop the live transcript (Me + Others)", cmd_live)
    add("status", "show the service status", cmd_status)
    add("watch", "print D-Bus signals", cmd_watch)
    add("download", "download the configured models", cmd_download)
    add("settings", "open Dictado Settings", cmd_settings)
    add("pick", "choose files and transcribe them in the background", cmd_pick)
    transcribe = add("transcribe", "transcribe audio or video files to .txt", cmd_transcribe)
    transcribe.add_argument("files", nargs="+")
    transcribe.add_argument("--model", help="Whisper model (default: dictation_model)")
    bench = add("bench", "measure model speed", cmd_bench)
    bench.add_argument("file")
    bench.add_argument("models", nargs="*", default=["base", "small"])
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    result: int = ns.func(ns)
    return result
