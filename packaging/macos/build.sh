#!/usr/bin/env bash
# Build dist/Tunebubble-macOS.dmg. Run from the repository root on macOS.
set -euo pipefail
ADAPTER_TAG=v0.9.1   # github.com/ungive/mediaremote-adapter (BSD-3-Clause)

python3 -m pip install -r requirements-qt.txt pyinstaller
VERSION=$(python3 -c "import tunebubble; print(tunebubble.__version__)")

# 1. MediaRemote Adapter: the only way to read "now playing" on macOS 15.4+
WORK=$(mktemp -d)
git clone --quiet --depth 1 --branch "$ADAPTER_TAG" https://github.com/ungive/mediaremote-adapter.git "$WORK/mra"
cmake -S "$WORK/mra" -B "$WORK/mra/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$WORK/mra/build" --config Release >/dev/null
VENDOR=tunebubble_qt/vendor/mediaremote-adapter
rm -rf "$VENDOR" && mkdir -p "$VENDOR"
cp "$WORK/mra/bin/mediaremote-adapter.pl" "$VENDOR/"
ditto "$WORK/mra/build/MediaRemoteAdapter.framework" "$VENDOR/MediaRemoteAdapter.framework"
cp "$WORK/mra/LICENSE" "$VENDOR/LICENSE"

# 2. The app
pyinstaller --noconfirm --clean --windowed --name Tunebubble \
  --icon packaging/macos/tunebubble.icns \
  --osx-bundle-identifier io.github.MandeliGui.Tunebubble \
  --add-data "data/icons:data/icons" \
  --exclude-module gi --exclude-module tunebubble.mpris --exclude-module tunebubble.x11 \
  --paths . packaging/qt_entry.py
APP=dist/Tunebubble.app

# The adapter goes in as-is (ditto keeps the framework's symlinks intact)
DEST="$APP/Contents/Frameworks/tunebubble_qt/vendor"
mkdir -p "$DEST" && ditto "$VENDOR" "$DEST/mediaremote-adapter"

PLIST="$APP/Contents/Info.plist"
plutil -replace CFBundleShortVersionString -string "$VERSION" "$PLIST"
plutil -replace CFBundleVersion -string "$VERSION" "$PLIST"
plutil -replace LSUIElement -bool true "$PLIST"   # menu bar app: no Dock icon
plutil -replace NSAppleEventsUsageDescription -string \
  "O Tunebubble lê a música que está tocando no Spotify, Música ou no YouTube Music do navegador." "$PLIST"

# Free ad-hoc signature (required to run on Apple Silicon). No Apple Developer account.
codesign --force --deep --sign - "$APP"

# 3. DMG with a shortcut to Applications
STAGE=$(mktemp -d)
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname Tunebubble -srcfolder "$STAGE" -ov -format UDZO dist/Tunebubble-macOS.dmg
echo "dist/Tunebubble-macOS.dmg"
