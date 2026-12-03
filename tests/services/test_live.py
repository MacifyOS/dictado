from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

import numpy as np
import pytest

from dictado.core.pcm import BLOCK_SECONDS, RATE, Audio
from dictado.services import live
from tests.fakes import FakeTranscriber


class FakeCapture:
    instances: ClassVar[list[FakeCapture]] = []

    def __init__(self, kind: str, callback: Callable[[Audio, float], None], **_: object) -> None:
        self.kind = kind
        self.callback = callback
        FakeCapture.instances.append(self)

    def start(self) -> None: ...

    def stop(self) -> None: ...


def test_phrases_from_both_sources_are_written_in_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    FakeCapture.instances = []
    monkeypatch.setattr(live, "Capture", FakeCapture)
    lines: list[tuple[str, str]] = []
    session = live.LiveTranscription(
        FakeTranscriber(),
        {"mic": "small", "system": "base"},
        tmp_path / "t.txt",
        echo_filter=False,
        on_line=lambda who, text, _t: lines.append((who, text)),
    )
    session.start()
    mic, system = FakeCapture.instances
    n = int(RATE * BLOCK_SECONDS)
    loud, quiet = np.full(n, 0.3, np.float32), np.zeros(n, np.float32)
    t = 1000.0
    for amp in [loud] * 10 + [quiet] * 10:
        system.callback(amp, t)
        t += BLOCK_SECONDS
    for amp in [loud] * 10 + [quiet] * 10:
        mic.callback(amp, t)
        t += BLOCK_SECONDS
    path = session.stop()

    assert [who for who, _ in lines] == ["Others", "Me"]
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Transcript ")
    assert "Others: piece" in text
    assert "Me: piece" in text
    assert "# End " in text
