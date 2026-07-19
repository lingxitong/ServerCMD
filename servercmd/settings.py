"""应用设置持久化。"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from servercmd.storage import APP_DIR, ensure_app_dir

SETTINGS_FILE = APP_DIR / "settings.json"


@dataclass
class AppSettings:
    theme: str = "glass"
    font_size: int = 12
    auto_reconnect: bool = True
    reconnect_attempts: int = 3
    ctrl_c_copy: bool = False
    window_width: int = 1280
    window_height: int = 800
    splitter_left: int = 300
    view_mode: str = "single"
    auto_split_on_multi: bool = True
    sound_enabled: bool = True
    transfer_resume: bool = True
    transfer_skip_existing: bool = True


def load_settings() -> AppSettings:
    ensure_app_dir()
    if not SETTINGS_FILE.exists():
        return AppSettings()
    try:
        raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()
    known = {f.name for f in fields(AppSettings)}
    data = {k: v for k, v in raw.items() if k in known}
    return AppSettings(**data)


def save_settings(settings: AppSettings) -> None:
    ensure_app_dir()
    SETTINGS_FILE.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
