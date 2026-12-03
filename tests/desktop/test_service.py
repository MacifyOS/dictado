"""Needs PyGObject (python3-gi); runs in the 'desktop' CI job."""

import xml.etree.ElementTree as ET

import pytest

pytest.importorskip("gi")

from dictado.desktop.bus import introspection_xml
from dictado.desktop.service import Service


class Loop:
    def quit(self) -> None: ...


def test_every_interface_method_is_implemented() -> None:
    root = ET.fromstring(introspection_xml())  # noqa: S314 - our own packaged file
    declared = {m.get("name") for m in root.iter("method")}
    assert declared == set(Service(Loop())._methods)


def test_status_starts_idle() -> None:
    status = Service(Loop()).get_status().unpack()[0]
    assert status["Dictation"] == "idle"
    assert status["Transcription"] == "idle"
    assert status["ModelReady"] is False
