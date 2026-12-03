"""Live transcription: microphone ("Me") and system audio ("Others").

Each source is captured and cut into phrases separately. Phrases are
transcribed on a worker thread and written in time order as soon as neither
source can still produce anything earlier. Every line is flushed to disk at
once, so nothing already written is lost if the process stops.
"""

from __future__ import annotations

import datetime as dt
import logging
import os
import queue
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from dictado.audio.capture import Capture
from dictado.core.models import Result
from dictado.core.pcm import Audio
from dictado.core.ports import Transcriber
from dictado.core.segmentation import Segmenter
from dictado.core.transcript import Line, Merger, Source

log = logging.getLogger(__name__)

SOURCES: tuple[Source, ...] = ("mic", "system")
TICK_SECONDS = 1.0

LineCallback = Callable[[str, str, float], None]
"""Receives the label, the text and the unix time of a written line."""

_Job = tuple[float, Source, Audio]


class LiveTranscription:
    def __init__(
        self,
        engine: Transcriber,
        models: dict[Source, str],
        path: Path,
        *,
        mic_target: str = "",
        labels: dict[Source, str] | None = None,
        echo_filter: bool = True,
        on_line: LineCallback | None = None,
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        """`models` may give your own voice a more accurate model than the system audio."""
        self.engine = engine
        self.models = models
        self.path = path
        self.labels: dict[Source, str] = labels or {"mic": "Me", "system": "Others"}
        self.on_line = on_line
        self.on_error = on_error
        self.started = time.time()
        self._jobs: queue.Queue[_Job | None] = queue.Queue()
        self._lock = threading.Lock()
        self._inflight: dict[Source, list[float]] = {src: [] for src in SOURCES}
        self._merger = Merger(self._write, echo_filter)
        self._file: TextIO | None = None
        self._segmenters = {src: Segmenter(self._phrase_callback(src)) for src in SOURCES}
        self._captures = [
            Capture("mic", self._block_callback("mic"), target=mic_target),
            Capture("system", self._block_callback("system")),
        ]
        self._worker = threading.Thread(target=self._work, name="live-transcription", daemon=True)
        self._ticker = threading.Thread(target=self._tick, name="live-flush", daemon=True)
        self._running = False

    # -- lifecycle ------------------------------------------------------------
    def start(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("a", encoding="utf-8", buffering=1)
        mic, system = self.labels["mic"], self.labels["system"]
        self._append(
            f"# Transcript {dt.datetime.now():%Y-%m-%d %H:%M}\n"
            f"# {mic} = microphone · {system} = system audio\n\n"
        )
        self._running = True
        self._worker.start()
        for capture in self._captures:
            capture.start()
        self._ticker.start()

    def stop(self) -> Path:
        self._running = False
        for capture in self._captures:
            capture.stop()
        with self._lock:
            for segmenter in self._segmenters.values():
                segmenter.flush()
        self._jobs.put(None)
        self._worker.join()
        with self._lock:
            self._merger.flush_all()
        if self._file:
            self._append(f"\n# End {dt.datetime.now():%H:%M:%S}\n")
            self._file.close()
            self._file = None
        return self.path

    @property
    def elapsed(self) -> float:
        return time.time() - self.started

    # -- capture → phrases → jobs -----------------------------------------------
    def _block_callback(self, source: Source) -> Callable[[Audio, float], None]:
        def feed(block: Audio, t: float) -> None:
            with self._lock:
                self._segmenters[source].feed(block, t)

        return feed

    def _phrase_callback(self, source: Source) -> Callable[[Audio, float], None]:
        def enqueue(audio: Audio, start: float) -> None:
            # Called by the segmenter, with self._lock held.
            self._inflight[source].append(start)
            self._jobs.put((start, source, audio))

        return enqueue

    def _work(self) -> None:
        while (job := self._jobs.get()) is not None:
            start, source, audio = job
            result: Result | None = None
            try:
                result = self.engine.transcribe(audio, self.models[source], beam_size=1)
            except Exception as e:
                log.exception("Transcription error")
                if self.on_error:
                    self.on_error(str(e))
            with self._lock:
                self._inflight[source].remove(start)
                for seg in result.segments if result else []:
                    self._merger.add(Line(source, start + seg.start, start + seg.end, seg.text))
                self._merger.flush(self._watermark())

    def _tick(self) -> None:
        while self._running:
            time.sleep(TICK_SECONDS)
            with self._lock:
                self._merger.flush(self._watermark())

    def _watermark(self) -> float:
        """Time before which no new phrase can arrive any more."""
        marks = []
        for source, segmenter in self._segmenters.items():
            candidates = [segmenter.position, *self._inflight[source]]
            if segmenter.open_since is not None:
                candidates.append(segmenter.open_since)
            marks.append(min(candidates))
        return min(marks)

    # -- output -------------------------------------------------------------------
    def _write(self, line: Line) -> None:
        label = self.labels[line.source]
        self._append(f"[{dt.datetime.fromtimestamp(line.start):%H:%M:%S}] {label}: {line.text}\n")
        if self.on_line:
            self.on_line(label, line.text, line.start)

    def _append(self, text: str) -> None:
        if not self._file:
            return
        self._file.write(text)
        self._file.flush()
        try:
            os.fsync(self._file.fileno())
        except OSError:
            log.debug("fsync failed", exc_info=True)
