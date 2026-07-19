"""数据模型。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4
import time


class AuthType(str, Enum):
    PASSWORD = "password"
    PRIVATE_KEY = "privateKey"


class ConnStatus(str, Enum):
    IDLE = "idle"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"

    @property
    def badge(self) -> str:
        return {
            ConnStatus.IDLE: "[ ]",
            ConnStatus.CONNECTING: "[~]",
            ConnStatus.CONNECTED: "[*]",
            ConnStatus.DISCONNECTED: "[-]",
            ConnStatus.ERROR: "[!]",
        }[self]


@dataclass
class ServerProfile:
    id: str = field(default_factory=lambda: uuid4().hex)
    name: str = ""
    host: str = ""
    port: int = 22
    username: str = "root"
    auth_type: str = AuthType.PASSWORD.value
    password_encrypted: str = ""
    private_key_path: str = ""
    passphrase_encrypted: str = ""
    group: str = "默认"
    remark: str = ""
    sort_order: int = 0
    fruit_icon: str = ""
    is_local: bool = False
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def display_title(self) -> str:
        return self.name or f"{self.username}@{self.host}"

    def ensure_fruit(self) -> str:
        if not self.fruit_icon:
            from servercmd.fruits import fruit_for_id

            self.fruit_icon = fruit_for_id(self.id, self.is_local)
        return self.fruit_icon

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ServerProfile":
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        obj = cls(**{k: v for k, v in data.items() if k in known})
        obj.ensure_fruit()
        return obj

    @staticmethod
    def local_profile() -> "ServerProfile":
        from servercmd.fruits import LOCAL_FRUIT

        return ServerProfile(
            id="local",
            name="本地",
            host="localhost",
            port=0,
            username=os_user(),
            group="本机",
            remark="本机文件系统",
            sort_order=-1000,
            fruit_icon=LOCAL_FRUIT,
            is_local=True,
        )


def os_user() -> str:
    import getpass

    try:
        return getpass.getuser()
    except Exception:
        return "user"


@dataclass
class SessionInfo:
    id: str = field(default_factory=lambda: uuid4().hex)
    server_id: str | None = None
    title: str = "会话"
    status: str = ConnStatus.IDLE.value
    created_at: float = field(default_factory=time.time)
