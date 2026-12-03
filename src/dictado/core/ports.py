"""Interfaces the application needs from the outside world.

The use cases depend on these protocols, not on Whisper, so they can be
tested with fakes.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from dictado.core.models import Result
from dictado.core.pcm import Audio

Progress = Callable[[float], None]
"""Receives a fraction from 0 to 1."""


class Transcriber(Protocol):
    def transcribe(
        self,
        audio: Audio,
        model_name: str,
        *,
        beam_size: int = 5,
        prompt: str | None = None,
        progress: Progress | None = None,
        previous: str | None = None,
    ) -> Result: ...


BlockCallback = Callable[[Audio, float], None]
"""Receives a 100 ms block of audio and the unix time it started."""


class AudioCapture(Protocol):
    """A running audio input that delivers blocks to a callback."""

    def start(self) -> None: ...

    def stop(self) -> None: ...

    @property
    def alive(self) -> bool: ...


CaptureFactory = Callable[[BlockCallback], AudioCapture]
"""Builds a microphone capture that calls the given callback."""
