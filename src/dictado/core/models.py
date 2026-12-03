"""Recognition results."""

from __future__ import annotations

from dataclasses import dataclass, field

from dictado.core.text import clean


@dataclass(frozen=True, slots=True)
class Segment:
    """A recognized stretch of speech; times are seconds from the start of the audio."""

    start: float
    end: float
    text: str
    language: str = ""


@dataclass(slots=True)
class Result:
    """Everything recognized in one piece of audio."""

    segments: list[Segment] = field(default_factory=list)
    language: str = ""
    """Most frequent language."""
    last_language: str = ""
    """Language of the last phrase, so the next piece can continue from it."""

    @property
    def text(self) -> str:
        return clean(" ".join(s.text for s in self.segments))
