"""主窗口：菜单 + 左列表 + 右多会话终端 + SFTP + 状态栏。"""

from __future__ import annotations

import copy
import re
import threading
import time
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from servercmd import __app_name__, __version__
from servercmd.crypto import encrypt_text
from servercmd.models import AuthType, ConnStatus, ServerProfile
from servercmd.settings import load_settings, save_settings
from servercmd.storage import export_servers, import_servers, load_servers, save_servers
from servercmd.theme import Theme, apply_theme, current_theme, theme_list
from servercmd.window_chrome import (
    EdgeResizer,
    RoundedShell,
    TitleBar,
    apply_dwm_rounded_corners,
    install_edge_grips,
    layout_edge_grips,
    rounded_mask,
)
from servercmd.sound import get_sound_engine
from servercmd.transfer_session import TransferSessionManager
from servercmd.widgets.server_dialog import ServerDialog
from servercmd.widgets.server_list import ServerListPanel
from servercmd.widgets.session_workspace import (
    MODE_GRID4,
    MODE_H2,
    MODE_SINGLE,
    MODE_TILE,
    MODE_V2,
    SessionWorkspace,
)
from servercmd.widgets.sftp_panel import SftpPanel
from servercmd.widgets.terminal_tabs import SessionPage
from servercmd.widgets.transfer_dialog import TransferSelectDialog


