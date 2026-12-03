"""Needs PyGObject (python3-gi); runs in the 'desktop' CI job."""

import xml.etree.ElementTree as ET
from pathlib import Path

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


class FakeShellSettings:
    def __init__(self, enabled: list[str]) -> None:
        self.values = {
            "enabled-extensions": enabled,
            "disabled-extensions": ["dictado@dictado.dev"],
        }

    def get_strv(self, key: str) -> list[str]:
        return list(self.values[key])

    def set_strv(self, key: str, value: list[str]) -> None:
        self.values[key] = value


def test_extension_is_enabled_only_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from gi.repository import Gio

    from dictado.desktop import service

    fake = FakeShellSettings(["other@ext"])
    monkeypatch.setattr(Gio.Settings, "new", lambda _schema: fake)
    marker = tmp_path / "state" / "extension-enabled"
    assert service.enable_extension_once(marker)
    assert fake.values["enabled-extensions"] == ["other@ext", "dictado@dictado.dev"]
    assert fake.values["disabled-extensions"] == []
    fake.values["enabled-extensions"] = ["other@ext"]  # the user turns it off
    assert not service.enable_extension_once(marker)
    assert fake.values["enabled-extensions"] == ["other@ext"]
