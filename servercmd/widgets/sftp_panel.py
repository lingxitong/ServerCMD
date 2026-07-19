"""双端文件传输面板：选两端、cd 换目录、续传/跳过、服↔服。"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from servercmd.fs_endpoint import FsEndpoint, FsEntry
from servercmd.sound import get_sound_engine
from servercmd.theme import Theme, current_theme
from servercmd.transfer_session import TransferSession


class _SidePane(QWidget):
    def __init__(self, side_name: str, title: str, parent=None):
        super().__init__(parent)
        self.side_name = side_name
        self.endpoint: FsEndpoint | None = None
        self.entries: list[FsEntry] = []
        self._prompt_name = title

        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        head = QHBoxLayout()
        self.title = QLabel(title)
        self.title.setObjectName("PaneTitle")
        self.path_label = QLabel("-")
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        head.addWidget(self.title)
        head.addWidget(self.path_label, 1)
        root.addLayout(head)

        tools = QHBoxLayout()
        self.btn_up = QPushButton("上级")
        self.btn_refresh = QPushButton("刷新")
        self.btn_to_other = QPushButton("传到对侧 →")
        tools.addWidget(self.btn_up)
        tools.addWidget(self.btn_refresh)
        tools.addStretch(1)
        tools.addWidget(self.btn_to_other)
        root.addLayout(tools)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["名称", "大小", "类型"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self._on_double)
        root.addWidget(self.table, 1)

        # 每侧独立命令行
        cmd_row = QHBoxLayout()
        self.cmd_prompt = QLabel(f"{side_name}>")
        self.cmd_edit = QLineEdit()
        self.cmd_edit.setPlaceholderText("cd <路径> | clear | ls | pwd | up")
        self.cmd_edit.returnPressed.connect(self._run_command)
        cmd_row.addWidget(self.cmd_prompt)
        cmd_row.addWidget(self.cmd_edit, 1)
        root.addLayout(cmd_row)

        self.btn_up.clicked.connect(self._go_up)
        self.btn_refresh.clicked.connect(self._refresh)

    def attach(self, endpoint: FsEndpoint, label: str, *, start: bool = False) -> None:
        """绑定端点到 UI；绝不在此处 close 连接。"""
        self.detach_ui()
        self.endpoint = endpoint
        self.title.setText(label)
        short = label.split(" ", 1)[-1] if " " in label else label
        if len(short) > 12:
            short = short[:12] + "…"
        self.cmd_prompt.setText(f"{short}>")
        self.cmd_edit.clear()
        endpoint.listed.connect(self._on_listed)
        endpoint.error.connect(self._on_error)
        if not endpoint.is_alive():
            endpoint.connect()
            # 连上后再刷目录，避免与传输并发
            endpoint.ready.connect(self._refresh_on_ready)
        elif start or endpoint.cwd:
            endpoint.listdir(endpoint.cwd)

    def _refresh_on_ready(self) -> None:
        ep = self.endpoint
        if not ep:
            return
        try:
            ep.ready.disconnect(self._refresh_on_ready)
        except Exception:
            pass
        if ep.is_alive():
            ep.listdir(ep.cwd)

    def detach_ui(self) -> None:
        """只断开 UI 信号，不关闭底层连接。"""
        if self.endpoint:
            try:
                self.endpoint.listed.disconnect(self._on_listed)
                self.endpoint.error.disconnect(self._on_error)
            except Exception:
                pass
            try:
                self.endpoint.ready.disconnect(self._refresh_on_ready)
            except Exception:
                pass
        self.endpoint = None
        self.entries = []
        self.table.setRowCount(0)
        self.path_label.setText("-")
        self.cmd_prompt.setText(f"{self.side_name}>")
        self.cmd_edit.clear()

    def _on_listed(self, cwd: str, entries: list) -> None:
        self.entries = entries
        self.path_label.setText(cwd)
        self.table.setRowCount(len(entries))
        for i, e in enumerate(entries):
            self.table.setItem(i, 0, QTableWidgetItem(e.name))
            self.table.setItem(i, 1, QTableWidgetItem("-" if e.is_dir else _fmt_size(e.size)))
            self.table.setItem(i, 2, QTableWidgetItem("<DIR>" if e.is_dir else "文件"))
            self.table.item(i, 0).setData(Qt.ItemDataRole.UserRole, e)

    def _on_error(self, msg: str) -> None:
        self.path_label.setText(f"错误: {msg}")
        get_sound_engine().play("error")

    def _on_double(self, index) -> None:
        item = self.table.item(index.row(), 0)
        if not item or not self.endpoint:
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(entry, FsEntry) and entry.is_dir:
            self.endpoint.listdir(entry.path)
            get_sound_engine().play("cd")

    def _go_up(self) -> None:
        if not self.endpoint:
            return
        self.endpoint.listdir(self.endpoint.parent_dir())
        get_sound_engine().play("cd")

    def _refresh(self) -> None:
        if self.endpoint:
            self.endpoint.listdir(self.endpoint.cwd)

    def selected_files(self) -> list[FsEntry]:
        rows = self.table.selectionModel().selectedRows()
        out: list[FsEntry] = []
        for r in rows:
            item = self.table.item(r.row(), 0)
            if not item:
                continue
            e = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(e, FsEntry) and not e.is_dir:
                out.append(e)
        return out

    def run_cd(self, arg: str) -> None:
        if self.endpoint:
            self.endpoint.cd(arg)
            get_sound_engine().play("cd")

    def _run_command(self) -> None:
        text = self.cmd_edit.text().strip()
        self.cmd_edit.clear()
        if not text:
            return
        parts = text.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if cmd in ("cd", "chdir"):
            self.run_cd(arg or "~")
        elif cmd in ("clear", "cls"):
            self.table.setRowCount(0)
            self.path_label.setText(self.endpoint.cwd if self.endpoint else "-")
            get_sound_engine().play("clear")
        elif cmd in ("ls", "dir", "refresh"):
            if self.endpoint:
                self.endpoint.listdir(self.endpoint.cwd)
            get_sound_engine().play("ui")
        elif cmd == "pwd":
            if self.endpoint:
                self.path_label.setText(self.endpoint.cwd)
            get_sound_engine().play("ui")
        elif cmd == "up":
            self._go_up()
        else:
            QMessageBox.information(
                self,
                "未知命令",
                f"[{self.side_name}] 支持: cd <路径> | clear | ls | pwd | up",
            )
            get_sound_engine().play("error")


class SftpPanel(QWidget):
    """双端传输工作区：关闭只隐藏，删除任务才终止。"""

    close_requested = Signal()  # 仅隐藏
    delete_requested = Signal(str)  # session_id，终止并移除

    def __init__(self, parent=None):
        super().__init__(parent)
        self.session: TransferSession | None = None
        self._job_rows: dict[str, int] = {}
        self._resume = True
        self._skip = True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.title = QLabel("文件传输")
        self.title.setObjectName("PanelTitle")
        root.addWidget(self.title)

        opt = QHBoxLayout()
        opt.setContentsMargins(6, 4, 6, 4)
        self.chk_resume = QCheckBox("续传")
        self.chk_resume.setChecked(True)
        self.chk_skip = QCheckBox("跳过已存在")
        self.chk_skip.setChecked(True)
        self.chk_resume.toggled.connect(self._on_opt_resume)
        self.chk_skip.toggled.connect(self._on_opt_skip)
        self.btn_close = QPushButton("关闭")
        self.btn_close.setToolTip("隐藏面板，后台任务继续")
        self.btn_close.clicked.connect(self.hide_keep_running)
        self.btn_delete = QPushButton("删除任务")
        self.btn_delete.setToolTip("终止传输并移除任务")
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        opt.addWidget(self.chk_resume)
        opt.addWidget(self.chk_skip)
        opt.addStretch(1)
        opt.addWidget(self.btn_delete)
        opt.addWidget(self.btn_close)
        root.addLayout(opt)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.left = _SidePane("left", "左侧")
        self.right = _SidePane("right", "右侧")
        self.left.btn_to_other.setText("传到右侧 →")
        self.right.btn_to_other.setText("← 传到左侧")
        self.left.btn_to_other.clicked.connect(lambda: self._transfer("left"))
        self.right.btn_to_other.clicked.connect(lambda: self._transfer("right"))
        split.addWidget(self.left)
        split.addWidget(self.right)
        split.setSizes([500, 500])
        root.addWidget(split, 3)

        self.task_table = QTableWidget(0, 4)
        self.task_table.setHorizontalHeaderLabels(["文件", "进度", "速度", "状态"])
        self.task_table.horizontalHeader().setStretchLastSection(True)
        self.task_table.setMaximumHeight(130)
        root.addWidget(self.task_table, 1)

        self.apply_theme(current_theme())

    def apply_theme(self, theme: Theme) -> None:
        self.title.setText(theme.sftp_title)

    def set_transfer_options(self, resume: bool, skip: bool) -> None:
        self._resume = resume
        self._skip = skip
        self.chk_resume.setChecked(resume)
        self.chk_skip.setChecked(skip)
        if self.session:
            self.session.resume = resume
            self.session.skip_existing = skip

    def _on_opt_resume(self, v: bool) -> None:
        self._resume = v
        if self.session:
            self.session.resume = v

    def _on_opt_skip(self, v: bool) -> None:
        self._skip = v
        if self.session:
            self.session.skip_existing = v

    def show_session(self, session: TransferSession, *, fresh: bool = False) -> None:
        """显示/恢复某个传输会话（不销毁旧会话连接）。"""
        self._unbind_session_signals()
        self.left.detach_ui()
        self.right.detach_ui()
        self.session = session
        session.resume = self._resume
        session.skip_existing = self._skip
        session.job_progress.connect(self._on_progress)
        session.job_finished.connect(self._on_finished)

        left, right = session.left_profile, session.right_profile
        self.title.setText(f"{current_theme().sftp_title}  ·  {session.short_title}")
        # 打开/恢复都确保连接在线；关闭面板不会主动断开
        session.ensure_connected()
        self.left.attach(
            session.left_ep,
            f"{left.ensure_fruit()} {left.display_title()}",
            start=False,
        )
        self.right.attach(
            session.right_ep,
            f"{right.ensure_fruit()} {right.display_title()}",
            start=False,
        )
        self._rebuild_job_table()
        self.show()
        if fresh:
            get_sound_engine().play("open_xfer")
        else:
            get_sound_engine().play("ui")

    def hide_keep_running(self) -> None:
        """关闭面板：卸下 UI，但保留 session 与底层连接，传输继续。"""
        # 卸 UI，避免隐藏后仍触发 listdir 与传输抢 SFTP
        self._unbind_session_signals()
        self.left.detach_ui()
        self.right.detach_ui()
        # 保留 self.session，供任务栏再次打开
        self.hide()
        self.close_requested.emit()
        get_sound_engine().play("ui")

    def close_panel(self) -> None:
        """兼容旧调用：等同于隐藏。"""
        self.hide_keep_running()

    def detach(self) -> None:
        """窗口退出时：断开 UI（会话由 Manager 销毁）。"""
        self._unbind_session_signals()
        self.left.detach_ui()
        self.right.detach_ui()
        self.session = None
        self.task_table.setRowCount(0)
        self._job_rows.clear()
        self.hide()

    def _unbind_session_signals(self) -> None:
        if not self.session:
            return
        try:
            self.session.job_progress.disconnect(self._on_progress)
            self.session.job_finished.disconnect(self._on_finished)
        except Exception:
            pass

    def _on_delete_clicked(self) -> None:
        if not self.session:
            self.hide()
            return
        self.delete_requested.emit(self.session.id)

    def _side(self, name: str) -> _SidePane:
        return self.left if name == "left" else self.right

    def _transfer(self, from_side: str) -> None:
        if not self.session:
            return
        src_pane = self._side(from_side)
        dst_pane = self._side("right" if from_side == "left" else "left")
        if not src_pane.endpoint or not dst_pane.endpoint:
            return
        files = src_pane.selected_files()
        if not files:
            QMessageBox.information(self, "传输", "请先选择要传输的文件（目录请双击进入）。")
            return
        for entry in files:
            dst_path = dst_pane.endpoint.join(entry.name)
            arrow = "→" if from_side == "left" else "←"
            label = f"{arrow} {entry.name}"
            jid = self.session.add_job(label)
            self._append_job_row(jid, label)
            self.session.start_transfer(
                jid,
                from_left=(from_side == "left"),
                src_path=entry.path,
                dst_path=dst_path,
            )

    def _rebuild_job_table(self) -> None:
        self.task_table.setRowCount(0)
        self._job_rows.clear()
        if not self.session:
            return
        for job in self.session.jobs.values():
            self._append_job_row(job.id, job.label)
            row = self._job_rows[job.id]
            self.task_table.setItem(row, 1, QTableWidgetItem(f"{job.percent:.1f}%"))
            self.task_table.setItem(row, 2, QTableWidgetItem(_fmt_size(int(job.speed)) + "/s"))
            self.task_table.setItem(row, 3, QTableWidgetItem(job.status))

    def _append_job_row(self, tid: str, label: str) -> None:
        if tid in self._job_rows:
            return
        row = self.task_table.rowCount()
        self.task_table.insertRow(row)
        self.task_table.setItem(row, 0, QTableWidgetItem(label))
        self.task_table.setItem(row, 1, QTableWidgetItem("0%"))
        self.task_table.setItem(row, 2, QTableWidgetItem("-"))
        self.task_table.setItem(row, 3, QTableWidgetItem("进行中"))
        self._job_rows[tid] = row

    def _on_progress(self, tid: str, percent: float, speed: float) -> None:
        row = self._job_rows.get(tid)
        if row is None:
            return
        self.task_table.setItem(row, 1, QTableWidgetItem(f"{percent:.1f}%"))
        self.task_table.setItem(row, 2, QTableWidgetItem(_fmt_size(int(speed)) + "/s"))

    def _on_finished(self, tid: str, ok: bool, message: str) -> None:
        row = self._job_rows.get(tid)
        if row is not None:
            self.task_table.setItem(row, 3, QTableWidgetItem(message if ok else f"失败: {message}"))
        if ok:
            if "跳过" in message:
                get_sound_engine().play("transfer_skip")
            elif "续传" in message:
                get_sound_engine().play("transfer_resume")
            else:
                get_sound_engine().play("transfer_ok")
            if self.isVisible():
                if self.left.endpoint:
                    self.left.endpoint.listdir(self.left.endpoint.cwd)
                if self.right.endpoint:
                    self.right.endpoint.listdir(self.right.endpoint.cwd)
        else:
            get_sound_engine().play("error")


def _fmt_size(n: int) -> str:
    x = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if x < 1024:
            return f"{x:.0f} {unit}" if unit == "B" else f"{x:.1f} {unit}"
        x /= 1024
    return f"{x:.1f} TB"
