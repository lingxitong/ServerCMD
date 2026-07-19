"""服务器配置本地持久化（JSON）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from servercmd.models import ServerProfile

APP_DIR = Path.home() / "AppData" / "Roaming" / "ServerCMD"
SERVERS_FILE = APP_DIR / "servers.json"
KNOWN_HOSTS_FILE = APP_DIR / "known_hosts"


def ensure_app_dir() -> Path:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    return APP_DIR


def load_servers() -> list[ServerProfile]:
    ensure_app_dir()
    if not SERVERS_FILE.exists():
        return []
    try:
        raw = json.loads(SERVERS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    items = raw.get("servers", []) if isinstance(raw, dict) else raw
    servers = [ServerProfile.from_dict(x) for x in items if isinstance(x, dict)]
    servers.sort(key=lambda s: (s.group, s.sort_order, s.name.lower()))
    return servers


def save_servers(servers: Iterable[ServerProfile]) -> None:
    ensure_app_dir()
    payload = {
        "version": 1,
        "servers": [s.to_dict() for s in servers],
    }
    tmp = SERVERS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(SERVERS_FILE)


def export_servers(servers: Iterable[ServerProfile], path: Path, include_secrets: bool = False) -> None:
    data = []
    for s in servers:
        d = s.to_dict()
        if not include_secrets:
            d["password_encrypted"] = ""
            d["passphrase_encrypted"] = ""
        data.append(d)
    path.write_text(
        json.dumps({"version": 1, "servers": data}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def import_servers(path: Path) -> list[ServerProfile]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw.get("servers", []) if isinstance(raw, dict) else raw
    return [ServerProfile.from_dict(x) for x in items if isinstance(x, dict)]
