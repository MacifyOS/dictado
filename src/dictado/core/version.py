"""Comparing version numbers such as ``0.4.0`` or ``v0.10.1``."""

from __future__ import annotations


def parse(version: str) -> tuple[int, ...]:
    """The numeric parts of a release version; pre-release suffixes are ignored.

    ``parse("v0.4.0")`` → ``(0, 4, 0)``; ``parse("0.4.0.dev0")`` → ``(0, 4, 0)``.
    """
    core = version.strip().lstrip("vV").split("-")[0]
    return tuple(int(p) for p in core.split(".") if p.isdigit())


def is_newer(candidate: str, current: str) -> bool:
    """Whether `candidate` is a later release than `current`."""
    a, b = parse(candidate), parse(current)
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) > b + (0,) * (width - len(b))
