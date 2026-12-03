"""Cutting audio into phrases.

- `Segmenter` cuts a live stream at pauses using its energy (a simple VAD).
- `find_cut` picks where to cut pending dictation audio so no word is split.
- `merge_pieces` turns voice-activity stamps into phrases long enough for
  language detection.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Sequence
from typing import TypedDict

import numpy as np

from dictado.core.pcm import BLOCK_SECONDS, RATE, Audio, rms

PhraseCallback = Callable[[Audio, float], None]
"""Receives a phrase and the unix time it started."""


class SpeechStamp(TypedDict):
    """Sample range of detected speech, as returned by Silero VAD."""

    start: int
    end: int


class Segmenter:
    """Cut a continuous stream into phrases by energy.

    Emits `(audio, unix_start)` after `min_silence` of silence following speech,
    or when a phrase reaches `max_seconds`. The threshold adapts to background
    noise. Whisper filters again with its own VAD.
    """

    NOISE_HISTORY = 100
    """Blocks (~10 s) used to estimate the background noise."""

    def __init__(
        self,
        emit: PhraseCallback,
        *,
        min_silence: float = 0.7,
        max_seconds: float = 20.0,
        preroll: float = 0.3,
        min_speech: float = 0.4,
        abs_threshold: float = 0.004,
    ) -> None:
        self.emit = emit
        self.min_silence = min_silence
        self.max_seconds = max_seconds
        self.preroll_blocks = max(1, round(preroll / BLOCK_SECONDS))
        self.min_speech = min_speech
        self.abs_threshold = abs_threshold
        self.noise = 0.002
        self.position = 0.0
        """Unix time up to which audio has been processed."""
        self._levels: list[float] = []
        self._blocks: list[Audio] = []
        self._recent: list[tuple[Audio, float]] = []
        self._start = 0.0
        self._speech = 0.0
        self._silence = 0.0

    @property
    def open_since(self) -> float | None:
        """Start of the phrase in progress (not emitted yet), if any."""
        return self._start if self._blocks else None

    def threshold(self) -> float:
        return max(self.abs_threshold, self.noise * 2.5)

    def feed(self, block: Audio, t: float) -> None:
        """Process one block that started at unix time `t`."""
        voiced = self._update_noise(rms(block))
        self.position = t + BLOCK_SECONDS
        if not self._blocks:
            self._wait_for_speech(block, t, voiced)
            return
        self._blocks.append(block)
        if voiced:
            self._speech += BLOCK_SECONDS
            self._silence = 0.0
        else:
            self._silence += BLOCK_SECONDS
        length = len(self._blocks) * BLOCK_SECONDS
        if self._silence >= self.min_silence or length >= self.max_seconds:
            self.flush()

    def flush(self) -> None:
        """Emit the phrase in progress if it holds enough speech, and reset."""
        if self._blocks and self._speech >= self.min_speech:
            self.emit(np.concatenate(self._blocks), self._start)
        self._blocks = []
        self._speech = 0.0
        self._silence = 0.0

    def _update_noise(self, level: float) -> bool:
        # Background noise = 20th percentile of the last ~10 s: it rises with a
        # fan or a noisy mic and drops when the room goes quiet.
        self._levels.append(level)
        if len(self._levels) > self.NOISE_HISTORY:
            self._levels.pop(0)
        if len(self._levels) >= 10:
            self.noise = float(np.percentile(self._levels, 20))
        return level > self.threshold()

    def _wait_for_speech(self, block: Audio, t: float, voiced: bool) -> None:
        self._recent.append((block, t))
        self._recent = self._recent[-(self.preroll_blocks + 1) :]
        if voiced:
            self._blocks = [b for b, _ in self._recent]
            self._start = self._recent[0][1]
            self._recent = []
            self._speech = BLOCK_SECONDS
            self._silence = 0.0


# --- Dictation chunks --------------------------------------------------------

CHUNK_MIN = 6.0
"""Seconds of speech before a stretch is transcribed early."""
CHUNK_MAX = 28.0
"""Whisper sees 30 s at a time: cut before that even without a long pause."""
PAUSE_MIN = 0.5
"""A pause at least this long is a safe place to cut."""
TAIL_GUARD = 0.4
"""The pause must end this long before the newest audio."""


def find_cut(
    stamps: Sequence[SpeechStamp],
    length: int,
    *,
    chunk_min: float = CHUNK_MIN,
    chunk_max: float = CHUNK_MAX,
    pause_min: float = PAUSE_MIN,
    tail_guard: float = TAIL_GUARD,
) -> int | None:
    """Where to cut `length` samples of pending audio, given its speech stamps.

    The cut goes in the middle of the last pause of at least `pause_min` that is
    past `chunk_min` and fully heard (it ends `tail_guard` before the newest
    audio). With `chunk_max` of audio and no such pause, the longest pause is
    used so a chunk never passes Whisper's 30 s window. Returns None while it is
    better to wait.
    """
    if length < chunk_min * RATE:
        return None
    if not stamps:
        # Only silence so far: nothing to transcribe, but don't let it pile up.
        return length - int(tail_guard * RATE) if length >= chunk_max * RATE else None

    gaps = [(a["end"], b["start"]) for a, b in itertools.pairwise(stamps)]
    if length - stamps[-1]["end"] >= (pause_min + tail_guard) * RATE:
        gaps.append((stamps[-1]["end"], length - int(tail_guard * RATE)))

    def middle(gap: tuple[int, int]) -> int:
        return (gap[0] + gap[1]) // 2

    good = [
        g
        for g in gaps
        if g[1] - g[0] >= pause_min * RATE and chunk_min * RATE <= middle(g) <= chunk_max * RATE
    ]
    if good:
        return middle(good[-1])
    if length < chunk_max * RATE:
        return None
    inside = [g for g in gaps if middle(g) <= chunk_max * RATE]
    if inside:
        return middle(max(inside, key=lambda g: g[1] - g[0]))
    return int(chunk_max * RATE)


# --- Language runs -----------------------------------------------------------


def merge_pieces(
    stamps: Sequence[SpeechStamp], *, min_gap: float = 0.35, min_piece: float = 2.5
) -> list[tuple[int, int]]:
    """Group speech stamps into phrases (sample ranges) split at real pauses.

    Pieces closer than `min_gap` are joined. Pieces shorter than `min_piece`
    ("ok", "sí") can't have their language identified on their own, so they are
    merged into the previous phrase (or the next one, for the first).
    """
    pieces: list[list[int]] = []
    for s in stamps:
        if pieces and (s["start"] - pieces[-1][1]) < min_gap * RATE:
            pieces[-1][1] = s["end"]
        else:
            pieces.append([s["start"], s["end"]])

    merged: list[list[int]] = []
    for p in pieces:
        if merged and (p[1] - p[0]) < min_piece * RATE:
            merged[-1][1] = p[1]
        else:
            merged.append(p)
    if len(merged) > 1 and (merged[0][1] - merged[0][0]) < min_piece * RATE:
        merged[1][0] = merged[0][0]
        merged.pop(0)
    return [(a, b) for a, b in merged]
