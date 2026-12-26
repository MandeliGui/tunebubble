#!/usr/bin/env bash
# Build dist/tunebubble.deb (architecture: all). Needs only dpkg-deb.
set -euo pipefail
cd "$(dirname "$0")/.."

APP_ID=io.github.MandeliGui.Tunebubble
VERSION=$(python3 -c 'import re;print(re.search(r"\"(.+)\"", open("tunebubble/__init__.py").read()).group(1))')
ROOT=$(mktemp -d)
trap 'rm -rf "$ROOT"' EXIT

install -Dm755 bin/tunebubble "$ROOT/usr/bin/tunebubble"
mkdir -p "$ROOT/usr/share/tunebubble"
cp -r tunebubble "$ROOT/usr/share/tunebubble/"
find "$ROOT" -name __pycache__ -prune -exec rm -rf {} +
install -Dm644 "data/$APP_ID.desktop" -t "$ROOT/usr/share/applications"
install -Dm644 "data/$APP_ID.metainfo.xml" -t "$ROOT/usr/share/metainfo"
install -Dm644 "data/icons/$APP_ID.svg" -t "$ROOT/usr/share/icons/hicolor/scalable/apps"
install -Dm644 data/icons/hicolor/symbolic/apps/*.svg -t "$ROOT/usr/share/icons/hicolor/symbolic/apps"
install -Dm644 LICENSE "$ROOT/usr/share/doc/tunebubble/copyright"

mkdir -p "$ROOT/DEBIAN"
cat > "$ROOT/DEBIAN/control" <<CONTROL
Package: tunebubble
Version: $VERSION
Architecture: all
Maintainer: Guilherme Mandeli <https://github.com/MandeliGui>
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0 (>= 4.10), gir1.2-adw-1 (>= 1.4), libx11-6
Recommends: gir1.2-gstreamer-1.0, gstreamer1.0-plugins-good, gstreamer1.0-pulseaudio, gnome-shell-extension-appindicator
Section: sound
Priority: optional
Homepage: https://github.com/MandeliGui/tunebubble
Description: Floating mini player for what you are listening to
 Always-on-top bubble with the title, artist and album art of the music
 playing on YouTube Music in the browser, or in any MPRIS player.
CONTROL

mkdir -p dist
dpkg-deb --root-owner-group --build "$ROOT" "dist/tunebubble_${VERSION}_all.deb" >/dev/null
cp "dist/tunebubble_${VERSION}_all.deb" dist/tunebubble.deb
echo "dist/tunebubble_${VERSION}_all.deb"
