import shutil
import wave
from pathlib import Path

import numpy as np
import pytest

from dictado.audio.decode import DecodeError, decode_file

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")


def test_decodes_to_16khz_mono(tmp_path: Path) -> None:
    path = tmp_path / "tone.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48_000)
        w.writeframes(np.zeros(48_000 * 2, "<i2").tobytes())  # one second of stereo silence
    audio = decode_file(path)
    assert audio.dtype == np.float32
    assert abs(audio.size - 16_000) < 200


def test_unreadable_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "broken.mp3"
    path.write_bytes(b"not audio")
    with pytest.raises(DecodeError):
        decode_file(path)
