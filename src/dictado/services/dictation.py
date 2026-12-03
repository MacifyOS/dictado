"""Dictation: records the microphone and transcribes it while you speak.

Whisper on the CPU is slow, so waiting until the end made two minutes of
speech take almost two more minutes. Every finished stretch of speech (cut at
a pause, so no word is split) is transcribed in the background while you keep
talking; on stop only the last few seconds are left.
"""

from __future__ import annotations

import datetime as dt
import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from dictado.audio.capture import Capture
from dictado.core.files import dictation_log_path
from dictado.core.models import Result, Segment
from dictado.core.pcm import RATE, Audio, level, silence
from dictado.core.ports import CaptureFactory, Transcriber
from dictado.core.segmentation import CHUNK_MIN, SpeechStamp, find_cut
from dictado.core.text import most_common

log = logging.getLogger(__name__)

POLL_SECONDS = 0.5
"""How often pending audio is checked for a safe cut."""

StampFinder = Callable[[Audio], list[SpeechStamp]]


class Recorder:
    """Keeps every microphone block of one dictation in memory."""

    def __init__(
        self,
        target: str = "",
        on_level: Callable[[float], None] | None = None,
        *,
        capture: CaptureFactory | None = None,
    ) -> None:
        """`capture` builds the microphone input; by default PipeWire's `target` node."""
        self.on_level = on_level
        self._blocks: list[Audio] = []
        self._lock = threading.Lock()
        factory = capture or (lambda feed: Capture("mic", feed, target=target, name="Dictado"))
        self._capture = factory(self._feed)

    def start(self) -> None:
        self._capture.start()

    def audio(self, start: int = 0, end: int | None = None) -> Audio:
        """A copy of the audio recorded so far, from sample `start` to `end`."""
        with self._lock:
            audio = np.concatenate(self._blocks) if self._blocks else silence()
        return audio[start:end]

    def stop(self) -> Audio:
        """Stop recording and return everything recorded."""
        self._capture.stop()
        with self._lock:
            audio = np.concatenate(self._blocks) if self._blocks else silence()
            self._blocks = []
        return audio

    @property
    def alive(self) -> bool:
        return self._capture.alive

    def _feed(self, block: Audio, _t: float) -> None:
        with self._lock:
            self._blocks.append(block)
        if self.on_level:
            self.on_level(level(block))


class StreamingDictation:
    """Transcribes a recording in pieces while it is still being recorded."""

    def __init__(
        self,
        engine: Transcriber,
        audio_source: Callable[[int], Audio],
        model: str,
        *,
        find_stamps: StampFinder,
        beam_size: int = 5,
    ) -> None:
        """`audio_source(start)` returns the audio recorded from sample `start` on."""
        self.engine = engine
        self.audio_source = audio_source
        self.model = model
        self.beam_size = beam_size
        self.find_stamps = find_stamps
        self._done = 0
        """Samples already transcribed."""
        self._segments: list[Segment] = []
        self._last_language: str | None = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._work, name="dictation-stream", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def finish(self, audio: Audio) -> Result:
        """Wait for the piece in progress and transcribe the rest of `audio`."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join()
        self._transcribe(audio[self._done :])
        languages = [s.language for s in self._segments if s.language]
        main = most_common(languages, self._last_language or "")
        return Result(self._segments, main, self._last_language or main)

    def cancel(self) -> None:
        self._stop.set()

    def _prompt(self) -> str | None:
        # The end of what was said gives Whisper context (names, punctuation).
        return " ".join(s.text for s in self._segments)[-200:] or None

    def _transcribe(self, audio: Audio) -> None:
        if audio.size < RATE * 0.3:
            return
        result = self.engine.transcribe(
            audio,
            self.model,
            beam_size=self.beam_size,
            prompt=self._prompt(),
            previous=self._last_language,
        )
        self._segments += result.segments
        self._last_language = result.last_language or self._last_language

    def _work(self) -> None:
        while not self._stop.wait(POLL_SECONDS):
            pending = self.audio_source(self._done)
            if pending.size < CHUNK_MIN * RATE:
                continue
            try:
                cut = find_cut(self.find_stamps(pending), pending.size)
                if cut and not self._stop.is_set():
                    started = time.monotonic()
                    self._transcribe(pending[:cut])
                    self._done += cut
                    log.info(
                        "Early piece: %.1fs of audio in %.1fs",
                        cut / RATE,
                        time.monotonic() - started,
                    )
            except Exception:
                # finish() transcribes whatever is left, so nothing is lost.
                log.exception("Early transcription failed")
                return


def save_dictation(folder: Path, text: str, when: dt.datetime | None = None) -> Path:
    """Append a dictation with its time to the day's log."""
    when = when or dt.datetime.now()
    folder.mkdir(parents=True, exist_ok=True)
    path = dictation_log_path(folder, when.date())
    with path.open("a", encoding="utf-8") as f:
        f.write(f"[{when:%H:%M:%S}] {text}\n")
    return path
