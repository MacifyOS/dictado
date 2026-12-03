from dictado.core.models import Result, Segment
from dictado.core.text import choose_language, clean, is_hallucination, most_common

ALLOWED = ["es", "en"]


def test_clean_collapses_whitespace() -> None:
    assert clean("  hola \n  mundo\t ") == "hola mundo"


def test_subtitle_credits_are_hallucinations() -> None:
    assert is_hallucination("Subtítulos realizados por la comunidad de Amara.org")
    assert is_hallucination("...")
    assert is_hallucination("[Música]")
    assert is_hallucination("   ")


def test_suspicious_phrase_dropped_only_when_whisper_doubts() -> None:
    assert not is_hallucination("Gracias.", no_speech_prob=0.05)
    assert is_hallucination("Gracias.", no_speech_prob=0.6)


def test_real_speech_is_kept() -> None:
    assert not is_hallucination("Hola, ¿cómo estás?")


def test_very_unsure_segment_is_dropped() -> None:
    assert is_hallucination("algo", no_speech_prob=0.9, avg_logprob=-1.5)


def test_unclear_phrase_keeps_previous_language() -> None:
    assert choose_language([("nn", 0.8), ("en", 0.03), ("es", 0.0)], ALLOWED, "es") == "es"
    assert choose_language([("en", 0.09), ("es", 0.09)], ALLOWED, "es") == "es"


def test_clear_switch_is_followed() -> None:
    assert choose_language([("en", 0.99), ("es", 0.0)], ALLOWED, "es") == "en"


def test_first_phrase_takes_best_allowed_language() -> None:
    assert choose_language([("gl", 0.6), ("es", 0.3), ("en", 0.1)], ALLOWED, None) == "es"


def test_no_allowed_language_keeps_previous() -> None:
    assert choose_language([], ALLOWED, "en") == "en"


def test_most_common() -> None:
    assert most_common(["es", "en", "es"]) == "es"
    assert most_common([], "en") == "en"


def test_result_text_joins_segments() -> None:
    result = Result([Segment(0, 1, "hola"), Segment(1, 2, " mundo ")], "es")
    assert result.text == "hola mundo"
