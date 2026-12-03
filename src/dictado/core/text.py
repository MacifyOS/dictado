"""Text clean-up, hallucination filtering and per-phrase language choice."""

from __future__ import annotations

import re
from collections.abc import Sequence

# Phrases Whisper invents on silence or music (learnt from subtitles).
_HALLUCINATIONS = (
    r"subt[ií]tulos (realizados|hechos|creados) por.*",
    r"subt[ií]tulado por.*",
    r".*amara\.org.*",
    r"gracias por ver( el v[ií]deo)?\.?",
    r"suscr[ií]bete.*",
    r"thanks? (you )?for watching.*",
    r"please subscribe.*",
    r"[.…\s]+",
    r"\[(m[uú]sica|music|silencio|silence|aplausos|applause|risas|laughter)\]",
    r"\((m[uú]sica|music|silencio|silence|aplausos|applause|risas|laughter)\)",
)
# Real phrases that are also typical hallucinations: dropped only when Whisper
# itself doubts there was any speech.
_SUSPICIOUS = (
    r"(muchas )?gracias\.?",
    r"thank you\.?",
    r"¡?m[uú]sica!?",
    r"adi[oó]s\.?",
    r"bye\.?",
)

_HALLUCINATION_RE = re.compile(r"^\s*(" + "|".join(_HALLUCINATIONS) + r")\s*$", re.IGNORECASE)
_SUSPICIOUS_RE = re.compile(r"^\s*(" + "|".join(_SUSPICIOUS) + r")\s*$", re.IGNORECASE)
_SPACES_RE = re.compile(r"\s+")

SWITCH_MIN = 0.5
"""Minimum probability needed to switch to another language."""

SWITCH_RATIO = 4.0
"""How many times more likely the new language must be than the runner-up.

The small detection model often gives near-zero to every allowed language on
short or unclear phrases; switching then made Whisper translate Spanish into
English. Below these thresholds the phrase keeps the previous language.
"""


def clean(text: str) -> str:
    """Collapse whitespace and trim."""
    return _SPACES_RE.sub(" ", text).strip()


def is_hallucination(text: str, no_speech_prob: float = 0.0, avg_logprob: float = 0.0) -> bool:
    """Whether a recognized segment is most likely invented by Whisper."""
    if not text.strip() or _HALLUCINATION_RE.match(text):
        return True
    if _SUSPICIOUS_RE.match(text) and no_speech_prob > 0.3:
        return True
    return no_speech_prob > 0.8 and avg_logprob < -1.0


def choose_language(
    probs: Sequence[tuple[str, float]], allowed: Sequence[str], previous: str | None
) -> str | None:
    """Language of a phrase among `allowed`, sticking to `previous` unless sure."""
    ranked = sorted(((lang, p) for lang, p in probs if lang in allowed), key=lambda x: -x[1])
    if not ranked:
        return previous
    best, p = ranked[0]
    runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
    if previous is None or best == previous:
        return best
    return best if p >= SWITCH_MIN and p >= SWITCH_RATIO * runner_up else previous


def most_common(languages: Sequence[str], default: str = "") -> str:
    """The most frequent language, or `default` when there is none."""
    return max(set(languages), key=languages.count) if languages else default
