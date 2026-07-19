"""SFTP 目录浏览与传输。"""

from __future__ import annotations

import os
import stat
import threading
import time
from dataclasses import dataclass
import paramiko
from PySide6.QtCore import QObject, Signal

from servercmd.crypto import decrypt_text
from servercmd.models import ServerProfile
from servercmd.storage import KNOWN_HOSTS_FILE, ensure_app_dir


@dataclass
class RemoteEntry:
    name: str
    path: str
    is_dir: bool
    size: int
    mtime: float


class SftpClient(QObject):
    listed = Signal(str, list)  # cwd, entries
    progress = Signal(str, float, float)  # task_id, percent, speed_bps
    finished = Signal(str, bool, str)  # task_id, ok, message
    error = Signal(str)

    def __init__(self, profile: ServerProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self._client: paramiko.SSHClient | None = None
        self._sftp: paramiko.SFTPClient | None = None
        self._lock = threading.Lock()
        self._cancel: set[str] = set()

    def connect(self) -> None:
        def work():
            try:
                client = paramiko.SSHClient()
                ensure_app_dir()
                if KNOWN_HOSTS_FILE.exists():
                    try:
                        client.load_host_keys(str(KNOWN_HOSTS_FILE))
                    except Exception:
                        pass
                client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                kwargs: dict = {
                    "hostname": self.profile.host,
                    "port": int(self.profile.port),
                    "username": self.profile.username,
                    "timeout": 15,
                    "allow_agent": False,
                    "look_for_keys": False,
                }
                if self.profile.auth_type == "privateKey":
                    pkey = self._load_key()
                    kwargs["pkey"] = pkey
                else:
                    kwargs["password"] = decrypt_text(self.profile.password_encrypted)
                client.connect(**kwargs)
                sftp = client.open_sftp()
                with self._lock:
                    self._client = client
                    self._sftp = sftp
                self.listdir(".")
            except Exception as exc:
                self.error.emit(str(exc))

        threading.Thread(target=work, daemon=True).start()

    def close(self) -> None:
        with self._lock:
            try:
                if self._sftp:
                    self._sftp.close()
            except Exception:
                pass
            try:
                if self._client:
                    self._client.close()
            except Exception:
                pass
            self._sftp = None
            self._client = None

    def _load_key(self) -> paramiko.PKey:
        key_path = self.profile.private_key_path
        passphrase = decrypt_text(self.profile.passphrase_encrypted) or None
        last_err: Exception | None = None
        for loader in (paramiko.Ed25519Key, paramiko.RSAKey, paramiko.ECDSAKey):
            try:
                return loader.from_private_key_file(key_path, password=passphrase)
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"无法加载私钥: {last_err}")

    def _sftp_or_raise(self) -> paramiko.SFTPClient:
        with self._lock:
            if self._sftp is None:
                raise RuntimeError("SFTP 未连接")
            return self._sftp

    def listdir(self, path: str) -> None:
        def work():
            try:
                sftp = self._sftp_or_raise()
                cwd = sftp.normalize(path)
                entries: list[RemoteEntry] = []
                for attr in sftp.listdir_attr(cwd):
                    name = attr.filename
                    if name in (".", ".."):
                        continue
                    mode = attr.st_mode or 0
                    is_dir = stat.S_ISDIR(mode)
                    full = cwd.rstrip("/") + "/" + name if cwd != "/" else "/" + name
                    entries.append(
                        RemoteEntry(
                            name=name,
                            path=full,
                            is_dir=is_dir,
                            size=int(attr.st_size or 0),
                            mtime=float(attr.st_mtime or 0),
                        )
                    )
                entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
                self.listed.emit(cwd, entries)
            except Exception as exc:
                self.error.emit(str(exc))

        threading.Thread(target=work, daemon=True).start()

    def cancel(self, task_id: str) -> None:
        self._cancel.add(task_id)

    def upload(self, task_id: str, local_path: str, remote_path: str) -> None:
        self._transfer(task_id, local_path, remote_path, upload=True)

    def download(self, task_id: str, remote_path: str, local_path: str) -> None:
        self._transfer(task_id, local_path, remote_path, upload=False)

    def _transfer(self, task_id: str, local_path: str, remote_path: str, upload: bool) -> None:
        def work():
            try:
                sftp = self._sftp_or_raise()
                total = os.path.getsize(local_path) if upload else sftp.stat(remote_path).st_size or 0
                transferred = 0
                t0 = time.time()
                last_emit = 0.0

                def cb(sent: int, _total: int = 0):
                    nonlocal transferred, last_emit
                    if task_id in self._cancel:
                        raise RuntimeError("已取消")
                    transferred = sent
                    now = time.time()
                    if now - last_emit < 0.1:
                        return
                    last_emit = now
                    elapsed = max(now - t0, 0.001)
                    speed = transferred / elapsed
                    percent = (transferred / total * 100.0) if total else 0.0
                    self.progress.emit(task_id, percent, speed)

                if upload:
                    sftp.put(local_path, remote_path, callback=cb)
                else:
                    os.makedirs(os.path.dirname(local_path) or ".", exist_ok=True)
                    sftp.get(remote_path, local_path, callback=cb)
                self.progress.emit(task_id, 100.0, 0.0)
                self.finished.emit(task_id, True, "完成")
            except Exception as exc:
                self.finished.emit(task_id, False, str(exc))
            finally:
                self._cancel.discard(task_id)

        threading.Thread(target=work, daemon=True).start()
