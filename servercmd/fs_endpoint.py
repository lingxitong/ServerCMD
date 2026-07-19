"""统一本地 / SFTP 文件端点，支持列表、续传、跳过。

注意：paramiko 的 SFTPClient 非线程安全。所有远程操作必须通过
同一把 RLock 串行，否则会出现 “Garbage packet received”。
"""

from __future__ import annotations

import os
import stat
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import paramiko
from PySide6.QtCore import QObject, Signal

from servercmd.crypto import decrypt_text
from servercmd.models import ServerProfile
from servercmd.storage import KNOWN_HOSTS_FILE, ensure_app_dir


@dataclass
class FsEntry:
    name: str
    path: str
    is_dir: bool
    size: int
    mtime: float


@contextmanager
def _lock_endpoints(*eps: "FsEndpoint"):
    """按固定顺序加锁，避免多端点死锁。"""
    unique: list[FsEndpoint] = []
    seen: set[int] = set()
    for e in eps:
        i = id(e)
        if i not in seen:
            seen.add(i)
            unique.append(e)
    unique.sort(key=lambda e: id(e))
    for e in unique:
        e._lock.acquire()
    try:
        yield
    finally:
        for e in reversed(unique):
            e._lock.release()


class FsEndpoint(QObject):
    listed = Signal(str, list)
    error = Signal(str)
    ready = Signal()

    def __init__(self, profile: ServerProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.is_local = bool(getattr(profile, "is_local", False) or profile.id == "local")
        self.cwd = str(Path.home()) if self.is_local else "."
        self._client: paramiko.SSHClient | None = None
        self._sftp: paramiko.SFTPClient | None = None
        self._lock = threading.RLock()
        self._alive = False
        self._connecting = False

    def is_alive(self) -> bool:
        if self.is_local:
            return self._alive
        client = self._client
        sftp = self._sftp
        if not client or not sftp:
            return False
        try:
            transport = client.get_transport()
            return transport is not None and transport.is_active()
        except Exception:
            return False

    def connect(self) -> None:
        """建立连接。已连接则直接 ready，不强制刷新目录（避免与传输并发）。"""
        if self.is_alive():
            self.ready.emit()
            return
        with self._lock:
            if self._connecting:
                return
            self._connecting = True

        def work():
            try:
                with self._lock:
                    if self._client or self._sftp:
                        self._force_close_sockets_unlocked()
                if self.is_local:
                    self.cwd = str(Path.home())
                    self._alive = True
                    self.ready.emit()
                    return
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
                    "banner_timeout": 30,
                }
                if self.profile.auth_type == "privateKey":
                    kwargs["pkey"] = self._load_key()
                else:
                    kwargs["password"] = decrypt_text(self.profile.password_encrypted)
                client.connect(**kwargs)
                transport = client.get_transport()
                if transport is not None:
                    transport.set_keepalive(30)
                sftp = client.open_sftp()
                with self._lock:
                    self._client = client
                    self._sftp = sftp
                    self._alive = True
                    try:
                        self.cwd = sftp.normalize(".")
                    except Exception:
                        self.cwd = "."
                self.ready.emit()
            except Exception as exc:
                self._alive = False
                self.error.emit(str(exc))
            finally:
                with self._lock:
                    self._connecting = False

        threading.Thread(target=work, daemon=True, name=f"fs-conn-{self.profile.id[:8]}").start()

    def _force_close_sockets_unlocked(self) -> None:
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
        self._alive = False

    def close(self) -> None:
        """真正关闭连接（仅删除任务 / 退出应用时调用）。"""
        with self._lock:
            self._connecting = False
            self._force_close_sockets_unlocked()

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

    def _require_sftp(self) -> paramiko.SFTPClient:
        """调用方必须已持有 self._lock。"""
        if self._sftp is None or self._client is None:
            raise RuntimeError("SFTP 未连接")
        transport = self._client.get_transport()
        if transport is None or not transport.is_active():
            self._alive = False
            raise RuntimeError("SFTP 未连接")
        return self._sftp

    def listdir(self, path: str | None = None) -> None:
        path = path or self.cwd

        def work():
            try:
                if self.is_local:
                    p = Path(path).expanduser().resolve()
                    if not p.is_dir():
                        raise RuntimeError(f"不是目录: {p}")
                    entries: list[FsEntry] = []
                    for child in p.iterdir():
                        try:
                            st = child.stat()
                            entries.append(
                                FsEntry(
                                    name=child.name,
                                    path=str(child),
                                    is_dir=child.is_dir(),
                                    size=int(st.st_size),
                                    mtime=float(st.st_mtime),
                                )
                            )
                        except OSError:
                            continue
                    entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
                    self.cwd = str(p)
                    self.listed.emit(self.cwd, entries)
                    return

                with self._lock:
                    sftp = self._require_sftp()
                    cwd = sftp.normalize(path)
                    entries = []
                    for attr in sftp.listdir_attr(cwd):
                        name = attr.filename
                        if name in (".", ".."):
                            continue
                        mode = attr.st_mode or 0
                        is_dir = stat.S_ISDIR(mode)
                        full = cwd.rstrip("/") + "/" + name if cwd != "/" else "/" + name
                        entries.append(
                            FsEntry(
                                name=name,
                                path=full,
                                is_dir=is_dir,
                                size=int(attr.st_size or 0),
                                mtime=float(attr.st_mtime or 0),
                            )
                        )
                    entries.sort(key=lambda e: (not e.is_dir, e.name.lower()))
                    self.cwd = cwd
                self.listed.emit(cwd, entries)
            except Exception as exc:
                self.error.emit(str(exc))

        threading.Thread(target=work, daemon=True, name="fs-listdir").start()

    def cd(self, target: str) -> None:
        target = (target or "").strip()
        if not target:
            self.listdir(self.cwd)
            return
        if target == "~":
            if self.is_local:
                self.listdir(str(Path.home()))
            else:
                self.listdir(".")
            return
        if self.is_local:
            base = Path(self.cwd)
            path = Path(target) if os.path.isabs(target) else (base / target)
            self.listdir(str(path))
            return
        if target.startswith("/"):
            self.listdir(target)
        else:
            base = self.cwd.rstrip("/") + "/" if self.cwd != "/" else "/"
            self.listdir(base + target)

    def parent_dir(self) -> str:
        if self.is_local:
            return str(Path(self.cwd).parent)
        if self.cwd in ("/", ""):
            return "/"
        return self.cwd.rsplit("/", 1)[0] or "/"

    def exists(self, path: str) -> bool:
        try:
            if self.is_local:
                return Path(path).exists()
            with self._lock:
                self._require_sftp().stat(path)
            return True
        except Exception:
            return False

    def size_of(self, path: str) -> int:
        if self.is_local:
            return int(Path(path).stat().st_size)
        with self._lock:
            return int(self._require_sftp().stat(path).st_size or 0)

    def join(self, name: str) -> str:
        if self.is_local:
            return str(Path(self.cwd) / name)
        if self.cwd == "/":
            return "/" + name
        return self.cwd.rstrip("/") + "/" + name

    def open_read(self, path: str, offset: int = 0):
        """调用远程时须已持有 self._lock。"""
        if self.is_local:
            f = open(path, "rb")
            if offset:
                f.seek(offset)
            return f
        f = self._require_sftp().file(path, "rb")
        if offset:
            f.seek(offset)
        return f

    def open_write(self, path: str, append: bool = False):
        """调用远程时须已持有 self._lock。"""
        if self.is_local:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            return open(path, "ab" if append else "wb")
        parent = path.rsplit("/", 1)[0] or "/"
        sftp = self._require_sftp()
        try:
            sftp.stat(parent)
        except Exception:
            self._mkdir_p_unlocked(parent)
        mode = "ab" if append else "wb"
        return sftp.file(path, mode)

    def _mkdir_p_unlocked(self, path: str) -> None:
        if path in ("", "/"):
            return
        parts = path.strip("/").split("/")
        cur = ""
        sftp = self._require_sftp()
        for part in parts:
            cur += "/" + part
            try:
                sftp.stat(cur)
            except Exception:
                try:
                    sftp.mkdir(cur)
                except Exception:
                    pass


