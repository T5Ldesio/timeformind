"""Persistent settings stored as JSON under XDG config dir."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_ID = "time-for-mind"
APP_NAME = "Time for mind"

PRESETS = (5, 10, 15)  # minutes
CUSTOM = "custom"


def _xdg(var: str, default: str) -> Path:
    return Path(os.environ.get(var) or Path.home() / default)


CONFIG_DIR = _xdg("XDG_CONFIG_HOME", ".config") / APP_ID
DATA_DIR = _xdg("XDG_DATA_HOME", ".local/share") / APP_ID
CONFIG_FILE = CONFIG_DIR / "config.json"
AUDIO_EXTS = (".opus", ".ogg", ".m4a", ".mp3", ".webm", ".flac", ".wav")


@dataclass
class Settings:
    last_choice: str = "10"          # "5" | "10" | "15" | "custom"
    custom_minutes: int = 20
    fade_seconds: int = 60           # fade-out length at the end of a session
    fade_in_seconds: int = 5
    volume: int = 80                 # 0..100
    show_floating: bool = True
    floating_pos: list[int] | None = field(default=None)
    audio_path: str = ""             # empty -> first audio file found in DATA_DIR

    # -- helpers -------------------------------------------------------
    def last_minutes(self) -> int:
        if self.last_choice == CUSTOM:
            return self.custom_minutes
        try:
            return int(self.last_choice)
        except ValueError:
            return 10

    def resolve_audio(self) -> Path | None:
        if self.audio_path:
            p = Path(self.audio_path).expanduser()
            return p if p.is_file() else None
        if DATA_DIR.is_dir():
            for f in sorted(DATA_DIR.iterdir()):
                if f.suffix.lower() in AUDIO_EXTS and f.stem.startswith("music"):
                    return f
        return None

    # -- persistence ---------------------------------------------------
    @classmethod
    def load(cls) -> "Settings":
        s = cls()
        try:
            data = json.loads(CONFIG_FILE.read_text())
        except (OSError, ValueError):
            return s
        for k, v in data.items():
            if hasattr(s, k):
                setattr(s, k, v)
        return s

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2))
        tmp.replace(CONFIG_FILE)
