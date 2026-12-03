"""Microphone capture on Windows with sounddevice (PortAudio, WASAPI)."""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from dictado.core.pcm import BLOCK_SECONDS, RATE
from dictado.core.ports import BlockCallback


class MicCapture:
    """Delivers 100 ms blocks of 16 kHz mono audio from the default microphone."""

    def __init__(self, callback: BlockCallback, device: str | int | None = None) -> None:
        self.callback = callback
        self.device = device
        self._stream: Any = None

    def start(self) -> None:
        import sounddevice as sd

        def on_block(data: Any, _frames: int, _time: Any, _status: Any) -> None:
            block = np.ascontiguousarray(data[:, 0], dtype=np.float32)
            self.callback(block, time.time() - BLOCK_SECONDS)

        self._stream = sd.InputStream(
            samplerate=RATE,
            channels=1,
            dtype="float32",
            blocksize=int(RATE * BLOCK_SECONDS),
            device=self.device,
            callback=on_block,
        )
        self._stream.start()

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.stop()
            stream.close()

    @property
    def alive(self) -> bool:
        return bool(self._stream is not None and self._stream.active)
