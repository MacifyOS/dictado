from dictado.core.echo import echo_ratio, is_echo, words

SYSTEM = "y entonces la función devuelve una promesa que se resuelve después"


def test_words_ignore_accents_and_case() -> None:
    assert words("Canción ÁRBOL") == ["cancion", "arbol"]
    assert echo_ratio("Canción", "cancion") == 1.0


def test_repeated_speech_is_echo() -> None:
    assert is_echo("entonces la función devuelve una promesa", [SYSTEM])


def test_own_speech_is_not_echo() -> None:
    assert not is_echo("vale, yo creo que hay que cambiar el test", [SYSTEM])


def test_short_phrases_need_a_full_match() -> None:
    assert not is_echo("sí", ["no lo sé"])
    assert is_echo("Sí.", ["sí"])


def test_nothing_playing_means_no_echo() -> None:
    assert not is_echo("hola", [])
    assert echo_ratio("", SYSTEM) == 0.0
