"""Whisper engine: loads models on demand and transcribes phrase by phrase."""

from __future__ import annotations

import logging
import threading
from collections.abc import Sequence
from typing import Any

from dictado.core.models import Result, Segment
from dictado.core.pcm import RATE, Audio
from dictado.core.ports import Progress
from dictado.core.segmentation import SpeechStamp, merge_pieces
from dictado.core.text import choose_language, clean, is_hallucination, most_common

log = logging.getLogger(__name__)

MIN_AUDIO = 0.3
"""Audio shorter than this (seconds) is not transcribed."""
WINDOW = 30
"""Whisper processes 30 s windows."""

Run = tuple[int, int, str | None]
"""Sample range and language of consecutive phrases in one language."""


def speech_stamps(
    audio: Audio, *, min_silence_ms: int = 300, pad_ms: int = 200
) -> list[SpeechStamp]:
    """Where there is speech, according to Silero VAD (bundled with faster-whisper)."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(min_silence_duration_ms=min_silence_ms, speech_pad_ms=pad_ms)
    stamps: list[SpeechStamp] = get_speech_timestamps(audio, options)
    return stamps


class Engine:
    """Transcribes with faster-whisper; models are loaded once and kept in memory."""

    def __init__(
        self, languages: Sequence[str] = (), threads: int = 4, detect_model: str = "tiny"
    ) -> None:
        self.languages = [lang for lang in languages if lang]
        self.detect_model = detect_model
        self.threads = threads
        self._models: dict[str, Any] = {}
        self._lock = threading.Lock()

    def model(self, name: str) -> Any:
        """The model called `name`, downloading and loading it the first time."""
        with self._lock:
            if name not in self._models:
                from faster_whisper import WhisperModel

                log.info("Loading model %s…", name)
                self._models[name] = WhisperModel(
                    name, device="cpu", compute_type="int8", cpu_threads=self.threads, num_workers=2
                )
                log.info("Model %s ready", name)
            return self._models[name]

    def loaded(self, name: str) -> bool:
        return name in self._models

    def detect(self, audio: Audio, fallback_model: str, previous: str | None = None) -> str | None:
        """Language of a phrase, restricted to the configured languages.

        Restricting keeps accented Spanish from being taken for Portuguese or
        Galician. Detection with the big model costs almost a whole extra
        transcription; ``tiny`` is accurate enough to choose between a few.
        """
        if len(self.languages) == 1:
            return self.languages[0]
        if not self.languages:
            return None
        model = self.model(self.detect_model or fallback_model)
        try:
            _, _, probs = model.detect_language(audio=audio[: RATE * WINDOW])
        except Exception:  # older faster-whisper, or audio it cannot analyse
            log.debug("Language detection failed", exc_info=True)
            return None
        return choose_language(probs, self.languages, previous)

    def transcribe(
        self,
        audio: Audio,
        model_name: str,
        *,
        beam_size: int = 5,
        prompt: str | None = None,
        progress: Progress | None = None,
        previous: str | None = None,
    ) -> Result:
        """Transcribe, detecting the language phrase by phrase.

        Forcing one language on mixed audio makes Whisper drop or translate the
        other one, so a recording that switches languages is split at pauses
        and each run of same-language phrases is transcribed with its language.
        """
        default = self.languages[0] if self.languages else ""
        if audio.size < RATE * MIN_AUDIO:
            return Result([], default, previous or "")

        runs = self._language_runs(audio, model_name, previous)
        total = audio.size / RATE
        segments: list[Segment] = []
        for start, end, language in runs:
            offset, length = start / RATE, (end - start) / RATE
            part_progress = _scaled(progress, offset, length, total) if progress else None
            part = self._run(
                audio[start:end], model_name, language, beam_size, prompt, part_progress
            )
            segments += [
                Segment(s.start + offset, s.end + offset, s.text, s.language) for s in part
            ]

        main = most_common([s.language for s in segments if s.language], runs[0][2] or "")
        return Result(segments, main, runs[-1][2] or main)

    def _language_runs(self, audio: Audio, model_name: str, previous: str | None) -> list[Run]:
        runs: list[Run] = []
        if len(self.languages) > 1:
            language = previous
            for start, end in merge_pieces(speech_stamps(audio)):
                language = self.detect(audio[start:end], model_name, language)
                if runs and runs[-1][2] == language:
                    runs[-1] = (runs[-1][0], end, language)
                else:
                    runs.append((start, end, language))
        if len(runs) <= 1:
            language = runs[0][2] if runs else self.detect(audio, model_name, previous)
            return [(0, audio.size, language)]
        log.info("Mixed languages: %s", " → ".join(r[2] or "?" for r in runs))
        # Each run gets the audio up to the next one, so no word at a boundary is cut.
        return [
            (0 if i == 0 else start, runs[i + 1][0] if i + 1 < len(runs) else audio.size, language)
            for i, (start, _end, language) in enumerate(runs)
        ]

    def _run(
        self,
        audio: Audio,
        model_name: str,
        language: str | None,
        beam_size: int,
        prompt: str | None,
        progress: Progress | None,
    ) -> list[Segment]:
        model = self.model(model_name)
        segments, info = model.transcribe(
            audio,
            language=language,
            beam_size=beam_size,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            condition_on_previous_text=False,
            initial_prompt=prompt,
        )
        out: list[Segment] = []
        for seg in segments:
            if progress and info.duration:
                progress(min(1.0, seg.end / info.duration))
            if not is_hallucination(seg.text, seg.no_speech_prob, seg.avg_logprob):
                out.append(Segment(seg.start, seg.end, clean(seg.text), info.language))
        return out


def _scaled(progress: Progress, offset: float, length: float, total: float) -> Progress:
    """Progress of one run mapped onto the progress of the whole audio."""
    return lambda fraction: progress(min(1.0, (offset + fraction * length) / total))
