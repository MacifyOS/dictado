"""Transcribe an audio or video file to a .txt next to it."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from dictado.core.files import file_transcript_path, timestamp
from dictado.core.models import Result
from dictado.core.pcm import Audio
from dictado.core.ports import Progress, Transcriber

Decoder = Callable[[Path], Audio]


def write_transcript(out: Path, source_name: str, result: Result) -> None:
    with out.open("w", encoding="utf-8") as f:
        f.write(f"# {source_name} — language: {result.language}\n\n")
        for seg in result.segments:
            f.write(f"[{timestamp(seg.start)}] {seg.text}\n")


def transcribe_file(
    engine: Transcriber,
    model: str,
    source: Path,
    *,
    decode: Decoder,
    out: Path | None = None,
    progress: Progress | None = None,
) -> Path:
    """Transcribe `source` and return the path of the text file written."""
    source = source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    out = out or file_transcript_path(source)
    result = engine.transcribe(decode(source), model, beam_size=5, progress=progress)
    write_transcript(out, source.name, result)
    if progress:
        progress(1.0)
    return out
