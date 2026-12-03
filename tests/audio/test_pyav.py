import wave
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("av")

from dictado.audio.decode import DecodeError
from dictado.audio.pyav import decode_file


def write_wav(path: Path, rate: int, channels: int, seconds: float) -> None:
    frames = int(rate * seconds)
    t = np.arange(frames) / rate
    tone = (np.sin(2 * np.pi * 440 * t) * 8000).astype("<i2")
    data = np.repeat(tone, channels)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def test_resamples_stereo_48k_to_16k_mono(tmp_path: Path) -> None:
    path = tmp_path / "tone.wav"
    write_wav(path, 48_000, 2, 1.5)
    audio = decode_file(path)
    assert audio.dtype == np.float32
    assert abs(audio.size - 24_000) < 400
    assert 0.1 < float(np.abs(audio).max()) <= 1.0


def test_unreadable_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "broken.mp3"
    path.write_bytes(b"not audio at all")
    with pytest.raises(DecodeError):
        decode_file(path)
