"""Test doubles shared by the tests."""

from __future__ import annotations

from dictado.core.models import Result, Segment
from dictado.core.pcm import RATE, Audio
from dictado.core.ports import Progress


class FakeTranscriber:
    """Returns one segment per call, named after the call number."""

    def __init__(self, language: str = "es") -> None:
        self.language = language
        self.calls: list[tuple[int, str, str | None]] = []

    def transcribe(
        self,
        audio: Audio,
        model_name: str,
        *,
        beam_size: int = 5,
        prompt: str | None = None,
        progress: Progress | None = None,
        previous: str | None = None,
    ) -> Result:
        self.calls.append((audio.size, model_name, prompt))
        if progress:
            progress(0.5)
        text = f"piece {len(self.calls)}"
        seconds = audio.size / RATE
        return Result([Segment(0.0, seconds, text, self.language)], self.language, self.language)