class TransferEngine(QObject):
    progress = Signal(str, float, float)  # id, percent, speed
    finished = Signal(str, bool, str)  # id, ok, message

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cancel: set[str] = set()

    def cancel(self, task_id: str) -> None:
        self._cancel.add(task_id)

    def transfer(
        self,
        task_id: str,
        src: FsEndpoint,
        src_path: str,
        dst: FsEndpoint,
        dst_path: str,
        *,
        resume: bool = True,
        skip_existing: bool = True,
    ) -> None:
        def work():
            # 整个传输期间独占两端，杜绝与 listdir 并发导致 Garbage packet
            with _lock_endpoints(src, dst):
                try:
                    src_size = src.size_of(src_path)
                    dest_exists = dst.exists(dst_path)
                    dest_size = dst.size_of(dst_path) if dest_exists else 0

                    if skip_existing and dest_exists and dest_size == src_size and src_size > 0:
                        self.progress.emit(task_id, 100.0, 0.0)
                        self.finished.emit(task_id, True, "跳过(已存在)")
                        return

                    offset = 0
                    append = False
                    mode_msg = "传输"
                    if resume and dest_exists and 0 < dest_size < src_size:
                        offset = dest_size
                        append = True
                        mode_msg = "续传"
                    elif dest_exists and not resume and not skip_existing:
                        offset = 0
                        append = False

                    rf = src.open_read(src_path, offset)
                    wf = dst.open_write(dst_path, append=append)
                    transferred = offset
                    t0 = time.time()
                    last_emit = 0.0
                    chunk = 64 * 1024
                    try:
                        while True:
                            if task_id in self._cancel:
                                raise RuntimeError("已取消")
                            data = rf.read(chunk)
                            if not data:
                                break
                            wf.write(data)
                            transferred += len(data)
                            now = time.time()
                            if now - last_emit >= 0.15:
                                last_emit = now
                                elapsed = max(now - t0, 0.001)
                                speed = (transferred - offset) / elapsed
                                percent = transferred / src_size * 100.0 if src_size else 100.0
                                self.progress.emit(task_id, min(percent, 100.0), speed)
                    finally:
                        try:
                            rf.close()
                        except Exception:
                            pass
                        try:
                            wf.close()
                        except Exception:
                            pass

                    self.progress.emit(task_id, 100.0, 0.0)
                    self.finished.emit(task_id, True, f"{mode_msg}完成")
                except Exception as exc:
                    self.finished.emit(task_id, False, str(exc))
                finally:
                    self._cancel.discard(task_id)

        threading.Thread(target=work, daemon=True, name=f"xfer-{task_id}").start()
