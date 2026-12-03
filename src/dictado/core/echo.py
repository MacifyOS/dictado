"""Text-based echo filter.

With speakers, the microphone also picks up what the others say. The system
audio is transcribed separately, so a microphone phrase whose words already
appear in what the speakers played at that moment is echo and is dropped.
With headphones it never triggers.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

_WORD_RE = re.compile(r"\w+", re.UNICODE)

ECHO_THRESHOLD = 0.6
"""Fraction of shared words above which a phrase counts as echo."""


def words(text: str) -> list[str]:
    """Lower-case words without accents."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return _WORD_RE.findall(text)


def echo_ratio(mic_text: str, system_text: str) -> float:
    """Fraction of the microphone's words that also appear in the system audio."""
    mic = words(mic_text)
    if not mic:
        return 0.0
    pool = Counter(words(system_text))
    hits = 0
    for word in mic:
        if pool[word] > 0:
            pool[word] -= 1
            hits += 1
    return hits / len(mic)


def is_echo(mic_text: str, system_texts: Sequence[str], threshold: float = ECHO_THRESHOLD) -> bool:
    """Whether `mic_text` repeats the system phrases that overlap it in time."""
    if not system_texts:
        return False
    # With one or two words ("yes", "ok") it takes a full match.
    needed = 1.0 if len(words(mic_text)) <= 2 else threshold
    return echo_ratio(mic_text, " ".join(system_texts)) >= needed
