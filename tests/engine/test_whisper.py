from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pytest

from dictado.core.pcm import RATE, Audio
from dictado.core.segmentation import SpeechStamp
from dictado.engine import whisper
from dictado.engine.whisper import Engine


@dataclass
class FakeSegment:
    start: float
    end: float
    text: str
    no_speech_prob: float = 0.0
    avg_logprob: float = -0.2


@dataclass
class FakeInfo:
    language: str
    duration: float


class FakeModel:
    """Says 'hola' in Spanish for the first half of the audio and 'hello' after."""

    def __init__(self) -> None:
        self.languages: list[str | None] = []

    def detect_language(self, audio: Audio) -> tuple[str, float, list[tuple[str, float]]]:
        lang = "es" if audio.mean() < 0.5 else "en"
        return lang, 0.99, [(lang, 0.99)]

    def transcribe(self, audio: Audio, language: str | None, **_: Any) -> Any:
        self.languages.append(language)
        word = "hello" if language == "en" else "hola"
        seconds = audio.size / RATE
        return iter([FakeSegment(0, seconds, f" {word} "), FakeSegment(0, 0.1, "...")]), FakeInfo(
            language or "es", seconds
        )


@pytest.fixture
def engine(monkeypatch: pytest.MonkeyPatch) -> tuple[Engine, FakeModel]:
    model = FakeModel()
    eng = Engine(["es", "en"])
    eng._models = {"small": model, "tiny": model}

    def stamps(_audio: Audio, **_: Any) -> list[SpeechStamp]:
        return [{"start": 0, "end": 4 * RATE}, {"start": 5 * RATE, "end": 9 * RATE}]

    monkeypatch.setattr(whisper, "speech_stamps", stamps)
    return eng, model


def test_mixed_languages_are_transcribed_run_by_run(engine: tuple[Engine, FakeModel]) -> None:
    eng, model = engine
    audio = np.concatenate([np.zeros(5 * RATE), np.ones(5 * RATE)]).astype(np.float32)
    progress: list[float] = []
    result = eng.transcribe(audio, "small", progress=progress.append)
    assert model.languages == ["es", "en"]
    assert result.text == "hola hello"  # "..." was dropped as a hallucination
    assert result.last_language == "en"
    assert result.segments[1].start == pytest.approx(5.0)
    assert progress and max(progress) <= 1.0


def test_single_language_needs_no_detection() -> None:
    assert Engine(["es"]).detect(np.zeros(RATE, np.float32), "small") == "es"
    assert Engine([]).detect(np.zeros(RATE, np.float32), "small") is None


def test_short_audio_returns_empty_result(engine: tuple[Engine, FakeModel]) -> None:
    eng, model = engine
    result = eng.transcribe(np.zeros(100, np.float32), "small", previous="en")
    assert result.text == ""
    assert result.last_language == "en"
    assert model.languages == []
