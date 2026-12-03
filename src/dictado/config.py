"""User settings in ``~/.config/dictado/config.toml``. Every key is optional."""

from __future__ import annotations

import hashlib
import logging
import os
import re
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

if os.name == "nt":
    CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Dictado"
else:
    CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "dictado"
CONFIG_FILE = CONFIG_DIR / "config.toml"

DEFAULT_TOML = """\
# Dictado settings. Delete a line to go back to its default.
# After changing this file, restart Dictado
# (on Linux: systemctl --user restart dictado).

# Whisper models: tiny, base, small, medium, large-v3-turbo...
# They are downloaded once to ~/.cache/huggingface.
# dictation_model is used for dictation, files and your voice in live mode;
# transcription_model for the system audio in live mode.
dictation_model = "small"
transcription_model = "base"

# Small model used only to detect the language (empty = the same model).
detect_model = "tiny"

# Languages to recognize. The language is detected phrase by phrase, so you
# can switch between them in the same recording. With a single language
# nothing is detected and it is a little faster.
languages = ["es", "en"]

# CPU threads for Whisper (0 = automatic).
cpu_threads = 0

# Save every dictation with its time to <dictation_dir>/YYYY-MM-DD.txt
save_dictations = true
dictation_dir = "~/Documents/Dictations"

# Folder for live transcripts.
transcripts_dir = "~/Documents/Transcripts"

# Microphone (PipeWire node name; empty = the default one).
# With speakers you can use "echo-cancel-source" (see the README).
mic_source = ""

# Labels for each source in live transcripts.
mic_label = "Me"
system_label = "Others"

# Drop microphone phrases that repeat what the speakers are playing.
echo_filter = true

# Look for new versions of Dictado once a day and notify when there is one.
check_updates = true

# Windows only: the dictation shortcut (on Linux it is set in Dictado Settings).
windows_shortcut = "ctrl+win+j"
"""

# SHA-256 of the file written by version 0.1.0 (Spanish defaults). If it was
# never edited it is replaced by the current defaults.
_OLD_DEFAULTS = frozenset({"13f326e7dd5de5a20b4016334f9a25e4f27f4e04fcf39accee04c827143208d7"})

MAX_THREADS = 8


@dataclass(slots=True)
class Config:
    dictation_model: str = "small"
    transcription_model: str = "base"
    detect_model: str = "tiny"
    languages: list[str] = field(default_factory=lambda: ["es", "en"])
    cpu_threads: int = 0
    save_dictations: bool = True
    dictation_dir: str = "~/Documents/Dictations"
    transcripts_dir: str = "~/Documents/Transcripts"
    mic_source: str = ""
    mic_label: str = "Me"
    system_label: str = "Others"
    echo_filter: bool = True
    check_updates: bool = True
    windows_shortcut: str = "ctrl+win+j"

    @property
    def dictation_path(self) -> Path:
        return Path(self.dictation_dir).expanduser()

    @property
    def transcripts_path(self) -> Path:
        return Path(self.transcripts_dir).expanduser()

    @property
    def threads(self) -> int:
        """Whisper CPU threads: the configured number, or every logical core up to 8.

        On a 4-core/8-thread laptop all threads are 10-15 % faster than one per core.
        """
        if self.cpu_threads > 0:
            return self.cpu_threads
        return max(1, min(MAX_THREADS, os.cpu_count() or 4))

    @property
    def models(self) -> list[str]:
        """Every configured model, without duplicates or blanks."""
        names = (self.dictation_model, self.transcription_model, self.detect_model)
        return list(dict.fromkeys(n for n in names if n))


def _valid(value: Any, default: Any) -> bool:
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int):
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0
    if isinstance(default, list):
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    return isinstance(value, type(default))


def load(path: Path = CONFIG_FILE) -> Config:
    """Read the settings; unknown keys and values of the wrong type are ignored."""
    cfg = Config()
    if not path.exists():
        return cfg
    with path.open("rb") as f:
        data = tomllib.load(f)
    for fld in fields(Config):
        if fld.name not in data:
            continue
        value, default = data[fld.name], getattr(cfg, fld.name)
        if _valid(value, default):
            setattr(cfg, fld.name, value)
        else:
            log.warning("Ignoring %s = %r in %s: wrong type", fld.name, value, path)
    return cfg


def is_old_default(text: str) -> bool:
    return hashlib.sha256(text.encode("utf-8")).hexdigest() in _OLD_DEFAULTS


def write_default(path: Path = CONFIG_FILE) -> bool:
    """Write the default settings, or upgrade an untouched 0.1.0 file.

    Returns whether the file was written.
    """
    if path.exists() and not is_old_default(path.read_text(encoding="utf-8")):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(DEFAULT_TOML, encoding="utf-8")
    return True


def toml_str(value: str) -> str:
    """A TOML basic string."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def toml_list(values: list[str]) -> str:
    return "[" + ", ".join(toml_str(v) for v in values) + "]"


def set_value(key: str, value: str, path: Path = CONFIG_FILE) -> None:
    """Replace ``key = …`` in the file, keeping the comments, or append it.

    `value` must already be valid TOML (see `toml_str` and `toml_list`).
    """
    write_default(path)
    text = path.read_text(encoding="utf-8")
    line = f"{key} = {value}"
    pattern = re.compile(rf"^{re.escape(key)}\s*=.*$", re.MULTILINE)
    if pattern.search(text):
        text = pattern.sub(lambda _m: line, text, count=1)
    else:
        text = text.rstrip("\n") + f"\n{line}\n"
    path.write_text(text, encoding="utf-8")
