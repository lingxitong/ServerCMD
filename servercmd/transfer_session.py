"""后台可驻留的传输会话（关闭面板不中断）。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from uuid import uuid4

from PySide6.QtCore import QObject, Signal

from servercmd.fs_endpoint import FsEndpoint, TransferEngine
from servercmd.models import ServerProfile


@dataclass
class FileJob:
    id: str
    label: str
    percent: float = 0.0
    speed: float = 0.0
    status: str = "进行中"  # 进行中 / 完成 / 跳过 / 失败 / 已取消
    done: bool = False
    ok: bool = False


class TransferSession(QObject):
    job_progress = Signal(str, float, float)  # job_id, percent, speed
    job_finished = Signal(str, bool, str)  # job_id, ok, message
    summary_changed = Signal()

    def __init__(self, left: ServerProfile, right: ServerProfile, parent=None):
        super().__init__(parent)
        self.id = uuid4().hex[:10]
        self.left_profile = left
        self.right_profile = right
        self.created_at = time.time()
        # 挂到 session 下，避免关闭面板后被 GC 连带掐断连接
        self.left_ep = FsEndpoint(left, parent=self)
        self.right_ep = FsEndpoint(right, parent=self)
        self.engine = TransferEngine(parent=self)
        self.jobs: dict[str, FileJob] = {}
        self.resume = True
        self.skip_existing = True
        self._last_summary_emit = 0.0

        self.engine.progress.connect(self._on_progress)
        self.engine.finished.connect(self._on_finished)

    @property
    def title(self) -> str:
        lf = self.left_profile.ensure_fruit()
        rf = self.right_profile.ensure_fruit()
        return f"{lf}{self.left_profile.display_title()} ↔ {rf}{self.right_profile.display_title()}"

    @property
    def short_title(self) -> str:
        return f"📦 {self.left_profile.display_title()} ↔ {self.right_profile.display_title()}"

    def status_text(self) -> str:
        total = len(self.jobs)
        if total == 0:
            return "空闲"
        running = sum(1 for j in self.jobs.values() if not j.done)
        done = sum(1 for j in self.jobs.values() if j.done and j.ok)
        fail = sum(1 for j in self.jobs.values() if j.done and not j.ok)
        if running:
            return f"传输中 {done}/{total}"
        if fail:
            return f"完成(有失败) {done}/{total}"
        return f"已完成 {done}/{total}"

    def ensure_connected(self) -> None:
        """确保两端在线；已掉线则静默重连（关闭面板不会主动断开）。"""
        for ep in (self.left_ep, self.right_ep):
            if not ep.is_alive():
                ep.connect()

    def add_job(self, label: str) -> str:
        jid = uuid4().hex[:8]
        self.jobs[jid] = FileJob(id=jid, label=label)
        self.summary_changed.emit()
        return jid

    def start_transfer(
        self,
        job_id: str,
        from_left: bool,
        src_path: str,
        dst_path: str,
    ) -> None:
        src = self.left_ep if from_left else self.right_ep
        dst = self.right_ep if from_left else self.left_ep
        self.engine.transfer(
            job_id,
            src,
            src_path,
            dst,
            dst_path,
            resume=self.resume,
            skip_existing=self.skip_existing,
        )

    def cancel_all(self) -> None:
        for jid, job in self.jobs.items():
            if not job.done:
                self.engine.cancel(jid)
                job.status = "已取消"
                job.done = True
                job.ok = False
        self.summary_changed.emit()

    def destroy(self) -> None:
        self.cancel_all()
        try:
            self.left_ep.close()
        except Exception:
            pass
        try:
            self.right_ep.close()
        except Exception:
            pass

    def _on_progress(self, job_id: str, percent: float, speed: float) -> None:
        job = self.jobs.get(job_id)
        if job:
            job.percent = percent
            job.speed = speed
        self.job_progress.emit(job_id, percent, speed)
        # 节流：避免进度刷新打爆任务栏导致异常
        now = time.time()
        if now - self._last_summary_emit >= 0.5:
            self._last_summary_emit = now
            self.summary_changed.emit()

    def _on_finished(self, job_id: str, ok: bool, message: str) -> None:
        job = self.jobs.get(job_id)
        if job:
            job.done = True
            job.ok = ok
            job.percent = 100.0 if ok else job.percent
            job.status = message if ok else f"失败: {message}"
        self.job_finished.emit(job_id, ok, message)
        self.summary_changed.emit()


class TransferSessionManager(QObject):
    sessions_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sessions: dict[str, TransferSession] = {}
        self.active_id: str | None = None

    def all(self) -> list[TransferSession]:
        return list(self._sessions.values())

    def get(self, session_id: str) -> TransferSession | None:
        return self._sessions.get(session_id)

    def add(self, left: ServerProfile, right: ServerProfile) -> TransferSession:
        session = TransferSession(left, right, parent=self)
        session.summary_changed.connect(self.sessions_changed.emit)
        self._sessions[session.id] = session
        self.active_id = session.id
        self.sessions_changed.emit()
        return session

    def remove(self, session_id: str) -> None:
        session = self._sessions.pop(session_id, None)
        if session:
            session.destroy()
            session.setParent(None)
            session.deleteLater()
        if self.active_id == session_id:
            self.active_id = next(iter(self._sessions), None)
        self.sessions_changed.emit()

    def clear(self) -> None:
        for sid in list(self._sessions):
            self.remove(sid)
