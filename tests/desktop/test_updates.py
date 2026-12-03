from pathlib import Path

import pytest

from dictado.desktop import updates
from dictado.desktop.updates import Release, available, due, parse_release

GITHUB_JSON = {
    "tag_name": "v0.5.0",
    "body": "### Added\n\n- **Faster** dictation\n- Works with `mic_source`\n",
    "html_url": "https://github.com/UbuntuTools/dictado/releases/tag/v0.5.0",
    "draft": False,
    "prerelease": False,
}


def test_parse_release() -> None:
    release = parse_release(GITHUB_JSON)
    assert release is not None
    assert release.version == "0.5.0"
    assert release.highlights == ["Faster dictation", "Works with mic_source"]


def test_drafts_and_prereleases_are_ignored() -> None:
    assert parse_release({**GITHUB_JSON, "prerelease": True}) is None
    assert parse_release({**GITHUB_JSON, "draft": True}) is None
    assert parse_release({"body": "no tag"}) is None


def test_available_only_when_newer(monkeypatch: pytest.MonkeyPatch) -> None:
    release = Release("0.5.0", "", "")
    monkeypatch.setattr(updates, "latest", lambda: release)
    assert available("0.4.0") is release
    assert available("0.5.0") is None
    monkeypatch.setattr(updates, "latest", lambda: None)
    assert available("0.4.0") is None


def test_daily_check_is_throttled(tmp_path: Path) -> None:
    stamp = tmp_path / "cache" / "last-update-check"
    assert due(stamp, now=1_000_000)
    assert not due(stamp, now=1_000_000 + 3600)
    assert due(stamp, now=1_000_000 + 25 * 3600)


def test_plain_text() -> None:
    assert (
        updates.plain_text(
            "**Bold** hold <kbd>Ctrl</kbd>+<kbd>J</kbd>, *Settings*, [site](https://x.y)"
        )
        == "Bold hold Ctrl+J, Settings, site"
    )


def test_assets_are_parsed() -> None:
    data = {
        **GITHUB_JSON,
        "assets": [
            {"name": "dictado_0.5.0_all.deb", "browser_download_url": "https://x/d.deb"},
            {"name": "DictadoSetup.exe", "browser_download_url": "https://x/s.exe"},
            {"name": "broken"},
        ],
    }
    release = parse_release(data)
    assert release is not None
    assert release.asset(".deb") == "https://x/d.deb"
    assert release.asset(".exe") == "https://x/s.exe"
    assert release.asset(".dmg") is None


def test_deb_installs_open_the_new_package(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []

    def open_deb(url: str, _log: object) -> bool:
        opened.append(url)
        return False

    monkeypatch.setattr(updates, "installed_from_deb", lambda: True)
    monkeypatch.setattr(updates, "_open_deb", open_deb)
    release = Release("0.5.0", "", "", (("dictado_0.5.0_all.deb", "https://x/d.deb"),))
    assert updates.install(release) is False  # finished by the user in the App Center
    assert opened == ["https://x/d.deb"]
    with pytest.raises(RuntimeError):
        updates.install(Release("0.5.0", "", ""))
