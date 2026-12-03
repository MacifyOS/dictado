import pytest

from dictado.core.version import is_newer, parse


@pytest.mark.parametrize(
    ("text", "expected"),
    [("0.4.0", (0, 4, 0)), ("v1.2", (1, 2)), ("0.4.0.dev0", (0, 4, 0)), ("2.0.0-rc1", (2, 0, 0))],
)
def test_parse(text: str, expected: tuple[int, ...]) -> None:
    assert parse(text) == expected


def test_is_newer() -> None:
    assert is_newer("0.4.0", "0.3.0")
    assert is_newer("0.10.0", "0.9.9")  # numbers, not text
    assert is_newer("1.0", "0.99.99")
    assert not is_newer("0.4.0", "0.4.0")
    assert not is_newer("0.4", "0.4.0")
    assert not is_newer("0.3.9", "0.4.0.dev0")


def test_final_release_is_newer_than_its_dev_build() -> None:
    assert is_newer("0.4.0", "0.4.0.dev0")
    assert is_newer("0.4.0", "0.4.0rc1")
    assert not is_newer("0.4.0.dev0", "0.4.0")
    assert is_newer("0.4.1.dev0", "0.4.0")