class MainWindow(QMainWindow):
    _trust_signal = Signal(str, object)

    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self._servers: list[ServerProfile] = []
        self._theme_actions: dict[str, QAction] = {}
        self._layout_actions: dict[str, QAction] = {}
        self.xfer_manager = TransferSessionManager(self)
        self._trust_signal.connect(self._on_trust_request)
        self._resizer = EdgeResizer(self)
        self._edge_grips: list = []
        self._shell_radius = 16

        # 无边框 + 透明；保留系统最小化/最大化提示，避免托盘化失败
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumSize(880, 520)
        self.setMouseTracking(True)

        apply_theme(self.settings.theme, self.settings.font_size)
        self.resize(self.settings.window_width, self.settings.window_height)

        self._build_ui()
        self._build_menu()
        self._load()
        self._apply_theme_ui(current_theme())
        if self.settings.view_mode in {MODE_SINGLE, MODE_H2, MODE_V2, MODE_GRID4, MODE_TILE}:
            self.tabs.set_mode(self.settings.view_mode)
    def _build_ui(self) -> None:
        host = QWidget()
        host.setObjectName("WindowHost")
        host.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCentralWidget(host)
        host_layout = QVBoxLayout(host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        host_layout.setSpacing(0)

        self.shell = RoundedShell()
        host_layout.addWidget(self.shell)
        shell_layout = self.shell.content_layout()

        self.title_bar = TitleBar(__app_name__)
        self.title_bar.minimize_requested.connect(self._minimize_window)
        self.title_bar.maximize_requested.connect(self._toggle_max_restore)
        self.title_bar.close_requested.connect(self.close)
        shell_layout.addWidget(self.title_bar)

        # 边缘抓手叠在最上层，提供双向箭头光标与可靠拖拽缩放
        self._edge_grips = install_edge_grips(host, self._resizer)

        # 禁用 QMainWindow 自带菜单栏，避免和顶栏叠两层
        stock_mb = self.menuBar()
        stock_mb.clear()
        stock_mb.hide()
        stock_mb.setFixedHeight(0)

        body = QWidget()
        body.setObjectName("AppBody")
        body_layout = QHBoxLayout(body)
        self._body_layout = body_layout
        pad = 12
        body_layout.setContentsMargins(pad, 10, pad, 10)
        body_layout.setSpacing(12)

        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setObjectName("MainSplitter")
        self.main_splitter.setHandleWidth(8)

        self.left_card = QFrame()
        self.left_card.setObjectName("RoundedPanel")
        left_card_layout = QVBoxLayout(self.left_card)
        left_card_layout.setContentsMargins(0, 0, 0, 0)
        left_card_layout.setSpacing(0)
        self.server_list = ServerListPanel()
        self.server_list.setMinimumWidth(240)
        self.server_list.setMaximumWidth(520)
        left_card_layout.addWidget(self.server_list)

        self.right_card = QFrame()
        self.right_card.setObjectName("RoundedPanel")
        right_card_layout = QVBoxLayout(self.right_card)
        right_card_layout.setContentsMargins(0, 0, 0, 0)
        right_card_layout.setSpacing(0)

        self.tabs = SessionWorkspace(ask_trust=self._ask_trust_host)
        self.tabs.configure(
            font_size=self.settings.font_size,
            auto_reconnect=self.settings.auto_reconnect,
            reconnect_attempts=self.settings.reconnect_attempts,
            ctrl_c_copy=self.settings.ctrl_c_copy,
        )
        self.tabs.auto_split_on_multi = self.settings.auto_split_on_multi
        self.sftp_panel = SftpPanel()
        self.sftp_panel.set_transfer_options(
            self.settings.transfer_resume,
            self.settings.transfer_skip_existing,
        )
        self.sftp_panel.hide()
        get_sound_engine().set_enabled(self.settings.sound_enabled)

        self.right_splitter = QSplitter(Qt.Orientation.Vertical)
        self.right_splitter.addWidget(self.tabs)
        self.right_splitter.addWidget(self.sftp_panel)
        self.right_splitter.setStretchFactor(0, 3)
        self.right_splitter.setStretchFactor(1, 1)
        right_card_layout.addWidget(self.right_splitter)

        self.main_splitter.addWidget(self.left_card)
        self.main_splitter.addWidget(self.right_card)
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([self.settings.splitter_left, 980])
        body_layout.addWidget(self.main_splitter)
        shell_layout.addWidget(body, 1)

        # 状态栏放进壳底，而不是系统默认外框
        self._status = QStatusBar()
        self._status.setObjectName("AppStatusBar")
        self.setStatusBar(None)
        shell_layout.addWidget(self._status)

        self.status_session = QLabel("无会话")
        self.status_conn = QLabel("就绪")
        self.status_theme = QLabel("")
        self.status_encoding = QLabel("UTF-8")
        self.status_font = QLabel(f"字体 {self.settings.font_size}")
        for w in (
            self.status_session,
            self.status_conn,
            self.status_theme,
            self.status_encoding,
            self.status_font,
        ):
            self._status.addPermanentWidget(w)

        self.server_list.connect_requested.connect(self.open_session)
        self.server_list.add_requested.connect(self.add_server)
        self.server_list.edit_requested.connect(self.edit_server)
        self.server_list.delete_requested.connect(self.delete_server)
        self.server_list.duplicate_requested.connect(self.duplicate_server)
        self.server_list.transfer_open_requested.connect(self._open_transfer_session)
        self.server_list.transfer_delete_requested.connect(self._delete_transfer_session)
        self.sftp_panel.close_requested.connect(self._on_sftp_hidden)
        self.sftp_panel.delete_requested.connect(self._delete_transfer_session)
        self.xfer_manager.sessions_changed.connect(self._refresh_transfer_list)
        self.tabs.session_status.connect(self._on_session_status)
        self.tabs.active_changed.connect(self._on_active_session)
        self.tabs.mode_changed.connect(self._on_view_mode_changed)

    def _build_menu(self) -> None:
        mb = self.title_bar.menu_bar

        m_file = mb.addMenu("文件")
        act_add = QAction("新建服务器…", self)
        act_add.setShortcut(QKeySequence("Ctrl+N"))
        act_add.triggered.connect(self.add_server)
        act_import = QAction("导入列表…", self)
        act_import.triggered.connect(self.import_list)
        act_export = QAction("导出列表…", self)
        act_export.triggered.connect(self.export_list)
        act_quit = QAction("退出", self)
        act_quit.setShortcut(QKeySequence("Alt+F4"))
        act_quit.triggered.connect(self.close)
        m_file.addAction(act_add)
        m_file.addSeparator()
        m_file.addAction(act_import)
        m_file.addAction(act_export)
        m_file.addSeparator()
        m_file.addAction(act_quit)

        m_edit = mb.addMenu("编辑")
        act_font_up = QAction("增大字体", self)
        act_font_up.setShortcut(QKeySequence("Ctrl+="))
        act_font_up.triggered.connect(lambda: self._nudge_font(1))
        act_font_down = QAction("减小字体", self)
        act_font_down.setShortcut(QKeySequence("Ctrl+-"))
        act_font_down.triggered.connect(lambda: self._nudge_font(-1))
        act_clear = QAction("清屏（当前终端）", self)
        act_clear.setShortcut(QKeySequence("Ctrl+Shift+K"))
        act_clear.triggered.connect(self.clear_current)
        m_edit.addAction(act_font_up)
        m_edit.addAction(act_font_down)
        m_edit.addSeparator()
        m_edit.addAction(act_clear)

        m_view = mb.addMenu("视图")
        m_theme = m_view.addMenu("界面风格")
        group = QActionGroup(self)
        group.setExclusive(True)
        for theme in theme_list():
            act = QAction(theme.name, self)
            act.setCheckable(True)
            act.setData(theme.id)
            if theme.id == self.settings.theme:
                act.setChecked(True)
            act.triggered.connect(lambda checked=False, tid=theme.id: self.set_theme(tid))
            group.addAction(act)
            m_theme.addAction(act)
            self._theme_actions[theme.id] = act

        act_cycle = QAction("切换下一风格", self)
        act_cycle.setShortcut(QKeySequence("Ctrl+Shift+T"))
        act_cycle.triggered.connect(self.cycle_theme)
        m_view.addAction(act_cycle)
        m_view.addSeparator()

        m_layout = m_view.addMenu("多开布局")
        layout_group = QActionGroup(self)
        layout_group.setExclusive(True)
        for mode, name, shortcut in (
            (MODE_SINGLE, "单视图（标签切换）", "Ctrl+Shift+1"),
            (MODE_H2, "左右分屏", "Ctrl+Shift+2"),
            (MODE_V2, "上下分屏", "Ctrl+Shift+3"),
            (MODE_GRID4, "四分屏", "Ctrl+Shift+4"),
            (MODE_TILE, "平铺全部会话", "Ctrl+Shift+5"),
        ):
            act = QAction(name, self)
            act.setCheckable(True)
            act.setShortcut(QKeySequence(shortcut))
            act.setData(mode)
            if mode == self.settings.view_mode:
                act.setChecked(True)
            act.triggered.connect(lambda checked=False, m=mode: self.tabs.set_mode(m))
            layout_group.addAction(act)
            m_layout.addAction(act)
            self._layout_actions[mode] = act

        act_next_tab = QAction("下一个会话", self)
        act_next_tab.setShortcut(QKeySequence("Ctrl+Tab"))
        act_next_tab.triggered.connect(lambda: self.tabs.focus_next(1))
        act_prev_tab = QAction("上一个会话", self)
        act_prev_tab.setShortcut(QKeySequence("Ctrl+Shift+Tab"))
        act_prev_tab.triggered.connect(lambda: self.tabs.focus_next(-1))
        m_view.addAction(act_next_tab)
        m_view.addAction(act_prev_tab)
        m_view.addSeparator()

        self.act_auto_split = QAction("多开时自动左右分屏", self)
        self.act_auto_split.setCheckable(True)
        self.act_auto_split.setChecked(self.settings.auto_split_on_multi)
        self.act_auto_split.triggered.connect(self._toggle_auto_split)
        m_view.addAction(self.act_auto_split)

        self.act_auto_reconnect = QAction("断线自动重连", self)
        self.act_auto_reconnect.setCheckable(True)
        self.act_auto_reconnect.setChecked(self.settings.auto_reconnect)
        self.act_auto_reconnect.triggered.connect(self._toggle_auto_reconnect)
        self.act_ctrl_c_copy = QAction("Ctrl+C 作为复制（不发中断）", self)
        self.act_ctrl_c_copy.setCheckable(True)
        self.act_ctrl_c_copy.setChecked(self.settings.ctrl_c_copy)
        self.act_ctrl_c_copy.triggered.connect(self._toggle_ctrl_c_copy)
        self.act_sound = QAction("声音反馈", self)
        self.act_sound.setCheckable(True)
        self.act_sound.setChecked(self.settings.sound_enabled)
        self.act_sound.toggled.connect(self._toggle_sound)
        act_sound_test = QAction("测试声音…", self)
        act_sound_test.triggered.connect(self._test_sound)
        m_view.addAction(self.act_auto_reconnect)
        m_view.addAction(self.act_ctrl_c_copy)
        m_view.addAction(self.act_sound)
        m_view.addAction(act_sound_test)

        m_session = mb.addMenu("会话")
        act_quick = QAction("快速连接…", self)
        act_quick.setShortcut(QKeySequence("Ctrl+Shift+Q"))
        act_quick.triggered.connect(self.quick_connect)
        act_batch = QAction("连接选中服务器", self)
        act_batch.setShortcut(QKeySequence("Ctrl+Enter"))
        act_batch.triggered.connect(self.connect_selected)
        act_reconnect = QAction("重连当前会话", self)
        act_reconnect.setShortcut(QKeySequence("Ctrl+Shift+R"))
        act_reconnect.triggered.connect(self.reconnect_current)
        act_broadcast = QAction("广播命令到所有会话…", self)
        act_broadcast.triggered.connect(self.broadcast_command)
        act_disconnect = QAction("断开当前会话", self)
        act_disconnect.triggered.connect(self.disconnect_current)
        m_session.addAction(act_quick)
        m_session.addAction(act_batch)
        m_session.addAction(act_reconnect)
        m_session.addAction(act_broadcast)
        m_session.addSeparator()
        m_session.addAction(act_disconnect)

        m_xfer = mb.addMenu("传输")
        act_sftp = QAction("新建文件传输…", self)
        act_sftp.setShortcut(QKeySequence("Ctrl+Shift+S"))
        act_sftp.triggered.connect(self.toggle_sftp)
        act_xfer_close = QAction("关闭传输面板（任务继续）", self)
        act_xfer_close.triggered.connect(self._close_sftp)
        self.act_resume = QAction("传输时续传", self)
        self.act_resume.setCheckable(True)
        self.act_resume.setChecked(self.settings.transfer_resume)
        self.act_resume.triggered.connect(self._toggle_resume)
        self.act_skip = QAction("跳过已存在文件", self)
        self.act_skip.setCheckable(True)
        self.act_skip.setChecked(self.settings.transfer_skip_existing)
        self.act_skip.triggered.connect(self._toggle_skip)
        m_xfer.addAction(act_sftp)
        m_xfer.addAction(act_xfer_close)
        m_xfer.addSeparator()
        m_xfer.addAction(self.act_resume)
        m_xfer.addAction(self.act_skip)

        m_help = mb.addMenu("帮助")
        act_keys = QAction("快捷键", self)
        act_keys.triggered.connect(self.show_shortcuts)
        act_about = QAction("关于", self)
        act_about.triggered.connect(self.show_about)
        m_help.addAction(act_keys)
        m_help.addAction(act_about)

    def _load(self) -> None:
        remotes = [s for s in load_servers() if not s.is_local and s.id != "local"]
        for s in remotes:
            s.ensure_fruit()
        self._servers = [ServerProfile.local_profile(), *remotes]
        self.server_list.set_servers(self._servers)

    def _persist(self) -> None:
        # 本机不落盘
        remotes = [s for s in self._servers if not s.is_local]
        for s in remotes:
            s.ensure_fruit()
        save_servers(remotes)

    def _refresh_server_list(self) -> None:
        if not any(s.is_local for s in self._servers):
            self._servers.insert(0, ServerProfile.local_profile())
        self.server_list.set_servers(self._servers)

    def _persist_settings(self) -> None:
        self.settings.window_width = self.width()
        self.settings.window_height = self.height()
        sizes = self.main_splitter.sizes()
        if sizes:
            self.settings.splitter_left = sizes[0]
        save_settings(self.settings)

    def set_theme(self, theme_id: str) -> None:
        self.settings.theme = theme_id
        theme = apply_theme(theme_id, self.settings.font_size)
        self._apply_theme_ui(theme)
        self._persist_settings()
        act = self._theme_actions.get(theme_id)
        if act:
            act.setChecked(True)

    def cycle_theme(self) -> None:
        ids = [t.id for t in theme_list()]
        try:
            idx = ids.index(self.settings.theme)
        except ValueError:
            idx = 0
        self.set_theme(ids[(idx + 1) % len(ids)])

    def _apply_theme_ui(self, theme: Theme) -> None:
        title = f"{__app_name__}{theme.window_suffix}"
        self.setWindowTitle(title)
        self.title_bar.set_title(__app_name__)
        # 整体外壳圆角：略大于控件圆角；玻璃风更大更圆
        if self.isMaximized():
            shell_r = 0
        elif theme.glass:
            shell_r = max(18, int(theme.radius) + 8)
        else:
            shell_r = max(12, int(theme.radius) + 6)
        self._shell_radius = shell_r
        self.shell.set_shell_radius(shell_r)
        self._apply_window_mask()
        pad = 14 if theme.glass else 10
        gap = 14 if theme.glass else 10
        self._body_layout.setContentsMargins(pad, pad - 2, pad, pad - 2)
        self._body_layout.setSpacing(gap)
        self.server_list.apply_theme(theme)
        self.sftp_panel.apply_theme(theme)
        self.tabs.apply_theme(theme)
        self.status_theme.setText(theme.name)
        prefix = theme.status_prefix
        self._status.showMessage(
            f"{prefix}{__app_name__} v{__version__}  |  风格: {theme.name}  |  Tab=补全",
            4000,
        )

    def _apply_window_mask(self) -> None:
        """整窗圆角裁剪，避免四角露出白边。"""
        r = getattr(self, "_shell_radius", 16)
        if self.isMaximized() or r <= 0:
            self.clearMask()
            return
        self.setMask(rounded_mask(self.width(), self.height(), r))

    def _nudge_font(self, delta: int) -> None:
        self.settings.font_size = max(10, min(28, self.settings.font_size + delta))
        apply_theme(self.settings.theme, self.settings.font_size)
        self.tabs.set_font_size(self.settings.font_size)
        self.status_font.setText(f"字体 {self.settings.font_size}")
        self._persist_settings()

    def _toggle_auto_reconnect(self, checked: bool) -> None:
        self.settings.auto_reconnect = checked
        self.tabs.configure(auto_reconnect=checked)
        self._persist_settings()

    def _toggle_ctrl_c_copy(self, checked: bool) -> None:
        self.settings.ctrl_c_copy = checked
        self.tabs.set_ctrl_c_copy(checked)
        self._persist_settings()

    def _toggle_sound(self, checked: bool) -> None:
        self.settings.sound_enabled = bool(checked)
        get_sound_engine().set_enabled(bool(checked))
        self._persist_settings()
        if checked:
            get_sound_engine().play("test")

    def _test_sound(self) -> None:
        eng = get_sound_engine()
        if not self.act_sound.isChecked():
            self.act_sound.setChecked(True)
        eng.set_enabled(True)
        eng.play("test")
        self._status.showMessage("已播放测试音（请确认系统音量未静音）", 3000)

    def _toggle_resume(self, checked: bool) -> None:
        self.settings.transfer_resume = checked
        self.sftp_panel.set_transfer_options(checked, self.settings.transfer_skip_existing)
        self._persist_settings()

    def _toggle_skip(self, checked: bool) -> None:
        self.settings.transfer_skip_existing = checked
        self.sftp_panel.set_transfer_options(self.settings.transfer_resume, checked)
        self._persist_settings()

    def _toggle_auto_split(self, checked: bool) -> None:
        self.settings.auto_split_on_multi = checked
        self.tabs.auto_split_on_multi = checked
        self._persist_settings()

    def _on_view_mode_changed(self, mode: str) -> None:
        self.settings.view_mode = mode
        act = self._layout_actions.get(mode)
        if act:
            act.setChecked(True)
        self._persist_settings()
        labels = {
            MODE_SINGLE: "单视图",
            MODE_H2: "左右分屏",
            MODE_V2: "上下分屏",
            MODE_GRID4: "四分屏",
            MODE_TILE: "平铺全部",
        }
        self._status.showMessage(f"布局: {labels.get(mode, mode)}", 2500)

    def add_server(self) -> None:
        groups = sorted({s.group for s in self._servers if not s.is_local})
        dlg = ServerDialog(groups=groups, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        profile = dlg.result_profile()
        profile.sort_order = len(self._servers)
        profile.ensure_fruit()
        self._servers.append(profile)
        self._persist()
        self._refresh_server_list()

    def edit_server(self, profile: ServerProfile) -> None:
        if profile.is_local:
            QMessageBox.information(self, "本地", "本机条目不可编辑。")
            return
        groups = sorted({s.group for s in self._servers if not s.is_local})
        dlg = ServerDialog(profile=copy.deepcopy(profile), groups=groups, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        updated = dlg.result_profile()
        for i, s in enumerate(self._servers):
            if s.id == profile.id:
                updated.id = profile.id
                updated.created_at = profile.created_at
                updated.fruit_icon = profile.fruit_icon or updated.ensure_fruit()
                self._servers[i] = updated
                break
        self._persist()
        self._refresh_server_list()

    def delete_server(self, profile: ServerProfile) -> None:
        if profile.is_local:
            QMessageBox.information(self, "本地", "本机条目不可删除。")
            return
        ret = QMessageBox.question(
            self,
            "删除服务器",
            f"确定删除「{profile.display_title()}」？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        self._servers = [s for s in self._servers if s.id != profile.id]
        self._persist()
        self._refresh_server_list()

    def duplicate_server(self, profile: ServerProfile) -> None:
        if profile.is_local:
            return
        dup = copy.deepcopy(profile)
        dup.id = uuid4().hex
        dup.name = f"{profile.name} (副本)"
        dup.fruit_icon = ""
        dup.ensure_fruit()
        dup.created_at = time.time()
        dup.updated_at = dup.created_at
        self._servers.append(dup)
        self._persist()
        self._refresh_server_list()

    def open_session(self, profile: ServerProfile) -> None:
        if profile.is_local:
            QMessageBox.information(self, "本地", "本机请通过「传输」面板浏览文件。")
            return
        self.tabs.configure(
            font_size=self.settings.font_size,
            auto_reconnect=self.settings.auto_reconnect,
            reconnect_attempts=self.settings.reconnect_attempts,
            ctrl_c_copy=self.settings.ctrl_c_copy,
        )
        self.tabs.open_session(copy.deepcopy(profile))
        self.server_list.set_status(profile.id, ConnStatus.CONNECTING)
        get_sound_engine().play("connect")

    def connect_selected(self) -> None:
        selected = self.server_list.selected_profiles()
        if not selected:
            QMessageBox.information(self, "连接", "请先在左侧选中一台或多台服务器。")
            return
        if len(selected) == 1:
            self.open_session(selected[0])
            return
        # 批量多开：先逐个连接，最后平铺展示
        self.tabs.configure(
            font_size=self.settings.font_size,
            auto_reconnect=self.settings.auto_reconnect,
            reconnect_attempts=self.settings.reconnect_attempts,
            ctrl_c_copy=self.settings.ctrl_c_copy,
        )
        for p in selected:
            self.tabs.open_session(copy.deepcopy(p), auto_layout=False)
            self.server_list.set_status(p.id, ConnStatus.CONNECTING)
        if len(selected) <= 2:
            self.tabs.set_mode(MODE_H2)
        elif len(selected) <= 4:
            self.tabs.set_mode(MODE_GRID4)
        else:
            self.tabs.set_mode(MODE_TILE)

    def quick_connect(self) -> None:
        text, ok = QInputDialog.getText(
            self,
            "快速连接",
            "格式: user@host[:port]  或  user@host -p port",
        )
        if not ok or not text.strip():
            return
        profile = self._parse_quick(text.strip())
        if not profile:
            QMessageBox.warning(self, "快速连接", "无法解析输入，请检查格式。")
            return
        pwd, ok = QInputDialog.getText(
            self,
            "密码",
            f"输入 {profile.username}@{profile.host} 的密码：",
            QLineEdit.EchoMode.Password,
        )
        if not ok:
            return
        profile.password_encrypted = encrypt_text(pwd)
        self.open_session(profile)

    @staticmethod
    def _parse_quick(text: str) -> ServerProfile | None:
        port = 22
        m = re.search(r"-p\s*(\d+)", text)
        if m:
            port = int(m.group(1))
            text = re.sub(r"-p\s*\d+", "", text).strip()
        m = re.match(r"^([^@\s]+)@([^:\s]+)(?::(\d+))?$", text)
        if not m:
            return None
        user, host, p2 = m.group(1), m.group(2), m.group(3)
        if p2:
            port = int(p2)
        return ServerProfile(
            name=f"{user}@{host}",
            host=host,
            port=port,
            username=user,
            auth_type=AuthType.PASSWORD.value,
            group="临时",
        )

    def disconnect_current(self) -> None:
        page = self.tabs.current_page()
        if page:
            page.stop()

    def reconnect_current(self) -> None:
        page = self.tabs.current_page()
        if page is None:
            QMessageBox.information(self, "重连", "没有当前会话。")
            return
        page.reconnect()

    def clear_current(self) -> None:
        page = self.tabs.current_page()
        if page:
            page.terminal.clear_screen()
            if page.is_connected():
                page.ssh.write(b"\x0c")

    def broadcast_command(self) -> None:
        pages = [p for p in self.tabs.all_pages() if p.is_connected()]
        if not pages:
            QMessageBox.information(self, "广播", "当前没有已连接的会话。")
            return
        text, ok = QInputDialog.getMultiLineText(
            self,
            "广播命令",
            f"将发送到 {len(pages)} 个已连接会话（危险操作，请确认）：",
        )
        if not ok or not text:
            return
        ret = QMessageBox.warning(
            self,
            "确认广播",
            f"确定向 {len(pages)} 个会话发送该命令？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        payload = text.encode("utf-8")
        if not payload.endswith(b"\n"):
            payload += b"\n"
        for p in pages:
            p.ssh.write(payload)

    def toggle_sftp(self) -> None:
        """新建一个传输任务并显示面板（关闭面板不终止任务）。"""
        if len(self._servers) < 2:
            QMessageBox.information(self, "传输", "请至少再添加一台远程服务器。")
            return
        dlg = TransferSelectDialog(self._servers, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        left, right = dlg.selected_pair()
        session = self.xfer_manager.add(copy.deepcopy(left), copy.deepcopy(right))
        self.sftp_panel.set_transfer_options(
            self.settings.transfer_resume,
            self.settings.transfer_skip_existing,
        )
        self.sftp_panel.show_session(session, fresh=True)
        self._refresh_transfer_list()

    def _close_sftp(self) -> None:
        """只隐藏面板，后台传输继续；左侧保留任务入口。"""
        self.sftp_panel.close_panel()

    def _on_sftp_hidden(self) -> None:
        self._refresh_transfer_list()
        self.status_conn.setText("传输任务后台运行中" if self.xfer_manager.all() else "就绪")

    def _open_transfer_session(self, session_id: str) -> None:
        session = self.xfer_manager.get(session_id)
        if not session:
            return
        self.xfer_manager.active_id = session_id
        self.sftp_panel.set_transfer_options(
            self.settings.transfer_resume,
            self.settings.transfer_skip_existing,
        )
        self.sftp_panel.show_session(session, fresh=False)

    def _delete_transfer_session(self, session_id: str) -> None:
        session = self.xfer_manager.get(session_id)
        if not session:
            return
        ret = QMessageBox.question(
            self,
            "删除任务",
            f"确定终止并移除「{session.short_title}」？\n进行中的文件传输将被取消。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        if self.sftp_panel.session and self.sftp_panel.session.id == session_id:
            self.sftp_panel.detach()
        self.xfer_manager.remove(session_id)
        self._refresh_transfer_list()

    def _refresh_transfer_list(self) -> None:
        self.server_list.set_transfers(self.xfer_manager.all())

    def import_list(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入服务器列表", filter="JSON (*.json)")
        if not path:
            return
        try:
            imported = import_servers(Path(path))
        except Exception as exc:
            QMessageBox.warning(self, "导入失败", str(exc))
            return
        for s in imported:
            if s.is_local or s.id == "local":
                continue
            s.id = uuid4().hex
            s.fruit_icon = ""
            s.ensure_fruit()
            self._servers.append(s)
        self._persist()
        self._refresh_server_list()
        QMessageBox.information(self, "导入", f"已导入服务器（密码需重新填写）。")

    def export_list(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出服务器列表", "servers.json", "JSON (*.json)")
        if not path:
            return
        export_servers([s for s in self._servers if not s.is_local], Path(path), include_secrets=False)
        QMessageBox.information(self, "导出", "已导出（不含密码密文）。")

    def _on_session_status(self, server_id: str, status: str) -> None:
        try:
            st = ConnStatus(status)
        except ValueError:
            st = ConnStatus.IDLE
        if server_id:
            self.server_list.set_status(server_id, st)
        page = self.tabs.current_page()
        if page and page.profile.id == server_id:
            self.status_conn.setText(st.badge + " " + status)

    def _on_active_session(self, page: SessionPage | None) -> None:
        if page is None:
            self.status_session.setText("无会话")
            self.status_conn.setText("就绪")
            return
        self.status_session.setText(page.title())
        self.status_conn.setText(page.ssh.status.badge + " " + page.ssh.status.value)

    def _ask_trust_host(self, message: str, _fingerprint: str) -> bool:
        box: dict = {"ok": False, "event": threading.Event()}
        self._trust_signal.emit(message, box)
        box["event"].wait(180)
        return bool(box["ok"])

    def _on_trust_request(self, message: str, box: dict) -> None:
        ret = QMessageBox.question(
            self,
            "信任主机密钥？",
            "首次连接未知主机，是否信任并保存？\n\n" + message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        box["ok"] = ret == QMessageBox.StandardButton.Yes
        box["event"].set()

    def show_shortcuts(self) -> None:
        QMessageBox.information(
            self,
            "快捷键",
            "Ctrl+N          新建服务器\n"
            "Ctrl+Enter      连接选中\n"
            "Ctrl+Shift+Q    快速连接\n"
            "Ctrl+Shift+R    重连当前\n"
            "Ctrl+Shift+S    SFTP 面板\n"
            "Ctrl+Shift+T    切换界面风格\n"
            "Ctrl+Shift+1~5  单视/左右/上下/四分/平铺\n"
            "Ctrl+Tab        下一个会话\n"
            "Ctrl+Shift+Tab  上一个会话\n"
            "Ctrl+Shift+K    清屏\n"
            "Ctrl+/Ctrl-     字体大小\n"
            "Tab             远程命令补全\n"
            "Shift+Tab       反向补全\n"
            "Ctrl+V          粘贴\n"
            "Ctrl+C          中断（可在视图中改为复制）\n\n"
            "多开：顶部标签切换焦点；右侧 □▥▤▦田 切换布局。\n"
            "传输：Ctrl+Shift+S 选择两端，支持 cd / 续传 / 跳过。\n"
            "声音：视图菜单可开关；cd/clear 等有反馈音。",
        )

    def show_about(self) -> None:
        names = " / ".join(t.name for t in theme_list())
        QMessageBox.about(
            self,
            f"关于 {__app_name__}",
            f"{__app_name__} v{__version__}\n\n"
            "多服务器 SSH / SFTP 终端。\n"
            f"可选风格: {names}\n"
            "支持标签切换 / 分屏平铺多开、Tab 补全、文件传输。",
        )

    def _minimize_window(self) -> None:
        # 无边框窗口在部分 Windows 主题下 showMinimized 会失效，改用状态位
        self.setWindowState(self.windowState() | Qt.WindowState.WindowMinimized)

    def _toggle_max_restore(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._apply_window_mask()
        self._sync_edge_grips()
        try:
            # 由我们自己 mask 圆角，关闭 DWM 额外圆角以免叠出白角
            hwnd = int(self.winId())
            apply_dwm_rounded_corners(hwnd, enable=False)
        except Exception:
            pass

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_window_mask()
        self._sync_edge_grips()

    def changeEvent(self, event) -> None:
        from PySide6.QtCore import QEvent

        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.title_bar.btn_max.setText("❐" if self.isMaximized() else "□")
            self._apply_theme_ui(current_theme())
            self._sync_edge_grips()

    def _sync_edge_grips(self) -> None:
        host = self.centralWidget()
        if host is None:
            return
        layout_edge_grips(host, self._edge_grips, enabled=not self.isMaximized())

    def closeEvent(self, event) -> None:
        self._persist_settings()
        self.tabs.close_all()
        self.sftp_panel.detach()
        self.xfer_manager.clear()
        super().closeEvent(event)
