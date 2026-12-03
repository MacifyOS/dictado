"""Audio format shared by every part of Dictado: 16 kHz mono float32."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

type Audio = npt.NDArray[np.float32]

RATE = 16_000
"""Samples per second. Whisper expects 16 kHz."""

BLOCK_SECONDS = 0.1
"""Length of each block delivered by audio capture."""

BLOCK_BYTES = int(RATE * BLOCK_SECONDS) * 2
"""Bytes in one block of signed 16-bit mono PCM."""


def pcm16_to_float(data: bytes) -> Audio:
    """Convert little-endian signed 16-bit PCM to float32 in [-1, 1)."""
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0


def rms(block: Audio) -> float:
    """Root mean square level of a block (0 for an empty block)."""
    if block.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(block * block)))


def level(block: Audio) -> float:
    """Loudness mapped to 0..1 on a logarithmic scale (-60 dB .. 0 dB)."""
    db = 20 * np.log10(max(rms(block), 1e-6))
    return float(np.clip((db + 60) / 60, 0, 1))


def silence() -> Audio:
    """An empty audio buffer."""
    return np.zeros(0, np.float32)
