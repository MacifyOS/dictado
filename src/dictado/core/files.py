"""Names for the text files Dictado writes."""

from __future__ import annotations

import datetime as dt
from pathlib import Path


def numbered(base: Path, suffix: str = ".txt") -> Path:
    """`base + suffix`, or `base (2) + suffix`, `base (3)…` if it already exists."""
    path = base.with_name(base.name + suffix)
    n = 2
    while path.exists():
        path = base.with_name(f"{base.name} ({n}){suffix}")
        n += 1
    return path


def transcript_path(folder: Path, when: dt.datetime | None = None) -> Path:
    """A new live-transcript file named after the date and time."""
    when = when or dt.datetime.now()
    return numbered(folder / f"{when:%Y-%m-%d %H-%M}")


def file_transcript_path(source: Path) -> Path:
    """The .txt next to a transcribed audio or video file."""
    return numbered(source.with_suffix(""))


def dictation_log_path(folder: Path, when: dt.date) -> Path:
    """The day's dictation log."""
    return folder / f"{when:%Y-%m-%d}.txt"


def timestamp(seconds: float) -> str:
    """`HH:MM:SS` for a position in a file."""
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def text_preview(path: Path, lines: int = 3, limit: int = 220) -> str:
    """The first lines of text of a transcript, without headers and timestamps."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and "] " in line:
            line = line.split("] ", 1)[1]
        out.append(line)
        if len(out) == lines:
            break
    snippet = "\n".join(out)
    return snippet if len(snippet) <= limit else snippet[: limit - 1].rstrip() + "…"
