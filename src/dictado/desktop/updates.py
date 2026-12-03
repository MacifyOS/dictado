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
import sys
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

REPO = "UbuntuTools/dictado"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
INSTALLER_URL = "https://ubuntutools.github.io/dictado/install.sh"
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
    assets: tuple[tuple[str, str], ...] = ()
    """(file name, download URL) of each file attached to the release."""

    def asset(self, suffix: str) -> str | None:
        return next((url for name, url in self.assets if name.endswith(suffix)), None)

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
    raw_assets = data.get("assets")
    assets = tuple(
        (a["name"], a["browser_download_url"])
        for a in (raw_assets if isinstance(raw_assets, list) else [])
        if isinstance(a, dict)
        and isinstance(a.get("name"), str)
        and isinstance(a.get("browser_download_url"), str)
    )
    return Release(
        version=tag.lstrip("v"),
        notes=notes if isinstance(notes, str) else "",
        page=page if isinstance(page, str) else f"https://github.com/{REPO}/releases",
        assets=assets,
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


DEB_PREFIX = Path("/opt/dictado")


def installed_from_deb() -> bool:
    """Whether this Dictado runs from the system-wide .deb package."""
    return DEB_PREFIX in Path(sys.prefix).parents or Path(sys.prefix) == DEB_PREFIX


def install(release: Release | None = None, log_line: Callable[[str], None] = log.info) -> bool:
    """Install `release`. Raises RuntimeError if it fails.

    Per-user installs run the official installer and are done when it returns
    (True). A .deb install downloads the new package and opens it in the App
    Center, where the user confirms it (returns False: not finished yet).
    """
    if installed_from_deb():
        url = release.asset(".deb") if release else None
        if not url:
            raise RuntimeError("This release has no .deb package yet.")
        return _open_deb(url, log_line)
    _run_installer(log_line)
    return True


def _open_deb(url: str, log_line: Callable[[str], None]) -> bool:
    folder = Path(tempfile.mkdtemp(prefix="dictado-update-"))
    package = folder / url.rsplit("/", 1)[-1]
    log_line(f"Downloading {package.name}")
    with urllib.request.urlopen(url, timeout=120) as response, package.open("wb") as out:  # noqa: S310
        out.write(response.read())
    log_line("Opening the App Center to install it")
    subprocess.Popen(["gio", "open", str(package)])  # noqa: S603, S607
    return False


def _run_installer(log_line: Callable[[str], None]) -> None:
    """Download and run the official per-user installer."""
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
