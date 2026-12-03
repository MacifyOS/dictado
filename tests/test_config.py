from pathlib import Path

import pytest

from dictado import config


def test_missing_file_gives_defaults(tmp_path: Path) -> None:
    cfg = config.load(tmp_path / "none.toml")
    assert cfg.dictation_model == "small"
    assert cfg.languages == ["es", "en"]


def test_values_are_read_and_wrong_types_ignored(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        'dictation_model = "base"\ncpu_threads = "lots"\nunknown = 1\n', encoding="utf-8"
    )
    cfg = config.load(path)
    assert cfg.dictation_model == "base"
    assert cfg.cpu_threads == 0


def test_default_file_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    assert config.write_default(path)
    assert not config.write_default(path)  # never overwrites the user's file
    assert config.load(path) == config.Config()


def test_threads(monkeypatch: pytest.MonkeyPatch) -> None:
    assert config.Config(cpu_threads=3).threads == 3
    monkeypatch.setattr("os.cpu_count", lambda: 16)
    assert config.Config().threads == config.MAX_THREADS


def test_models_without_duplicates() -> None:
    cfg = config.Config(dictation_model="base", transcription_model="base", detect_model="")
    assert cfg.models == ["base"]


def test_set_value_keeps_comments(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    config.set_value("dictation_model", config.toml_str("medium"), path)
    config.set_value("languages", config.toml_list(["en"]), path)
    config.set_value("new_key", "true", path)
    text = path.read_text(encoding="utf-8")
    assert "# Dictado settings" in text
    assert text.endswith("new_key = true\n")
    cfg = config.load(path)
    assert cfg.dictation_model == "medium"
    assert cfg.languages == ["en"]


def test_toml_str_escapes() -> None:
    assert config.toml_str('a "b" \\c') == '"a \\"b\\" \\\\c"'
