"""Toggle XDG autostart entry (respected by XFCE "Session and Startup")."""

from __future__ import annotations

import os
from pathlib import Path

from .config import APP_ID, APP_NAME

AUTOSTART_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / f"{APP_ID}.desktop"
LAUNCHER = Path(__file__).resolve().parent.parent / "bin" / APP_ID


def is_enabled() -> bool:
    if not AUTOSTART_FILE.is_file():
        return False
    text = AUTOSTART_FILE.read_text()
    return "Hidden=true" not in text and "X-GNOME-Autostart-enabled=false" not in text


def set_enabled(enabled: bool) -> None:
    if not enabled:
        AUTOSTART_FILE.unlink(missing_ok=True)
        return
    AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
    AUTOSTART_FILE.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_NAME}\n"
        "Comment=Meditation timer\n"
        f"Exec={LAUNCHER}\n"
        "Icon=time-for-mind\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )
