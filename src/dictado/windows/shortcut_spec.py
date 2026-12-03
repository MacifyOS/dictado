"""Parsing shortcuts such as ``ctrl+win+j`` (pure, testable on any platform)."""

from __future__ import annotations

from dataclasses import dataclass

MODIFIER_ALIASES = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "win": "cmd",
    "super": "cmd",
    "cmd": "cmd",
    "meta": "cmd",
}


class ShortcutError(ValueError):
    """The shortcut text is not valid."""


@dataclass(frozen=True, slots=True)
class Shortcut:
    modifiers: frozenset[str]
    """pynput modifier names: ctrl, alt, shift, cmd."""
    key: str
    """A single character, lower case."""

    def label(self) -> str:
        names = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "cmd": "Win"}
        order = ["ctrl", "cmd", "alt", "shift"]
        return "+".join([names[m] for m in order if m in self.modifiers] + [self.key.upper()])


def parse(text: str) -> Shortcut:
    """``"Ctrl+Win+J"`` → Shortcut({ctrl, cmd}, "j")."""
    parts = [p.strip().lower() for p in text.split("+") if p.strip()]
    if not parts:
        raise ShortcutError("empty shortcut")
    *mods, key = parts
    if len(key) != 1 or not key.isalnum():
        raise ShortcutError(f"the last key must be a letter or digit, not {key!r}")
    try:
        modifiers = frozenset(MODIFIER_ALIASES[m] for m in mods)
    except KeyError as e:
        raise ShortcutError(f"unknown modifier {e.args[0]!r}") from None
    if not modifiers:
        raise ShortcutError("use at least one modifier, such as Ctrl or Win")
    return Shortcut(modifiers, key)
