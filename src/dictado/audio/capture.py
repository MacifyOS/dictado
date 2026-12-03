"""Live capture from PipeWire with ``pw-record`` (no extra dependencies).

- ``mic``: the default source, or the node given as `target`.
- ``system``: the monitor of the default sink, that is, whatever plays
  through the speakers or headphones.
"""

from __future__ import annotations

import subprocess
import threading
import time
from collections.abc import Callable
from typing import Literal

from dictado.core.pcm import BLOCK_BYTES, BLOCK_SECONDS, RATE, Audio, pcm16_to_float

CaptureKind = Literal["mic", "system"]

BlockCallback = Callable[[Audio, float], None]
"""Receives a 100 ms block and the unix time it started."""

_STOP_TIMEOUT = 2.0


class Capture:
    """A ``pw-record`` process that delivers 100 ms blocks to a callback thread."""

    def __init__(
        self, kind: CaptureKind, callback: BlockCallback, target: str = "", name: str = "Dictado"
    ) -> None:
        self.kind = kind
        self.callback = callback
        self.target = target
        self.name = name
        self._proc: subprocess.Popen[bytes] | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def command(self) -> list[str]:
        """The ``pw-record`` command line, labelled so it is recognizable in sound settings."""
        label = "microphone" if self.kind == "mic" else "system audio"
        props = [
            f'media.name="{self.name} ({label})"',
            'application.name="Dictado"',
            'application.icon-name="audio-input-microphone"',
        ]
        if self.kind == "system":
            props.append("stream.capture.sink=true")
        cmd = ["pw-record", "--raw", "--rate", str(RATE), "--channels", "1"]
        cmd += ["--format", "s16", "--latency", "100ms", "-P", "{ " + " ".join(props) + " }"]
        if self.target:
            cmd += ["--target", self.target]
        cmd.append("-")
        return cmd

    def start(self) -> None:
        self._stop.clear()
        self._proc = subprocess.Popen(  # noqa: S603 - fixed program, arguments are not from a shell
            self.command(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0
        )
        self._thread = threading.Thread(target=self._read, name=f"capture-{self.kind}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        proc, thread = self._proc, self._thread
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=_STOP_TIMEOUT)
            except subprocess.TimeoutExpired:
                proc.kill()
        if thread and thread is not threading.current_thread():
            thread.join(timeout=_STOP_TIMEOUT)
        self._proc = None
        self._thread = None

    @property
    def alive(self) -> bool:
        return bool(self._proc and self._proc.poll() is None)

    def _read(self) -> None:
        if not self._proc or not self._proc.stdout:
            return
        stream = self._proc.stdout
        first_block: float | None = None
        samples = 0
        pending = b""
        while not self._stop.is_set():
            chunk = stream.read(BLOCK_BYTES - len(pending))
            if not chunk:
                break
            pending += chunk
            if len(pending) < BLOCK_BYTES:
                continue
            block, pending = pcm16_to_float(pending), b""
            if first_block is None:
                # The first block just ended: it started one block ago.
                first_block = time.time() - BLOCK_SECONDS
            self.callback(block, first_block + samples / RATE)
            samples += block.size
