from dictado.core.transcript import Line, Merger


def test_merger_orders_and_drops_echo() -> None:
    out: list[Line] = []
    merger = Merger(out.append, echo_filter=True)
    merger.add(Line("mic", 10.0, 12.0, "hola qué tal"))
    merger.add(Line("system", 5.0, 9.0, "bienvenidos a la clase de hoy"))
    merger.add(Line("mic", 6.0, 8.5, "bienvenidos a la clase"))  # echo
    merger.flush(11.0)  # nothing is safe yet within the echo margin
    assert out == []
    merger.flush(100.0)
    assert [(line.source, line.text) for line in out] == [
        ("system", "bienvenidos a la clase de hoy"),
        ("mic", "hola qué tal"),
    ]


def test_merger_without_echo_filter_keeps_everything() -> None:
    out: list[Line] = []
    merger = Merger(out.append, echo_filter=False)
    merger.add(Line("mic", 1.0, 2.0, "uno"))
    merger.add(Line("system", 0.5, 1.5, "uno"))
    merger.flush_all()
    assert [line.source for line in out] == ["system", "mic"]


def test_merger_keeps_order_when_a_later_line_is_ready_first() -> None:
    out: list[Line] = []
    merger = Merger(out.append, echo_filter=False)
    merger.add(Line("mic", 1.0, 20.0, "largo"))
    merger.add(Line("system", 2.0, 3.0, "corto"))
    merger.flush(10.0)  # "corto" is ready but would come after "largo"
    assert out == []
    merger.flush_all()
    assert [line.text for line in out] == ["largo", "corto"]
