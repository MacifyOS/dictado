#!/usr/bin/env bash
# One-line installer for Dictado:
#   curl -fsSL https://ubuntutools.github.io/dictado/install.sh | bash
# Installs any missing system packages with apt, downloads the latest
# GitHub release, checks its SHA-256 fingerprint and runs its install.sh
# (everything else is for your user only).
set -euo pipefail

REPO="UbuntuTools/dictado"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/dictado/src"

say() { printf '\033[1m→ %s\033[0m\n' "$*"; }
fail() { printf '\033[31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

# System packages Dictado needs. Each one is checked by what it provides, so
# nothing is installed when it already works; only the missing ones are
# installed with apt, which asks for your password once.
missing=()
need() { "${@:2}" >/dev/null 2>&1 || missing+=("$1"); }
need python3-venv   python3 -c 'import venv, ensurepip'
need python3-gi     python3 -c 'import gi'
need gir1.2-gtk-4.0 python3 -c 'import gi; gi.require_version("Gtk", "4.0")'
need gir1.2-adw-1   python3 -c 'import gi; gi.require_version("Adw", "1")'
need ffmpeg         command -v ffmpeg
need pipewire-bin   command -v pw-record
if (( ${#missing[@]} )); then
    say "Installing system packages: ${missing[*]}"
    command -v apt-get >/dev/null || fail "apt-get not found. Install by hand: ${missing[*]}"
    # Read the password from the terminal even when this script comes from a pipe.
    # shellcheck disable=SC2024  # the redirect is meant for sudo itself, not for root
    sudo apt-get install -y "${missing[@]}" </dev/tty || fail "Could not install: ${missing[*]}"
fi

for cmd in curl tar python3 sha256sum; do
    command -v "$cmd" >/dev/null || fail "Missing '$cmd'."
done
python3 -c 'import venv, ensurepip' 2>/dev/null || fail "python3-venv is not working."

say "Looking up the latest release"
read -r TAG URL DIGEST < <(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest" | python3 -c '
import json, sys
r = json.load(sys.stdin)
a = next(a for a in r["assets"] if a["name"].endswith(".tar.gz"))
print(r["tag_name"], a["browser_download_url"], (a.get("digest") or "").removeprefix("sha256:") or "-")
')

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
say "Downloading Dictado $TAG"
curl -fsSL "$URL" -o "$tmp/dictado.tar.gz"
if [[ "$DIGEST" != "-" ]]; then
    echo "$DIGEST  $tmp/dictado.tar.gz" | sha256sum -c --quiet - || fail "SHA-256 fingerprint does not match."
fi

rm -rf "$DEST"
mkdir -p "$DEST"
tar -xzf "$tmp/dictado.tar.gz" -C "$DEST" --strip-components=1
cd "$DEST"
./install.sh
