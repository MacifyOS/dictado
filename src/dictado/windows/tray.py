"""The Dictado icon in the Windows notification area (pystray)."""

from __future__ import annotations

from collections.abc import Callable
from importlib import resources
from typing import Any

MenuEntry = tuple[str, Callable[[], None]] | None
"""A menu item (label, action), or None for a separator."""


def _images() -> tuple[Any, Any]:
    from PIL import Image, ImageDraw

    with (resources.files(__package__) / "icon.png").open("rb") as f:
        idle = Image.open(f).convert("RGBA").resize((64, 64))
    recording = idle.copy()
    draw = ImageDraw.Draw(recording)
    draw.ellipse((36, 36, 62, 62), fill=(255, 69, 58, 255), outline=(255, 255, 255, 255), width=3)
    return idle, recording


class Tray:
    def __init__(self, title: str, entries: list[MenuEntry], status: Callable[[], str]) -> None:
        import pystray

        self._idle, self._recording = _images()
        items: list[Any] = [pystray.MenuItem(lambda _i: status(), None, enabled=False)]
        items.append(pystray.Menu.SEPARATOR)
        for entry in entries:
            if entry is None:
                items.append(pystray.Menu.SEPARATOR)
            else:
                label, action = entry
                items.append(pystray.MenuItem(label, _ignore_args(action)))
        self.icon = pystray.Icon("Dictado", self._idle, title, pystray.Menu(*items))

    def run(self, setup: Callable[[], None]) -> None:
        """Show the icon and block until `stop`; `setup` runs once it is visible."""

        def ready(icon: Any) -> None:
            icon.visible = True
            setup()

        self.icon.run(setup=ready)

    def stop(self) -> None:
        self.icon.stop()

    def set_recording(self, recording: bool, tooltip: str) -> None:
        self.icon.icon = self._recording if recording else self._idle
        self.icon.title = tooltip
        self.icon.update_menu()

    def notify(self, message: str, title: str = "Dictado") -> None:
        self.icon.notify(message, title)


def _ignore_args(action: Callable[[], None]) -> Callable[..., None]:
    return lambda *_args: action()
