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
