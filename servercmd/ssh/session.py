"""Paramiko SSH 交互会话（后台线程）。"""

from __future__ import annotations

import socket
import threading
import time
from typing import Callable

import paramiko
from PySide6.QtCore import QObject, Signal

from servercmd.crypto import decrypt_text
from servercmd.models import ConnStatus, ServerProfile
from servercmd.storage import KNOWN_HOSTS_FILE, ensure_app_dir


class InteractivePolicy(paramiko.MissingHostKeyPolicy):
    """首次连接询问；已知主机校验指纹。"""

    def __init__(self, ask_trust: Callable[[str, str], bool]):
        self._ask_trust = ask_trust

    def missing_host_key(self, client, hostname, key):
        fingerprint = key.get_base64()
        key_type = key.get_name()
        msg = f"{hostname}\n类型: {key_type}\n指纹: {fingerprint[:40]}..."
        if self._ask_trust(msg, fingerprint):
            client.get_host_keys().add(hostname, key_type, key)
            ensure_app_dir()
            client.save_host_keys(str(KNOWN_HOSTS_FILE))
            return
        raise paramiko.SSHException("用户拒绝了主机密钥")


class SshSession(QObject):
    data_received = Signal(bytes)
    status_changed = Signal(str)
    error_occurred = Signal(str)
    connected = Signal()
    disconnected = Signal()

    def __init__(self, profile: ServerProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.status = ConnStatus.IDLE
        self._client: paramiko.SSHClient | None = None
        self._channel: paramiko.Channel | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._write_lock = threading.Lock()
        self._cols = 120
        self._rows = 36
        self._ask_trust: Callable[[str, str], bool] | None = None
        self._auto_reconnect = False
        self._reconnect_left = 0

    def set_ask_trust(self, cb: Callable[[str, str], bool]) -> None:
        self._ask_trust = cb

    def set_auto_reconnect(self, enabled: bool, attempts: int = 3) -> None:
        self._auto_reconnect = enabled
        self._reconnect_left = attempts

    def _set_status(self, status: ConnStatus) -> None:
        self.status = status
        self.status_changed.emit(status.value)

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, name=f"ssh-{self.profile.name}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        self._auto_reconnect = False
        ch = self._channel
        client = self._client
        try:
            if ch is not None:
                ch.close()
        except Exception:
            pass
        try:
            if client is not None:
                client.close()
        except Exception:
            pass

    def write(self, data: bytes) -> None:
        ch = self._channel
        if not ch or ch.closed:
            return
        with self._write_lock:
            try:
                ch.send(data)
            except Exception as exc:
                self.error_occurred.emit(f"发送失败: {exc}")

    def resize(self, cols: int, rows: int) -> None:
        cols = max(20, cols)
        rows = max(5, rows)
        same = cols == self._cols and rows == self._rows
        self._cols = cols
        self._rows = rows
        ch = self._channel
        if not ch or ch.closed:
            return
        # 尺寸未变则跳过，避免拖动结束时重复 WINCH
        if same and getattr(self, "_last_sent_pty", None) == (cols, rows):
            return
        try:
            ch.resize_pty(width=self._cols, height=self._rows)
            self._last_sent_pty = (cols, rows)
        except Exception:
            pass

    def _run(self) -> None:
        while self._running:
            try:
                self._connect_once()
                self._read_loop()
            except Exception as exc:
                self._set_status(ConnStatus.ERROR)
                self.error_occurred.emit(str(exc))
            finally:
                self._cleanup_conn()

            if not self._running:
                break
            if self._auto_reconnect and self._reconnect_left > 0:
                self._reconnect_left -= 1
                self._set_status(ConnStatus.CONNECTING)
                time.sleep(2)
                continue
            break

        self._set_status(ConnStatus.DISCONNECTED)
        self.disconnected.emit()

    def _connect_once(self) -> None:
        self._set_status(ConnStatus.CONNECTING)
        client = paramiko.SSHClient()
        ensure_app_dir()
        if KNOWN_HOSTS_FILE.exists():
            try:
                client.load_host_keys(str(KNOWN_HOSTS_FILE))
            except Exception:
                pass
        client.set_missing_host_key_policy(
            InteractivePolicy(self._ask_trust) if self._ask_trust else paramiko.RejectPolicy()
        )

        connect_kwargs: dict = {
            "hostname": self.profile.host,
            "port": int(self.profile.port),
            "username": self.profile.username,
            "timeout": 15,
            "allow_agent": False,
            "look_for_keys": False,
            "banner_timeout": 20,
            "auth_timeout": 20,
        }

        if self.profile.auth_type == "privateKey":
            key_path = self.profile.private_key_path
            if not key_path:
                raise RuntimeError("未配置私钥路径")
            passphrase = decrypt_text(self.profile.passphrase_encrypted) or None
            pkey = None
            last_err: Exception | None = None
            for loader in (paramiko.Ed25519Key, paramiko.RSAKey, paramiko.ECDSAKey):
                try:
                    pkey = loader.from_private_key_file(key_path, password=passphrase)
                    break
                except Exception as exc:
                    last_err = exc
            if pkey is None:
                raise RuntimeError(f"无法加载私钥，请检查路径与口令: {last_err}")
            connect_kwargs["pkey"] = pkey
        else:
            password = decrypt_text(self.profile.password_encrypted)
            if not password:
                raise RuntimeError("未配置密码或解密失败")
            connect_kwargs["password"] = password

        try:
            client.connect(**connect_kwargs)
        except paramiko.AuthenticationException as exc:
            raise RuntimeError(f"认证失败: {exc}") from exc
        except (socket.timeout, TimeoutError) as exc:
            raise RuntimeError(f"连接超时: {self.profile.host}:{self.profile.port}") from exc
        except socket.gaierror as exc:
            raise RuntimeError(f"主机不可达/DNS 失败: {self.profile.host}") from exc
        except paramiko.SSHException as exc:
            raise RuntimeError(f"SSH 错误: {exc}") from exc
        except OSError as exc:
            raise RuntimeError(f"网络错误: {exc}") from exc

        transport = client.get_transport()
        if transport is None:
            raise RuntimeError("无法获取传输层")
        transport.set_keepalive(30)

        channel = transport.open_session()
        channel.get_pty(term="xterm-256color", width=self._cols, height=self._rows)
        channel.invoke_shell()
        channel.settimeout(0.1)

        self._client = client
        self._channel = channel
        self._set_status(ConnStatus.CONNECTED)
        self.connected.emit()

    def _read_loop(self) -> None:
        assert self._channel is not None
        ch = self._channel
        while self._running and not ch.closed:
            try:
                if ch.recv_ready():
                    data = ch.recv(8192)
                    if not data:
                        break
                    self.data_received.emit(data)
                elif ch.exit_status_ready():
                    break
                else:
                    time.sleep(0.02)
            except socket.timeout:
                continue
            except Exception as exc:
                if self._running:
                    self.error_occurred.emit(f"读取中断: {exc}")
                break

    def _cleanup_conn(self) -> None:
        try:
            if self._channel is not None:
                self._channel.close()
        except Exception:
            pass
        try:
            if self._client is not None:
                self._client.close()
        except Exception:
            pass
        self._channel = None
        self._client = None
