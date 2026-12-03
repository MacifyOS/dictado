"""Decode audio and video files with ffmpeg."""

from __future__ import annotations

import subprocess
from pathlib import Path

from dictado.core.pcm import RATE, Audio, pcm16_to_float


class DecodeError(RuntimeError):
    """ffmpeg could not read the file."""


def decode_file(path: Path) -> Audio:
    """Decode any audio or video file to 16 kHz mono."""
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path)]
    cmd += ["-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"]
    proc = subprocess.run(cmd, capture_output=True, check=False)  # noqa: S603 - fixed program
    if proc.returncode != 0:
        raise DecodeError(proc.stderr.decode(errors="replace").strip() or "ffmpeg failed")
    return pcm16_to_float(proc.stdout)
