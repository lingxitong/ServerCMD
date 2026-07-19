"""左侧：服务器列表 + 底部固定任务栏。"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from servercmd.models import ConnStatus, ServerProfile
from servercmd.theme import Theme, current_theme
from servercmd.transfer_session import TransferSession


class ServerListPanel(QWidget):
    connect_requested = Signal(object)  # ServerProfile
    edit_requested = Signal(object)
    delete_requested = Signal(object)
    add_requested = Signal()
    duplicate_requested = Signal(object)
    selection_changed = Signal(list)  # list[ServerProfile]
    transfer_open_requested = Signal(str)  # session_id
    transfer_delete_requested = Signal(str)  # session_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._servers: list[ServerProfile] = []
        self._status_map: dict[str, ConnStatus] = {}
        self._transfers: list[TransferSession] = []
        self._pixel_groups = True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.title = QLabel("服务器列表")
        self.title.setObjectName("PanelTitle")
        root.addWidget(self.title)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(6, 6, 6, 6)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索名称 / IP...")
        self.search.textChanged.connect(self.refresh)
        self.btn_add = QPushButton("+ 新建")
        self.btn_add.clicked.connect(self.add_requested.emit)
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.btn_add)
        root.addLayout(toolbar)

        self.v_split = QSplitter(Qt.Orientation.Vertical)
        self.v_split.setObjectName("SideTaskSplitter")
        self.v_split.setChildrenCollapsible(False)
        self.v_split.setHandleWidth(6)

        # —— 上：服务器 ——
        server_wrap = QWidget()
        server_lay = QVBoxLayout(server_wrap)
        server_lay.setContentsMargins(0, 0, 0, 0)
        server_lay.setSpacing(0)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._context_menu)
        self.tree.itemDoubleClicked.connect(self._on_double_click)
        self.tree.itemSelectionChanged.connect(self._on_selection)
        server_lay.addWidget(self.tree, 1)
        self.v_split.addWidget(server_wrap)

        # —— 下：任务栏（独立卡片区） ——
        task_wrap = QWidget()
        task_wrap.setObjectName("TaskBarPanel")
        task_lay = QVBoxLayout(task_wrap)
        task_lay.setContentsMargins(0, 0, 0, 0)
        task_lay.setSpacing(0)

        task_head = QHBoxLayout()
        task_head.setContentsMargins(12, 10, 12, 6)
        self.task_title = QLabel("任务栏")
        self.task_title.setObjectName("TaskBarTitle")
        self.task_count = QLabel("0")
        self.task_count.setObjectName("TaskBarCount")
        self.task_count.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        task_head.addWidget(self.task_title, 1)
        task_head.addWidget(self.task_count)
        task_lay.addLayout(task_head)

        self.task_list = QListWidget()
        self.task_list.setObjectName("TaskBarList")
        self.task_list.setUniformItemSizes(False)
        self.task_list.setSpacing(2)
        self.task_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.task_list.customContextMenuRequested.connect(self._task_context_menu)
        self.task_list.itemDoubleClicked.connect(self._on_task_double_click)
        self.task_list.itemClicked.connect(self._on_task_clicked)
        task_lay.addWidget(self.task_list, 1)

        self.task_empty = QLabel("暂无后台任务\n关闭传输面板后会出现在这里")
        self.task_empty.setObjectName("TaskEmptyHint")
        self.task_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.task_empty.setWordWrap(True)
        task_lay.addWidget(self.task_empty)

        self.v_split.addWidget(task_wrap)
        self.v_split.setStretchFactor(0, 3)
        self.v_split.setStretchFactor(1, 1)
        self.v_split.setSizes([340, 180])
        root.addWidget(self.v_split, 1)

        self.tip = QLabel("")
        self.tip.setObjectName("PixelTip")
        root.addWidget(self.tip)
        self.apply_theme(current_theme())
        self._refresh_task_bar()

    def apply_theme(self, theme: Theme) -> None:
        self.title.setText(theme.panel_title)
        self.tip.setText(theme.tip_text)
        self._pixel_groups = theme.pixel_font
        self.btn_add.setText("+ NEW" if theme.pixel_font else "+ 新建")
        self.task_title.setText("TASKS" if theme.pixel_font else ("后台任务" if theme.glass else "任务栏"))
        self.refresh()

    def set_servers(self, servers: list[ServerProfile]) -> None:
        self._servers = list(servers)
        for s in self._servers:
            s.ensure_fruit()
        self.refresh()

    def set_transfers(self, sessions: list[TransferSession]) -> None:
        self._transfers = list(sessions)
        self._refresh_task_bar()

    def set_status(self, server_id: str, status: ConnStatus) -> None:
        self._status_map[server_id] = status
        self.refresh()

    def selected_profiles(self) -> list[ServerProfile]:
        result = []
        for item in self.tree.selectedItems():
            prof = item.data(0, Qt.ItemDataRole.UserRole)
            if isinstance(prof, ServerProfile):
                result.append(prof)
        return result

    def refresh(self) -> None:
        keyword = self.search.text().strip().lower()
        self.tree.clear()

        locals_ = [s for s in self._servers if s.is_local]
        remotes = [s for s in self._servers if not s.is_local]

        def match(s: ServerProfile) -> bool:
            if not keyword:
                return True
            blob = f"{s.name} {s.host} {s.username} {s.remark} {s.fruit_icon}".lower()
            return keyword in blob

        if any(match(s) for s in locals_):
            g_local = QTreeWidgetItem(["▼ 本机" if not self._pixel_groups else "▼ LOCAL"])
            g_local.setFlags(g_local.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.tree.addTopLevelItem(g_local)
            for s in locals_:
                if match(s):
                    g_local.addChild(self._make_item(s))
            g_local.setExpanded(True)

        groups: dict[str, list[ServerProfile]] = {}
        for s in remotes:
            if not match(s):
                continue
            groups.setdefault(s.group or "默认", []).append(s)

        for group_name in sorted(groups.keys()):
            label = group_name.upper() if self._pixel_groups else group_name
            g_item = QTreeWidgetItem([f"▼ {label}"])
            g_item.setFlags(g_item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.tree.addTopLevelItem(g_item)
            for s in groups[group_name]:
                g_item.addChild(self._make_item(s))
            g_item.setExpanded(True)

        self._refresh_task_bar()

    def _refresh_task_bar(self) -> None:
        self.task_list.clear()
        n = len(self._transfers)
        self.task_count.setText(str(n))
        if not self._transfers:
            self.task_list.hide()
            self.task_empty.show()
            return
        self.task_empty.hide()
        self.task_list.show()
        for t in self._transfers:
            text = f"{t.short_title}\n{t.status_text()}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, t.id)
            item.setToolTip(f"{t.title}\n{t.status_text()}\n单击打开 · 右键删除")
            self.task_list.addItem(item)

    def _make_item(self, s: ServerProfile) -> QTreeWidgetItem:
        st = self._status_map.get(s.id, ConnStatus.IDLE)
        fruit = s.ensure_fruit()
        label = f"{fruit} {st.badge} {s.display_title()}"
        child = QTreeWidgetItem([label])
        child.setData(0, Qt.ItemDataRole.UserRole, s)
        tip = "本机文件系统" if s.is_local else f"{s.username}@{s.host}:{s.port}\n{s.remark}"
        child.setToolTip(0, tip.strip())
        return child

    def _on_double_click(self, item: QTreeWidgetItem, _col: int) -> None:
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(data, ServerProfile) and not data.is_local:
            self.connect_requested.emit(data)

    def _on_selection(self) -> None:
        self.selection_changed.emit(self.selected_profiles())

    def _on_task_clicked(self, item: QListWidgetItem) -> None:
        sid = item.data(Qt.ItemDataRole.UserRole)
        if sid:
            self.transfer_open_requested.emit(sid)

    def _on_task_double_click(self, item: QListWidgetItem) -> None:
        sid = item.data(Qt.ItemDataRole.UserRole)
        if sid:
            self.transfer_open_requested.emit(sid)

    def _task_context_menu(self, pos) -> None:
        item = self.task_list.itemAt(pos)
        if not item:
            return
        sid = item.data(Qt.ItemDataRole.UserRole)
        if not sid:
            return
        menu = QMenu(self)
        act_open = QAction("打开任务", self)
        act_open.triggered.connect(lambda: self.transfer_open_requested.emit(sid))
        act_del = QAction("删除任务（终止）", self)
        act_del.triggered.connect(lambda: self.transfer_delete_requested.emit(sid))
        menu.addAction(act_open)
        menu.addAction(act_del)
        menu.exec(self.task_list.viewport().mapToGlobal(pos))

    def _context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        menu = QMenu(self)
        act_add = QAction("新建服务器", self)
        act_add.triggered.connect(self.add_requested.emit)
        menu.addAction(act_add)

        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if isinstance(data, ServerProfile):
            if not data.is_local:
                act_conn = QAction("连接", self)
                act_conn.triggered.connect(lambda: self.connect_requested.emit(data))
                act_edit = QAction("编辑", self)
                act_edit.triggered.connect(lambda: self.edit_requested.emit(data))
                act_dup = QAction("复制", self)
                act_dup.triggered.connect(lambda: self.duplicate_requested.emit(data))
                act_del = QAction("删除", self)
                act_del.triggered.connect(lambda: self.delete_requested.emit(data))
                menu.addSeparator()
                menu.addAction(act_conn)
                menu.addAction(act_edit)
                menu.addAction(act_dup)
                menu.addAction(act_del)
            else:
                menu.addSeparator()
                menu.addAction(QAction("本地（不可删除）", self))

        menu.exec(self.tree.viewport().mapToGlobal(pos))
