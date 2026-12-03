import numpy as np
import pytest

from dictado.core.pcm import BLOCK_SECONDS, RATE, Audio
from dictado.core.segmentation import Segmenter, SpeechStamp, find_cut, merge_pieces


def stamp(start: float, end: float) -> SpeechStamp:
    return {"start": int(start * RATE), "end": int(end * RATE)}


def test_segmenter_cuts_on_silence() -> None:
    chunks: list[tuple[float, float]] = []

    def emit(audio: Audio, t: float) -> None:
        chunks.append((audio.size / RATE, t))

    seg = Segmenter(emit)
    n = int(RATE * BLOCK_SECONDS)
    t = 1000.0
    rng = np.random.default_rng(0)
    pattern = [0.0] * 10 + [0.2] * 15 + [0.0] * 12 + [0.2] * 5 + [0.0] * 10
    for amp in pattern:
        block = (rng.standard_normal(n) * amp).astype(np.float32)
        seg.feed(block, t)
        t += BLOCK_SECONDS

    assert len(chunks) == 2
    first_len, first_start = chunks[0]
    assert first_start == pytest.approx(1000.7, abs=0.01)  # 0.3 s of pre-roll before the voice
    assert 2.0 < first_len < 2.6
    assert seg.open_since is None


def test_cut_waits_for_enough_speech() -> None:
    assert find_cut([stamp(0, 3)], int(4 * RATE)) is None


def test_cut_goes_in_the_last_finished_pause() -> None:
    cut = find_cut([stamp(0, 4), stamp(4.8, 7.5), stamp(8.4, 10)], int(10 * RATE))
    assert cut is not None
    assert cut / RATE == pytest.approx(7.95, abs=0.01)  # middle of the 7.5-8.4 pause


def test_pause_still_being_heard_is_not_used() -> None:
    assert find_cut([stamp(0, 7)], int(7.5 * RATE)) is None
    assert find_cut([stamp(0, 7)], int(8 * RATE)) is not None


def test_cut_never_passes_whisper_window() -> None:
    cut = find_cut([stamp(0, 12), stamp(12.3, 29.5)], int(29.5 * RATE))
    assert cut is not None
    assert cut <= 28 * RATE
    assert cut / RATE == pytest.approx(12.15, abs=0.01)  # the longest pause there is


def test_long_silence_is_cut_too() -> None:
    assert find_cut([], int(10 * RATE)) is None
    assert find_cut([], int(30 * RATE)) == int(29.6 * RATE)


def test_merge_pieces_joins_close_stamps() -> None:
    pieces = merge_pieces([stamp(0, 3), stamp(3.2, 6), stamp(7, 10)])
    assert pieces == [(0, int(6 * RATE)), (int(7 * RATE), int(10 * RATE))]


def test_merge_pieces_absorbs_short_phrases() -> None:
    pieces = merge_pieces([stamp(0, 1), stamp(2, 6), stamp(7, 7.5)])
    assert pieces == [(0, int(7.5 * RATE))]
