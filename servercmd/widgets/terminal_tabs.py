"""多会话标签页容器。"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QMessageBox, QTabWidget, QVBoxLayout, QWidget

from servercmd.models import ConnStatus, ServerProfile
from servercmd.ssh.session import SshSession
from servercmd.theme import Theme, current_theme
from servercmd.widgets.terminal_widget import TerminalWidget


class SessionPage(QWidget):
    status_changed = Signal(str, str)  # server_id or "", status
    title_changed = Signal(object)  # self

    def __init__(
        self,
        profile: ServerProfile,
        ask_trust,
        font_size: int = 12,
        auto_reconnect: bool = True,
        reconnect_attempts: int = 3,
        ctrl_c_copy: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.profile = profile
        self.session_id = profile.id + "-" + str(id(self))
        self._ask_trust = ask_trust
        self._font_size = font_size
        self._auto_reconnect = auto_reconnect
        self._reconnect_attempts = reconnect_attempts
        self._ctrl_c_copy = ctrl_c_copy

        self.terminal = TerminalWidget()
        self.terminal.set_font_size(font_size)
        self.terminal.set_ctrl_c_copy(ctrl_c_copy)
        self.terminal.apply_theme(current_theme())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.terminal)

        self.ssh = self._make_session()
        self._wire_session()

        cols, rows = self.terminal.cols_rows()
        self.ssh.resize(cols, rows)

    def _make_session(self) -> SshSession:
        ssh = SshSession(self.profile)
        ssh.set_ask_trust(self._ask_trust)
        if self._auto_reconnect:
            ssh.set_auto_reconnect(True, self._reconnect_attempts)
        return ssh

    def _unwire_session(self) -> None:
        for signal, slot in (
            (self.ssh.data_received, self.terminal.feed),
            (self.ssh.status_changed, self._on_status),
            (self.ssh.error_occurred, self._on_error),
            (self.ssh.connected, self._on_connected),
            (self.ssh.disconnected, self._on_disconnected),
            (self.terminal.input_ready, self.ssh.write),
            (self.terminal.size_changed, self.ssh.resize),
        ):
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass

    def _wire_session(self) -> None:
        self.ssh.data_received.connect(self.terminal.feed)
        self.ssh.status_changed.connect(self._on_status)
        self.ssh.error_occurred.connect(self._on_error)
        self.ssh.connected.connect(self._on_connected)
        self.ssh.disconnected.connect(self._on_disconnected)
        self.terminal.input_ready.connect(self.ssh.write)
        self.terminal.size_changed.connect(self.ssh.resize)

    def title(self) -> str:
        return self.profile.display_title()

    def start(self) -> None:
        self.ssh.start()

    def stop(self) -> None:
        self.ssh.stop()

    def reconnect(self) -> None:
        self._unwire_session()
        self.ssh.stop()
        self.terminal.clear_screen()
        self.terminal.set_connected(False)
        self.terminal.feed("\r\n\x1b[33m[重连中...]\x1b[0m\r\n".encode("utf-8"))

        def _restart():
            self.ssh = self._make_session()
            self._wire_session()
            cols, rows = self.terminal.cols_rows()
            self.ssh.resize(cols, rows)
            self.ssh.start()

        QTimer.singleShot(300, _restart)

    def is_connected(self) -> bool:
        return self.ssh.status == ConnStatus.CONNECTED

    def apply_theme(self, theme: Theme) -> None:
        self.terminal.apply_theme(theme)

    def set_font_size(self, size: int) -> None:
        self._font_size = size
        self.terminal.set_font_size(size)

    def set_ctrl_c_copy(self, enabled: bool) -> None:
        self._ctrl_c_copy = enabled
        self.terminal.set_ctrl_c_copy(enabled)

    def _on_status(self, status: str) -> None:
        self.status_changed.emit(self.profile.id, status)
        self.title_changed.emit(self)

    def _on_connected(self) -> None:
        self.terminal.set_connected(True)
        self.terminal.flush_pty_size()
        self.terminal.setFocus()

    def _on_disconnected(self) -> None:
        self.terminal.set_connected(False)

    def _on_error(self, msg: str) -> None:
        self.terminal.feed(f"\r\n\x1b[31m[错误] {msg}\x1b[0m\r\n".encode("utf-8"))


class TerminalTabs(QTabWidget):
    session_status = Signal(str, str)
    active_changed = Signal(object)  # SessionPage | None

    def __init__(self, ask_trust, parent=None):
        super().__init__(parent)
        self._ask_trust = ask_trust
        self._font_size = 12
        self._auto_reconnect = True
        self._reconnect_attempts = 3
        self._ctrl_c_copy = False
        self.setTabsClosable(True)
        self.setMovable(True)
        self.setDocumentMode(True)
        self.tabCloseRequested.connect(self._close_tab)
        self.currentChanged.connect(self._on_current)

    def configure(
        self,
        font_size: int | None = None,
        auto_reconnect: bool | None = None,
        reconnect_attempts: int | None = None,
        ctrl_c_copy: bool | None = None,
    ) -> None:
        if font_size is not None:
            self._font_size = font_size
        if auto_reconnect is not None:
            self._auto_reconnect = auto_reconnect
        if reconnect_attempts is not None:
            self._reconnect_attempts = reconnect_attempts
        if ctrl_c_copy is not None:
            self._ctrl_c_copy = ctrl_c_copy

    def open_session(self, profile: ServerProfile) -> SessionPage:
        page = SessionPage(
            profile,
            self._ask_trust,
            font_size=self._font_size,
            auto_reconnect=self._auto_reconnect,
            reconnect_attempts=self._reconnect_attempts,
            ctrl_c_copy=self._ctrl_c_copy,
        )
        page.status_changed.connect(self.session_status.emit)
        page.title_changed.connect(self._refresh_title)
        idx = self.addTab(page, page.title())
        self.setCurrentIndex(idx)
        page.start()
        return page

    def current_page(self) -> SessionPage | None:
        w = self.currentWidget()
        return w if isinstance(w, SessionPage) else None

    def all_pages(self) -> list[SessionPage]:
        pages = []
        for i in range(self.count()):
            w = self.widget(i)
            if isinstance(w, SessionPage):
                pages.append(w)
        return pages

    def apply_theme(self, theme: Theme) -> None:
        for page in self.all_pages():
            page.apply_theme(theme)

    def set_font_size(self, size: int) -> None:
        self._font_size = size
        for page in self.all_pages():
            page.set_font_size(size)

    def set_ctrl_c_copy(self, enabled: bool) -> None:
        self._ctrl_c_copy = enabled
        for page in self.all_pages():
            page.set_ctrl_c_copy(enabled)

    def close_all(self) -> None:
        for page in list(self.all_pages()):
            page.stop()
        self.clear()

    def _refresh_title(self, page: SessionPage) -> None:
        idx = self.indexOf(page)
        if idx < 0:
            return
        badge = {
            ConnStatus.CONNECTED.value: "*",
            ConnStatus.CONNECTING.value: "~",
            ConnStatus.ERROR.value: "!",
            ConnStatus.DISCONNECTED.value: "-",
        }.get(page.ssh.status.value, "")
        title = page.title()
        if badge:
            title = f"{title} [{badge}]"
        self.setTabText(idx, title)

    def _close_tab(self, index: int) -> None:
        page = self.widget(index)
        if isinstance(page, SessionPage) and page.is_connected():
            ret = QMessageBox.question(
                self,
                "关闭会话",
                f"会话「{page.title()}」仍在连接中，确定关闭？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return
            page.stop()
        elif isinstance(page, SessionPage):
            page.stop()
        self.removeTab(index)
        page.deleteLater()

    def _on_current(self, _index: int) -> None:
        page = self.current_page()
        if page:
            page.terminal.setFocus()
        self.active_changed.emit(page)
