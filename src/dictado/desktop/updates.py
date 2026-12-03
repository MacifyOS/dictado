"""Software updates from Dictado's GitHub releases.

Checking only reads the public GitHub API. Installing runs the same one-line
installer as the website, which verifies the release's SHA-256 fingerprint
before installing it for the user.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from dictado import __version__
from dictado.core.version import is_newer

log = logging.getLogger(__name__)

REPO = "MacifyOS/dictado"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
INSTALLER_URL = "https://macifyos.github.io/dictado/install.sh"
TIMEOUT = 15
CHECK_INTERVAL = 24 * 60 * 60
"""The service checks at most once a day."""
STAMP = (
    Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "dictado" / "last-update-check"
)


@dataclass(frozen=True, slots=True)
class Release:
    version: str
    notes: str
    page: str

    @property
    def highlights(self) -> list[str]:
        """The release notes' bullet points, without Markdown."""
        items = []
        for raw in self.notes.splitlines():
            line = raw.strip()
            if line.startswith(("- ", "* ")):
                items.append(plain_text(line[2:]))
        return items


def plain_text(markdown: str) -> str:
    """Release-note Markdown as plain text: no emphasis, code marks, <kbd> or link targets."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", markdown)
    text = re.sub(r"</?kbd>", "", text)
    text = re.sub(r"<(https?:[^>]+)>", r"\1", text)
    return text.replace("**", "").replace("*", "").replace("`", "")


def parse_release(data: dict[str, object]) -> Release | None:
    """A release from the GitHub API's JSON, or None for drafts and pre-releases."""
    tag = data.get("tag_name")
    if not isinstance(tag, str) or data.get("draft") or data.get("prerelease"):
        return None
    notes = data.get("body")
    page = data.get("html_url")
    return Release(
        version=tag.lstrip("v"),
        notes=notes if isinstance(notes, str) else "",
        page=page if isinstance(page, str) else f"https://github.com/{REPO}/releases",
    )


def latest() -> Release | None:
    """The latest published release, or None if there is none yet."""
    request = urllib.request.Request(
        LATEST_URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "Dictado"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310
            data = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404:  # no release published yet
            return None
        raise
    return parse_release(data) if isinstance(data, dict) else None


def available(current: str = __version__) -> Release | None:
    """The latest release if it is newer than `current`."""
    release = latest()
    return release if release and is_newer(release.version, current) else None


def due(stamp: Path = STAMP, now: float | None = None, interval: float = CHECK_INTERVAL) -> bool:
    """Whether the daily automatic check should run, and remember that it did."""
    now = time.time() if now is None else now
    try:
        if now - stamp.stat().st_mtime < interval:
            return False
    except FileNotFoundError:
        pass
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.touch()
    os.utime(stamp, (now, now))
    return True


def install(log_line: Callable[[str], None] = log.info) -> None:
    """Download and run the official installer. Raises RuntimeError if it fails."""
    with tempfile.TemporaryDirectory(prefix="dictado-update-") as folder:
        script = Path(folder) / "install.sh"
        with (
            urllib.request.urlopen(INSTALLER_URL, timeout=TIMEOUT) as response,
            script.open("wb") as out,
        ):
            out.write(response.read())
        process = subprocess.Popen(  # noqa: S603 - our own installer, run with bash
            ["/bin/bash", str(script)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        for line in process.stdout or ():
            if line.strip():
                log_line(line.rstrip())
        if process.wait() != 0:
            raise RuntimeError("The update could not be installed. See the log for details.")
