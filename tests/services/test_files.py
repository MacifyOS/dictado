from pathlib import Path

import numpy as np
import pytest

from dictado.core.pcm import RATE, Audio
from dictado.services.files import transcribe_file
from tests.fakes import FakeTranscriber


def decode(_path: Path) -> Audio:
    return np.zeros(2 * RATE, np.float32)


def test_transcript_is_written_next_to_the_file(tmp_path: Path) -> None:
    source = tmp_path / "class.mp3"
    source.touch()
    seen: list[float] = []
    out = transcribe_file(FakeTranscriber(), "small", source, decode=decode, progress=seen.append)
    assert out == tmp_path / "class.txt"
    assert out.read_text(encoding="utf-8") == "# class.mp3 — language: es\n\n[00:00:00] piece 1\n"
    assert seen[-1] == 1.0


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        transcribe_file(FakeTranscriber(), "small", tmp_path / "nope.mp3", decode=decode)
