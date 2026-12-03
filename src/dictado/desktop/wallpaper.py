"""The desktop's current wallpaper, used as the blurred backdrop of the app."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlparse

IMAGE_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".webp", ".avif", ".heic", ".svg"})


def uri_to_image(uri: str) -> Path | None:
    """The image behind a ``file://`` wallpaper URI, if it is a plain image file.

    GNOME's dynamic wallpapers are XML slideshows; those return None.
    """
    parsed = urlparse(uri)
    if parsed.scheme not in ("file", ""):
        return None
    path = Path(unquote(parsed.path))
    return path if path.suffix.lower() in IMAGE_SUFFIXES and path.is_file() else None


def pick(light_uri: str, dark_uri: str, color_scheme: str) -> Path | None:
    """The wallpaper GNOME shows for the current light or dark style."""
    dark = color_scheme == "prefer-dark"
    first, second = (dark_uri, light_uri) if dark else (light_uri, dark_uri)
    return uri_to_image(first) or uri_to_image(second)


def current() -> Path | None:
    """The current wallpaper image, read from GSettings."""
    from gi.repository import Gio

    background = Gio.Settings.new("org.gnome.desktop.background")
    interface = Gio.Settings.new("org.gnome.desktop.interface")
    return pick(
        background.get_string("picture-uri"),
        background.get_string("picture-uri-dark"),
        interface.get_string("color-scheme"),
    )
