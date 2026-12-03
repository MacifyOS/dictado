import pytest

from dictado import __version__
from dictado.cli import SIMPLE_CALLS, build_parser, cmd_simple


def test_every_command_has_a_handler() -> None:
    parser = build_parser()
    for argv in (["serve"], ["live"], ["status"], ["transcribe", "a.mp3"], ["bench", "a.mp3"]):
        assert callable(parser.parse_args(argv).func)


def test_simple_commands_call_the_service(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []

    def fake_call(method: str, *_args: object) -> tuple[()]:
        called.append(method)
        return ()

    monkeypatch.setattr("dictado.cli.call", fake_call)
    for cmd in SIMPLE_CALLS:
        ns = build_parser().parse_args([cmd])
        assert ns.func is cmd_simple
        assert ns.func(ns) == 0
    assert called == list(SIMPLE_CALLS.values())


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--version"])
    assert capsys.readouterr().out.strip() == __version__
