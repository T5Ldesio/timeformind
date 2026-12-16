#!/usr/bin/env bash
# Install Time for mind for the current user (the app itself needs no root).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

missing=()
/usr/bin/python3 -c "import PyQt5.QtWidgets, PyQt5.QtNetwork" 2>/dev/null || missing+=(python3-pyqt5)
/usr/bin/python3 -c "import numpy" 2>/dev/null || missing+=(python3-numpy)
command -v ffmpeg >/dev/null || missing+=(ffmpeg)
command -v pacat  >/dev/null || missing+=(pulseaudio-utils)
if [ ${#missing[@]} -gt 0 ]; then
  echo "Missing packages. Install them with:"
  echo "  sudo apt install ${missing[*]}"
  exit 1
fi

chmod +x "$ROOT/bin/time-for-mind" "$ROOT/scripts/fetch_audio.sh"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$ICON_DIR"
cp "$ROOT/time_for_mind/assets/time-for-mind.svg" "$ICON_DIR/time-for-mind.svg"
# refresh the icon cache if the user's hicolor theme has one
if [ -f "$HOME/.local/share/icons/hicolor/index.theme" ] && command -v gtk-update-icon-cache >/dev/null; then
  gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" || true
fi
ln -sf "$ROOT/bin/time-for-mind" "$HOME/.local/bin/time-for-mind"

cat > "$HOME/.local/share/applications/time-for-mind.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Time for mind
Comment=Meditation timer
Exec=$ROOT/bin/time-for-mind --show
Icon=time-for-mind
StartupWMClass=time-for-mind
Terminal=false
Categories=Utility;
DESKTOP

echo "Installed. Launch it from the applications menu or run: time-for-mind"
echo "To add background music, see the README (\"Background music\")."
