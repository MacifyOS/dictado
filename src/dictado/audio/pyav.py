"""Decode audio and video files with PyAV (FFmpeg's libraries, bundled in the wheel).

Used on Windows, where no ffmpeg command is installed. faster-whisper's own
``decode_audio`` passes an option that newer PyAV releases removed, so the
decoding is done here with PyAV's stable API.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from dictado.audio.decode import DecodeError
from dictado.core.pcm import RATE, Audio, silence


def decode_file(path: Path) -> Audio:
    """Any audio or video file → 16 kHz mono float32."""
    import av

    chunks: list[np.ndarray] = []
    resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
    try:
        with av.open(str(path), mode="r") as container:
            if not container.streams.audio:
                raise DecodeError(f"{path.name} has no audio")
            stream = container.streams.audio[0]
            for frame in container.decode(stream):
                for out in resampler.resample(frame):
                    chunks.append(out.to_ndarray().reshape(-1))
            for out in resampler.resample(None):  # flush
                chunks.append(out.to_ndarray().reshape(-1))
    except av.error.FFmpegError as e:
        raise DecodeError(str(e)) from e
    if not chunks:
        return silence()
    return np.concatenate(chunks).astype(np.float32) / 32768.0
