import datetime as dt
from pathlib import Path

import numpy as np

from dictado.core.files import (
    dictation_log_path,
    file_transcript_path,
    text_preview,
    timestamp,
    transcript_path,
)
from dictado.core.pcm import level, pcm16_to_float, rms


def test_file_transcript_path_never_overwrites(tmp_path: Path) -> None:
    source = tmp_path / "class.mp4"
    assert file_transcript_path(source) == tmp_path / "class.txt"
    (tmp_path / "class.txt").touch()
    assert file_transcript_path(source) == tmp_path / "class (2).txt"


def test_transcript_path_uses_date_and_time(tmp_path: Path) -> None:
    when = dt.datetime(2026, 12, 2, 9, 5)
    assert transcript_path(tmp_path, when) == tmp_path / "2026-12-02 09-05.txt"
    (tmp_path / "2026-12-02 09-05.txt").touch()
    assert transcript_path(tmp_path, when) == tmp_path / "2026-12-02 09-05 (2).txt"


def test_dictation_log_path(tmp_path: Path) -> None:
    assert dictation_log_path(tmp_path, dt.date(2026, 1, 3)) == tmp_path / "2026-01-03.txt"


def test_timestamp() -> None:
    assert timestamp(3725.9) == "01:02:05"


def test_pcm_conversion_and_levels() -> None:
    audio = pcm16_to_float(np.array([0, 16384, -32768], dtype="<i2").tobytes())
    assert audio.tolist() == [0.0, 0.5, -1.0]
    assert rms(np.zeros(0, np.float32)) == 0.0
    assert level(np.zeros(10, np.float32)) == 0.0
    assert level(np.ones(10, np.float32)) == 1.0


def test_text_preview_skips_headers_and_times(tmp_path: Path) -> None:
    path = tmp_path / "t.txt"
    path.write_text(
        "# Transcript\n\n[10:00:00] Me: hola\n[10:00:02] Others: qué tal\nfin\nmore\n",
        encoding="utf-8",
    )
    assert text_preview(path) == "Me: hola\nOthers: qué tal\nfin"
    assert text_preview(path, limit=6) == "Me: h…"
    assert text_preview(tmp_path / "missing.txt") == ""
