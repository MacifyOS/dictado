import datetime as dt
from pathlib import Path

import numpy as np

from dictado.core.pcm import RATE, Audio
from dictado.core.segmentation import SpeechStamp
from dictado.services.dictation import StreamingDictation, save_dictation
from tests.fakes import FakeTranscriber


def test_finish_transcribes_what_is_left() -> None:
    engine = FakeTranscriber()
    audio = np.zeros(int(3 * RATE), np.float32)

    def no_stamps(_audio: Audio) -> list[SpeechStamp]:
        return []

    stream = StreamingDictation(engine, lambda start: audio[start:], "small", find_stamps=no_stamps)
    result = stream.finish(audio)
    assert result.text == "piece 1"
    assert result.language == "es"
    assert engine.calls == [(audio.size, "small", None)]


def test_early_pieces_give_context_to_the_rest() -> None:
    engine = FakeTranscriber()
    stream = StreamingDictation(
        engine, lambda _s: np.zeros(0, np.float32), "small", find_stamps=list
    )
    stream._transcribe(np.zeros(RATE, np.float32))
    result = stream.finish(np.zeros(2 * RATE, np.float32))
    assert result.text == "piece 1 piece 2"
    assert engine.calls[1][2] == "piece 1"  # prompt


def test_too_short_audio_is_ignored() -> None:
    engine = FakeTranscriber()
    stream = StreamingDictation(
        engine, lambda _s: np.zeros(0, np.float32), "small", find_stamps=list
    )
    assert stream.finish(np.zeros(100, np.float32)).text == ""
    assert engine.calls == []


def test_save_dictation_appends_with_time(tmp_path: Path) -> None:
    when = dt.datetime(2026, 12, 2, 8, 30, 15)
    path = save_dictation(tmp_path / "Dictations", "hola", when)
    save_dictation(tmp_path / "Dictations", "adiós", when)
    assert path.name == "2026-12-02.txt"
    assert path.read_text(encoding="utf-8") == "[08:30:15] hola\n[08:30:15] adiós\n"
