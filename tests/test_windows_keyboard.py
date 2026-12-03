"""ShortcutListener's matching, with a fake pynput key set (no Windows needed)."""

from dataclasses import dataclass
from types import SimpleNamespace

from dictado.windows.keyboard import ShortcutListener
from dictado.windows.shortcut_spec import parse

KEY = SimpleNamespace(
    **{name: f"<{name}>" for name in (
        "ctrl", "ctrl_l", "ctrl_r", "alt", "alt_l", "alt_r", "alt_gr",
        "shift", "shift_l", "shift_r", "cmd", "cmd_l", "cmd_r",
    )}
)  # fmt: skip


@dataclass(frozen=True)
class KeyCode:
    """Hashable like pynput's KeyCode."""

    char: str
    vk: int


def letter(char: str) -> KeyCode:
    # With Ctrl held Windows reports a control character; the virtual key is reliable.
    return KeyCode(char="\x0a", vk=ord(char.upper()))


def make() -> tuple[ShortcutListener, list[str]]:
    events: list[str] = []
    listener = ShortcutListener(
        parse("ctrl+win+j"),
        on_press=lambda _t: events.append("press"),
        on_release=lambda _t: events.append("release"),
    )
    listener._keyboard = SimpleNamespace(Key=KEY)  # what start() would set
    return listener, events


def test_full_shortcut_presses_and_releases_once() -> None:
    listener, events = make()
    listener._pressed(KEY.ctrl_l)
    listener._pressed(KEY.cmd)
    listener._pressed(letter("j"))
    listener._pressed(letter("j"))  # auto-repeat while held
    listener._released(letter("j"))
    listener._released(KEY.cmd)
    listener._released(KEY.ctrl_l)
    assert events == ["press", "release"]


def test_partial_shortcut_does_nothing() -> None:
    listener, events = make()
    listener._pressed(KEY.ctrl_l)
    listener._pressed(letter("j"))
    listener._released(letter("j"))
    assert events == []


def test_releasing_a_modifier_first_ends_the_shortcut() -> None:
    listener, events = make()
    for key in (KEY.cmd_l, KEY.ctrl_r, letter("j")):
        listener._pressed(key)
    listener._released(KEY.ctrl_r)
    assert events == ["press", "release"]
