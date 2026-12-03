import os
from pathlib import Path

import pytest

from dictado.desktop.wallpaper import pick, uri_to_image

# GNOME wallpapers are file:// URIs of POSIX paths; this module is not used on Windows.
pytestmark = pytest.mark.skipif(os.name == "nt", reason="GNOME only")


def test_plain_image_uri(tmp_path: Path) -> None:
    image = tmp_path / "my wallpaper.png"
    image.touch()
    assert uri_to_image("file://" + str(image).replace(" ", "%20")) == image


def test_slideshows_and_missing_files_are_ignored(tmp_path: Path) -> None:
    xml = tmp_path / "dynamic.xml"
    xml.touch()
    assert uri_to_image(f"file://{xml}") is None
    assert uri_to_image(f"file://{tmp_path}/missing.jpg") is None
    assert uri_to_image("https://example.com/a.jpg") is None


def test_dark_style_prefers_the_dark_wallpaper(tmp_path: Path) -> None:
    light, dark = tmp_path / "l.jpg", tmp_path / "d.jpg"
    light.touch()
    dark.touch()
    assert pick(f"file://{light}", f"file://{dark}", "prefer-dark") == dark
    assert pick(f"file://{light}", f"file://{dark}", "default") == light
    assert pick(f"file://{light}", "", "prefer-dark") == light
