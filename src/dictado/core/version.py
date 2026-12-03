"""Comparing version numbers such as ``0.4.0``, ``v0.10.1`` or ``0.5.0.dev0``."""

from __future__ import annotations

import re

_PRE_RE = re.compile(r"(?:\.?(dev|a|alpha|b|beta|rc|-)\d*)", re.IGNORECASE)


def parse(version: str) -> tuple[int, ...]:
    """The numeric release parts: ``parse("v0.4.0.dev0")`` → ``(0, 4, 0)``."""
    core = _release_part(version)
    return tuple(int(p) for p in core.split(".") if p.isdigit())


def _release_part(version: str) -> str:
    text = version.strip().lstrip("vV")
    match = _PRE_RE.search(text)
    return text[: match.start()] if match else text


def is_prerelease(version: str) -> bool:
    """Whether `version` is a development build or a pre-release (``.dev0``, ``rc1``…)."""
    text = version.strip().lstrip("vV")
    return _release_part(text) != text


def _key(version: str, width: int) -> tuple[tuple[int, ...], int]:
    numbers = parse(version)
    # A pre-release sorts before the final release with the same numbers.
    return numbers + (0,) * (width - len(numbers)), 0 if is_prerelease(version) else 1


def is_newer(candidate: str, current: str) -> bool:
    """Whether `candidate` is a later release than `current`."""
    width = max(len(parse(candidate)), len(parse(current)))
    return _key(candidate, width) > _key(current, width)
