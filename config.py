"""Load and validate settings."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, fields
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE_DIR / "config" / "settings.json"
STATE_PATH = BASE_DIR / "data" / "state.json"
LOG_PATH = BASE_DIR / "logs" / "activity.log"


@dataclass
class Settings:
    scan_roots: list[str] = field(default_factory=lambda: ["~/projects"])
    allowlist: list[str] = field(default_factory=list)  # if non-empty, ONLY these repos are touched
    max_depth: int = 3
    exclude_dirs: list[str] = field(default_factory=lambda: ["node_modules", ".venv", "venv", "__pycache__"])
    exclude_file_patterns: list[str] = field(default_factory=lambda: [".env", ".env.*", "*.pem", "*.key", "id_rsa*"])
    schedule_time: str = "18:00"
    timezone: str | None = None
    remote: str = "origin"
    branches: list[str] = field(default_factory=lambda: ["main", "master"])
    commit_message_prefix: str = "chore: daily auto-commit"
    push_retries: int = 3
    retry_delay_seconds: int = 5
    use_watcher: bool = False
    dry_run: bool = True  # safe default: nothing is committed or pushed until you opt in

    def schedule_hm(self) -> tuple[int, int]:
        h, m = self.schedule_time.split(":")
        return int(h), int(m)


def load_settings(path: str | Path | None = None) -> Settings:
    path = Path(path) if path else DEFAULT_CONFIG
    data = json.loads(path.read_text()) if path.exists() else {}
    unknown = set(data) - {f.name for f in fields(Settings)}
    if unknown:
        raise ValueError(f"Unknown setting(s): {', '.join(sorted(unknown))}")
    s = Settings(**data)
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s.schedule_time):
        raise ValueError("schedule_time must be HH:MM (24h)")
    if s.max_depth < 0 or s.push_retries < 1:
        raise ValueError("max_depth must be >= 0 and push_retries >= 1")
    return s
