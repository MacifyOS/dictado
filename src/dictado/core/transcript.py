"""Live transcript lines: ordering two sources by time and dropping echo."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from dictado.core.echo import is_echo

log = logging.getLogger(__name__)

Source = Literal["mic", "system"]

ECHO_WINDOW = 2.5
"""Seconds of slack when looking for echo in the other source."""


@dataclass(frozen=True, slots=True)
class Line:
    """A phrase of a live transcript; times are unix timestamps."""

    source: Source
    start: float
    end: float
    text: str


class Merger:
    """Orders both sources' lines by time and drops microphone echo.

    Lines are written as soon as neither source can still produce anything
    earlier (the *watermark*).
    """

    def __init__(self, write: Callable[[Line], None], echo_filter: bool = True) -> None:
        self.write = write
        self.echo_filter = echo_filter
        self.pending: list[Line] = []
        self.recent_system: list[Line] = []

    def add(self, line: Line) -> None:
        self.pending.append(line)

    def flush(self, watermark: float) -> None:
        """Write the lines that can no longer end up out of order."""
        margin = ECHO_WINDOW if self.echo_filter else 0.0
        self.pending.sort(key=lambda line: line.start)
        # Only a contiguous prefix is written, to keep the order.
        count = 0
        for line in self.pending:
            if line.end + margin > watermark:
                break
            count += 1
        ready, self.pending = self.pending[:count], self.pending[count:]
        if not ready:
            return
        self.recent_system += [line for line in ready if line.source == "system"]
        for line in ready:
            if line.source == "mic" and self.echo_filter and self._is_echo(line):
                log.info("Echo dropped: %s", line.text)
                continue
            self.write(line)
        # What is still pending starts after what was written, so remembering
        # the system lines of the last few echo windows is enough.
        cutoff = ready[-1].start - 4 * ECHO_WINDOW
        self.recent_system = [line for line in self.recent_system if line.end >= cutoff]

    def flush_all(self) -> None:
        self.flush(float("inf"))

    def _is_echo(self, line: Line) -> bool:
        around = [
            other.text
            for other in self.recent_system + self.pending
            if other.source == "system"
            and other.start <= line.end + ECHO_WINDOW
            and other.end >= line.start - ECHO_WINDOW
        ]
        return is_echo(line.text, around)
