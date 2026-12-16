#!/usr/bin/env bash
# Remove the launcher, menu entry and autostart entry. Settings and music in
# ~/.config/time-for-mind and ~/.local/share/time-for-mind are kept.
set -euo pipefail
rm -f "$HOME/.local/bin/time-for-mind" \
      "$HOME/.local/share/applications/time-for-mind.desktop" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/time-for-mind.svg" \
      "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/time-for-mind.desktop"
echo "Uninstalled. Your settings and music files were left in place."
