#!/usr/bin/env bash
# Install Tunebubble for the current user only (no sudo), into ~/.local.
#   ./install.sh            install / update
#   ./install.sh --uninstall
set -euo pipefail
cd "$(dirname "$0")"

APP_ID=io.github.MandeliGui.Tunebubble
PREFIX="${PREFIX:-$HOME/.local}"
SHARE="$PREFIX/share"

if [[ "${1:-}" == "--uninstall" ]]; then
    rm -rf "$SHARE/tunebubble"
    rm -f "$PREFIX/bin/tunebubble" \
          "$SHARE/applications/$APP_ID.desktop" \
          "$SHARE/metainfo/$APP_ID.metainfo.xml" \
          "$SHARE/icons/hicolor/scalable/apps/$APP_ID.svg" \
          "$SHARE/icons/hicolor/symbolic/apps/$APP_ID.gear-symbolic.svg" \
          "$SHARE/icons/hicolor/symbolic/apps/$APP_ID-symbolic.svg" \
          "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/$APP_ID.desktop"
    echo "Tunebubble removido. (Suas configurações ficaram em ~/.config/tunebubble)"
    exit 0
fi

if ! python3 -c 'import gi; gi.require_version("Gtk","4.0"); gi.require_version("Adw","1")' 2>/dev/null; then
    echo "Faltam dependências. No Ubuntu/Debian/Mint, rode:"
    echo "  sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1"
    exit 1
fi

install -Dm755 bin/tunebubble "$PREFIX/bin/tunebubble"
rm -rf "$SHARE/tunebubble"
mkdir -p "$SHARE/tunebubble"
cp -r tunebubble "$SHARE/tunebubble/"
find "$SHARE/tunebubble" -name __pycache__ -prune -exec rm -rf {} +
install -Dm644 "data/$APP_ID.desktop" -t "$SHARE/applications"
install -Dm644 "data/$APP_ID.metainfo.xml" -t "$SHARE/metainfo"
install -Dm644 "data/icons/$APP_ID.svg" -t "$SHARE/icons/hicolor/scalable/apps"
install -Dm644 data/icons/hicolor/symbolic/apps/*.svg -t "$SHARE/icons/hicolor/symbolic/apps"
# The menu entry must point at the installed launcher, wherever ~/.local/bin is.
sed -i "s#^Exec=.*#Exec=$PREFIX/bin/tunebubble#" "$SHARE/applications/$APP_ID.desktop"

if [[ "${1:-}" == "--autostart" ]]; then
    mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
    cp "$SHARE/applications/$APP_ID.desktop" "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/"
fi

update-desktop-database "$SHARE/applications" 2>/dev/null || true
echo "Tunebubble instalado! Procure por \"Tunebubble\" no menu de aplicativos."
