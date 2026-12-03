"""``Dictado.exe --self-test``: checks that the packaged app has everything it needs.

Used by CI after building the installer. It decodes audio with PyAV, runs the
voice detector and transcribes with the smallest Whisper model, without a
microphone, keyboard or tray.
"""

from __future__ import annotations

import logging
import tempfile
import wave
from pathlib import Path

import numpy as np

from dictado.core.pcm import RATE

log = logging.getLogger(__name__)


def run() -> int:
    try:
        from dictado.engine import Engine, speech_stamps
        from dictado.windows.app import decode
        from dictado.windows.shortcut_spec import parse

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tone.wav"
            t = np.arange(RATE * 2) / RATE
            samples = (np.sin(2 * np.pi * 220 * t) * 3000).astype("<i2")
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(samples.tobytes())
            audio = decode(path)
        assert abs(audio.size - RATE * 2) < RATE // 10, audio.size  # noqa: S101
        speech_stamps(audio)
        Engine(["en"], threads=2).transcribe(audio, "tiny", beam_size=1)
        parse("ctrl+win+j")
        for module in ("sounddevice", "pynput.keyboard", "pystray", "PIL.Image", "tkinter"):
            __import__(module)
    except Exception:
        log.exception("Self-test failed")
        print("SELF-TEST FAILED")
        return 1
    log.info("Self-test passed")
    print("SELF-TEST PASSED")
    return 0
