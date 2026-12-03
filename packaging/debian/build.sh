#!/usr/bin/env bash
# Builds dist/dictado_<version>_all.deb: a system-wide install that users can
# open with the App Center (double click), without typing commands.
#
# The package ships Dictado's wheel; postinst creates /opt/dictado/venv and
# installs it there with pip, so the Python dependencies match the system's
# Python version.
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"
version="$(python3 -c 'import re,pathlib; print(re.search(r"__version__ = \"(.+)\"", pathlib.Path("src/dictado/__init__.py").read_text())[1])')"
uuid="dictado@dictado.dev"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

echo "Building dictado $version"
python3 -m pip wheel --quiet --no-deps --wheel-dir "$stage/opt/dictado/wheels" .

install -d "$stage/usr/bin"
cat > "$stage/usr/bin/dictado" <<'SH'
#!/bin/sh
exec /opt/dictado/venv/bin/dictado "$@"
SH
chmod 755 "$stage/usr/bin/dictado"

install -d "$stage/usr/share/gnome-shell/extensions"
cp -r "extension/$uuid" "$stage/usr/share/gnome-shell/extensions/"

install -Dm644 /dev/stdin "$stage/usr/lib/systemd/user/dictado.service" \
    < <(sed "s|@BIN@|/usr/bin/dictado|" data/dictado.service.in)
install -Dm644 /dev/stdin "$stage/usr/share/dbus-1/services/dev.dictado.Dictado.service" \
    < <(sed "s|@BIN@|/usr/bin/dictado|" data/dev.dictado.Dictado.service.in)
install -Dm644 data/dev.dictado.App.desktop "$stage/usr/share/applications/dev.dictado.App.desktop"
install -Dm644 data/dev.dictado.Dictado.svg "$stage/usr/share/icons/hicolor/scalable/apps/dev.dictado.Dictado.svg"
install -Dm644 data/99-dictado-echo-cancel.conf "$stage/usr/share/doc/dictado/examples/99-dictado-echo-cancel.conf"
install -Dm644 LICENSE "$stage/usr/share/doc/dictado/copyright"
install -Dm644 CHANGELOG.md "$stage/usr/share/doc/dictado/CHANGELOG.md"

install -d "$stage/DEBIAN"
size="$(du -sk --exclude=DEBIAN "$stage" | cut -f1)"
sed -e "s/@VERSION@/$version/" -e "s/@SIZE@/$size/" packaging/debian/DEBIAN/control.in > "$stage/DEBIAN/control"
install -m755 packaging/debian/DEBIAN/postinst packaging/debian/DEBIAN/prerm packaging/debian/DEBIAN/postrm "$stage/DEBIAN/"

mkdir -p dist
deb="dist/dictado_${version}_all.deb"
dpkg-deb --root-owner-group --build "$stage" "$deb" >/dev/null
sha256sum "$deb" | sed "s|dist/||" > "$deb.sha256"
echo "Built $deb"
