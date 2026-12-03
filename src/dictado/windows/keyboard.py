"""The global shortcut and typing at the cursor, with pynput.

pynput types through SendInput with Unicode events, so accents, ñ and emoji
arrive as they are without touching the clipboard.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

from dictado.windows.shortcut_spec import Shortcut

log = logging.getLogger(__name__)


class ShortcutListener:
    """Calls `on_press` when the whole shortcut goes down and `on_release` when it ends."""

    def __init__(
        self,
        shortcut: Shortcut,
        on_press: Callable[[float], None],
        on_release: Callable[[float], None],
    ) -> None:
        self.shortcut = shortcut
        self.on_press = on_press
        self.on_release = on_release
        self._down: set[str] = set()
        self._active = False
        self._listener: Any = None

    def start(self) -> None:
        from pynput import keyboard

        self._keyboard = keyboard
        self._listener = keyboard.Listener(on_press=self._pressed, on_release=self._released)
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()

    def _name(self, key: Any) -> str | None:
        k = self._keyboard.Key
        modifiers = {
            k.ctrl: "ctrl", k.ctrl_l: "ctrl", k.ctrl_r: "ctrl",
            k.alt: "alt", k.alt_l: "alt", k.alt_r: "alt", k.alt_gr: "alt",
            k.shift: "shift", k.shift_l: "shift", k.shift_r: "shift",
            k.cmd: "cmd", k.cmd_l: "cmd", k.cmd_r: "cmd",
        }  # fmt: skip
        if key in modifiers:
            return modifiers[key]
        vk = getattr(key, "vk", None)
        # With Ctrl held, .char is a control code; the virtual key is reliable.
        if vk is not None and (0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A):
            return chr(vk).lower()
        char = getattr(key, "char", None)
        return char.lower() if isinstance(char, str) else None

    def _matches(self) -> bool:
        return self.shortcut.key in self._down and self.shortcut.modifiers <= self._down

    def _pressed(self, key: Any) -> None:
        name = self._name(key)
        if name is None or name in self._down:
            return  # key repeat
        self._down.add(name)
        if not self._active and self._matches():
            self._active = True
            self.on_press(time.monotonic())

    def _released(self, key: Any) -> None:
        name = self._name(key)
        self._down.discard(name or "")
        if self._active and not self._matches():
            self._active = False
            self.on_release(time.monotonic())


def type_text(text: str) -> None:
    """Type `text` into the focused app."""
    from pynput.keyboard import Controller

    Controller().type(text)
