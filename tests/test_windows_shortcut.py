import pytest

from dictado.windows.shortcut_spec import Shortcut, ShortcutError, parse


def test_parse_default() -> None:
    assert parse("ctrl+win+j") == Shortcut(frozenset({"ctrl", "cmd"}), "j")


def test_parse_is_forgiving() -> None:
    assert parse(" Ctrl + Alt + D ") == Shortcut(frozenset({"ctrl", "alt"}), "d")
    assert parse("super+shift+1").modifiers == frozenset({"cmd", "shift"})


def test_label() -> None:
    assert parse("win+ctrl+j").label() == "Ctrl+Win+J"


@pytest.mark.parametrize("text", ["", "j", "ctrl+", "ctrl+enter", "hyper+j", "ctrl+jj"])
def test_invalid(text: str) -> None:
    with pytest.raises(ShortcutError):
        parse(text)
