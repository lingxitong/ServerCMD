"""多会话工作区：顶部标签切换 + 分屏/平铺多视图。"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTabBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from servercmd.models import ConnStatus, ServerProfile
from servercmd.theme import Theme, current_theme
from servercmd.widgets.terminal_tabs import SessionPage

# 布局模式
MODE_SINGLE = "single"      # 标签单视
MODE_H2 = "h2"              # 左右
MODE_V2 = "v2"              # 上下
MODE_GRID4 = "grid4"        # 2x2
MODE_TILE = "tile"          # 平铺全部

_LAYOUT_TIPS = {
    MODE_SINGLE: "单视图（标签切换）",
    MODE_H2: "左右分屏",
    MODE_V2: "上下分屏",
    MODE_GRID4: "四分屏",
    MODE_TILE: "平铺全部会话",
}


class LayoutModeButton(QToolButton):
    """带分屏示意图的布局切换按钮。"""

    def __init__(self, mode: str, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.setObjectName("LayoutModeBtn")
        self.setCheckable(True)
        self.setAutoRaise(False)
        self.setFixedSize(34, 28)
        self.setToolTip(_LAYOUT_TIPS.get(mode, mode))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme = current_theme()

    def apply_theme(self, theme: Theme) -> None:
        self._theme = theme
        r = max(4, int(theme.radius) // 2)
        c = theme.colors
        self.setStyleSheet(
            f"QToolButton#LayoutModeBtn {{"
            f"  background-color: {c['btn_face']};"
            f"  border: 1px solid {c['border']};"
            f"  border-radius: {r}px;"
            f"  padding: 2px;"
            f"}}"
            f"QToolButton#LayoutModeBtn:hover {{"
            f"  border-color: {c['accent']};"
            f"  background-color: {c['bg_alt']};"
            f"}}"
            f"QToolButton#LayoutModeBtn:checked {{"
            f"  border: 2px solid {c['accent']};"
            f"  background-color: {c['select']};"
            f"}}"
        )
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        c = self._theme.colors
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self.isChecked():
            stroke = QColor(c["accent"])
            fill = QColor(c.get("accent_hot", c["accent"]))
            fill.setAlpha(55)
            pen_w = 1.8
        else:
            stroke = QColor(c["fg_dim"])
            fill = QColor(c["bg_deep"])
            pen_w = 1.3

        # 绘图区（按钮内边距）
        margin = 6
        area = QRectF(margin, margin, self.width() - margin * 2, self.height() - margin * 2)
        painter.setPen(QPen(stroke, pen_w))
        painter.setBrush(fill)
        self._draw_layout(painter, area, self.mode, stroke, fill, pen_w)

    def _draw_layout(
        self,
        painter: QPainter,
        area: QRectF,
        mode: str,
        stroke: QColor,
        fill: QColor,
        pen_w: float,
    ) -> None:
        gap = 2.2
        r = 2.0
        painter.setPen(QPen(stroke, pen_w))
        painter.setBrush(fill)

        if mode == MODE_SINGLE:
            painter.drawRoundedRect(area, r, r)
            return

        if mode == MODE_H2:
            w = (area.width() - gap) / 2
            left = QRectF(area.left(), area.top(), w, area.height())
            right = QRectF(area.left() + w + gap, area.top(), w, area.height())
            painter.drawRoundedRect(left, r, r)
            painter.drawRoundedRect(right, r, r)
            return

        if mode == MODE_V2:
            h = (area.height() - gap) / 2
            top = QRectF(area.left(), area.top(), area.width(), h)
            bot = QRectF(area.left(), area.top() + h + gap, area.width(), h)
            painter.drawRoundedRect(top, r, r)
            painter.drawRoundedRect(bot, r, r)
            return

        if mode == MODE_GRID4:
            w = (area.width() - gap) / 2
            h = (area.height() - gap) / 2
            cells = [
                QRectF(area.left(), area.top(), w, h),
                QRectF(area.left() + w + gap, area.top(), w, h),
                QRectF(area.left(), area.top() + h + gap, w, h),
                QRectF(area.left() + w + gap, area.top() + h + gap, w, h),
            ]
            for cell in cells:
                painter.drawRoundedRect(cell, r, r)
            return

        # MODE_TILE：3 列示意平铺
        cols, rows = 3, 2
        w = (area.width() - gap * (cols - 1)) / cols
        h = (area.height() - gap * (rows - 1)) / rows
        for ry in range(rows):
            for cx in range(cols):
                cell = QRectF(
                    area.left() + cx * (w + gap),
                    area.top() + ry * (h + gap),
                    w,
                    h,
                )
                painter.drawRoundedRect(cell, 1.5, 1.5)


class SessionPane(QFrame):
    """单个可视窗格：标题栏 + 会话内容。"""

    clicked = Signal(object)  # SessionPane
    close_requested = Signal(object)  # SessionPage | None
    maximize_requested = Signal(object)  # SessionPane

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SessionPane")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.page: SessionPage | None = None
        self._active = False
        self._maximized = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(6, 3, 4, 3)
        self.title = QLabel("空窗格")
        self.title.setObjectName("PaneTitle")
        self.btn_max = QPushButton("□")
        self.btn_max.setFixedSize(22, 22)
        self.btn_max.setToolTip("最大化此窗格")
        self.btn_max.clicked.connect(self._on_maximize)
        self.btn_close = QPushButton("×")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setToolTip("关闭此会话")
        self.btn_close.clicked.connect(self._on_close)
        header.addWidget(self.title, 1)
        header.addWidget(self.btn_max)
        header.addWidget(self.btn_close)
        root.addLayout(header)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.placeholder = QLabel("点击上方标签，或连接服务器")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setObjectName("PanePlaceholder")
        self.body.addWidget(self.placeholder)
        root.addLayout(self.body, 1)
        self._update_chrome()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.clicked.emit(self)
        super().mousePressEvent(event)

    def set_active(self, active: bool) -> None:
        self._active = active
        self._update_chrome()

    def _update_chrome(self) -> None:
        theme = current_theme()
        c = theme.colors
        r = max(0, int(theme.radius) + 2)
        if self._active:
            border = c.get("accent", "#A8E72E")
            title_color = c.get("accent", "#A8E72E")
            bw = 2
        else:
            border = c.get("border", "#555555")
            title_color = c.get("fg_dim", "#AAAAAA")
            bw = 1
        self.setStyleSheet(
            f"QFrame#SessionPane {{"
            f"  background-color: {c.get('bg_deep', c['bg'])};"
            f"  border: {bw}px solid {border};"
            f"  border-radius: {r}px;"
            f"}}"
            f"QLabel#PaneTitle {{ padding: 2px 6px; color: {title_color}; }}"
            f"QLabel#PanePlaceholder {{ color: {c.get('fg_dim', '#888')}; }}"
            f"QPushButton {{ border-radius: {max(0, r // 2)}px; }}"
        )

    def attach(self, page: SessionPage | None) -> None:
        # 卸下旧内容（不销毁）
        while self.body.count():
            item = self.body.takeAt(0)
            w = item.widget()
            if w is not None and w is not self.placeholder:
                w.setParent(None)
            elif w is self.placeholder:
                w.setParent(None)

        self.page = page
        if page is None:
            self.title.setText("空窗格")
            self.placeholder.setParent(self)
            self.body.addWidget(self.placeholder)
            return

        self.title.setText(self._title_for(page))
        page.setParent(self)
        self.body.addWidget(page)
        page.show()

    def refresh_title(self) -> None:
        if self.page:
            self.title.setText(self._title_for(self.page))

    @staticmethod
    def _title_for(page: SessionPage) -> str:
        badge = {
            ConnStatus.CONNECTED.value: "*",
            ConnStatus.CONNECTING.value: "~",
            ConnStatus.ERROR.value: "!",
            ConnStatus.DISCONNECTED.value: "-",
        }.get(page.ssh.status.value, "")
        return f"{page.title()} [{badge}]" if badge else page.title()

    def set_maximized_look(self, maximized: bool) -> None:
        self._maximized = maximized
        self.btn_max.setText("❐" if maximized else "□")
        self.btn_max.setToolTip("还原窗格" if maximized else "最大化此窗格")

    def _on_close(self) -> None:
        self.close_requested.emit(self.page)

    def _on_maximize(self) -> None:
        self.maximize_requested.emit(self)


class SessionWorkspace(QWidget):
    """顶部标签 + 单视/分屏/平铺。"""

    session_status = Signal(str, str)
    active_changed = Signal(object)  # SessionPage | None
    mode_changed = Signal(str)

    def __init__(self, ask_trust, parent=None):
        super().__init__(parent)
        self._ask_trust = ask_trust
        self._font_size = 12
        self._auto_reconnect = True
        self._reconnect_attempts = 3
        self._ctrl_c_copy = False
        self._pages: list[SessionPage] = []
        self._mode = MODE_SINGLE
        self._panes: list[SessionPane] = []
        self._active_pane: SessionPane | None = None
        self._pane_focus: SessionPane | None = None
        self._building = False
        self.auto_split_on_multi = True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 顶栏：标签 + 布局按钮
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(0)

        self.tab_bar = QTabBar()
        self.tab_bar.setDrawBase(False)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setMovable(True)
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setDocumentMode(True)
        self.tab_bar.setUsesScrollButtons(True)
        self.tab_bar.currentChanged.connect(self._on_tab_changed)
        self.tab_bar.tabCloseRequested.connect(self._close_tab)
        self.tab_bar.tabBarClicked.connect(self._on_tab_clicked)
        top.addWidget(self.tab_bar, 1)

        self.btn_bar = QHBoxLayout()
        self.btn_bar.setContentsMargins(6, 4, 6, 4)
        self.btn_bar.setSpacing(4)
        self._mode_buttons: dict[str, LayoutModeButton] = {}
        for mode in (MODE_SINGLE, MODE_H2, MODE_V2, MODE_GRID4, MODE_TILE):
            btn = LayoutModeButton(mode)
            btn.clicked.connect(lambda checked=False, m=mode: self.set_mode(m))
            btn.apply_theme(current_theme())
            self._mode_buttons[mode] = btn
            self.btn_bar.addWidget(btn)
        top.addLayout(self.btn_bar)
        root.addLayout(top)

        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)
        root.addWidget(self.content, 1)

        self._mode_buttons[MODE_SINGLE].setChecked(True)
        self._rebuild_layout()

    # ----- 配置 -----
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

    def mode(self) -> str:
        return self._mode

    def set_mode(self, mode: str) -> None:
        if mode not in self._mode_buttons:
            mode = MODE_SINGLE
        self._mode = mode
        for mid, btn in self._mode_buttons.items():
            btn.setChecked(mid == mode)
        self._rebuild_layout()
        self.mode_changed.emit(mode)
        page = self.current_page()
        if page:
            page.terminal.setFocus()

    # ----- 会话管理 -----
    def open_session(self, profile: ServerProfile, *, auto_layout: bool = True) -> SessionPage:
        page = SessionPage(
            profile,
            self._ask_trust,
            font_size=self._font_size,
            auto_reconnect=self._auto_reconnect,
            reconnect_attempts=self._reconnect_attempts,
            ctrl_c_copy=self._ctrl_c_copy,
        )
        page.status_changed.connect(self.session_status.emit)
        page.title_changed.connect(self._on_page_title)
        self._pages.append(page)
        idx = self.tab_bar.addTab(page.title())
        self.tab_bar.setCurrentIndex(idx)
        page.start()

        # 多开时若仍是单视，可自动切到左右分屏
        if (
            auto_layout
            and self.auto_split_on_multi
            and self._mode == MODE_SINGLE
            and len(self._pages) == 2
        ):
            self.set_mode(MODE_H2)
        else:
            self._rebuild_layout()
            self._place_page_in_focus(page)

        self.active_changed.emit(page)
        return page

    def current_page(self) -> SessionPage | None:
        if self._active_pane and self._active_pane.page:
            return self._active_pane.page
        idx = self.tab_bar.currentIndex()
        if 0 <= idx < len(self._pages):
            return self._pages[idx]
        return self._pages[-1] if self._pages else None

    def all_pages(self) -> list[SessionPage]:
        return list(self._pages)

    def apply_theme(self, theme: Theme) -> None:
        for page in self._pages:
            page.apply_theme(theme)
        for pane in self._panes:
            pane._update_chrome()
        for btn in self._mode_buttons.values():
            btn.apply_theme(theme)

    def set_font_size(self, size: int) -> None:
        self._font_size = size
        for page in self._pages:
            page.set_font_size(size)

    def set_ctrl_c_copy(self, enabled: bool) -> None:
        self._ctrl_c_copy = enabled
        for page in self._pages:
            page.set_ctrl_c_copy(enabled)

    def close_all(self) -> None:
        for page in list(self._pages):
            page.stop()
            page.deleteLater()
        self._pages.clear()
        self.tab_bar.blockSignals(True)
        while self.tab_bar.count():
            self.tab_bar.removeTab(0)
        self.tab_bar.blockSignals(False)
        self._rebuild_layout()
        self.active_changed.emit(None)

    def focus_next(self, delta: int = 1) -> None:
        if not self._pages:
            return
        idx = self.tab_bar.currentIndex()
        idx = (idx + delta) % len(self._pages)
        self.tab_bar.setCurrentIndex(idx)

    def tile_all(self) -> None:
        self.set_mode(MODE_TILE)

    # ----- 布局构建 -----
    def _detach_all_pages(self) -> None:
        for page in self._pages:
            page.setParent(None)
        for pane in self._panes:
            pane.attach(None)
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._panes.clear()
        self._active_pane = None
        self._pane_focus = None

    def _make_pane(self) -> SessionPane:
        pane = SessionPane()
        pane.clicked.connect(self._on_pane_clicked)
        pane.close_requested.connect(self._on_pane_close)
        pane.maximize_requested.connect(self._on_pane_maximize)
        self._panes.append(pane)
        return pane

    @staticmethod
    def _configure_splitter(split: QSplitter) -> QSplitter:
        split.setObjectName("SessionSplitter")
        split.setHandleWidth(10)
        split.setChildrenCollapsible(False)
        split.setOpaqueResize(True)
        return split

    def _rebuild_layout(self) -> None:
        if self._building:
            return
        self._building = True
        try:
            current = self.current_page()
            self._pane_focus = None
            self._detach_all_pages()

            n = len(self._pages)
            mode = self._mode

            if mode == MODE_SINGLE or n <= 1:
                pane = self._make_pane()
                pane.btn_max.hide()
                self.content_layout.addWidget(pane)
                if self._pages:
                    target = current if current in self._pages else self._pages[-1]
                    pane.attach(target)
                    self._set_active_pane(pane)
                    self._sync_tab_to_page(target)
                else:
                    self._set_active_pane(pane)

            elif mode == MODE_H2:
                split = self._configure_splitter(QSplitter(Qt.Orientation.Horizontal))
                p1, p2 = self._make_pane(), self._make_pane()
                split.addWidget(p1)
                split.addWidget(p2)
                split.setSizes([500, 500])
                self.content_layout.addWidget(split)
                self._fill_panes(current)

            elif mode == MODE_V2:
                split = self._configure_splitter(QSplitter(Qt.Orientation.Vertical))
                p1, p2 = self._make_pane(), self._make_pane()
                split.addWidget(p1)
                split.addWidget(p2)
                split.setSizes([500, 500])
                self.content_layout.addWidget(split)
                self._fill_panes(current)

            elif mode == MODE_GRID4:
                outer = self._configure_splitter(QSplitter(Qt.Orientation.Vertical))
                top = self._configure_splitter(QSplitter(Qt.Orientation.Horizontal))
                bottom = self._configure_splitter(QSplitter(Qt.Orientation.Horizontal))
                p1, p2 = self._make_pane(), self._make_pane()
                p3, p4 = self._make_pane(), self._make_pane()
                top.addWidget(p1)
                top.addWidget(p2)
                bottom.addWidget(p3)
                bottom.addWidget(p4)
                top.setSizes([500, 500])
                bottom.setSizes([500, 500])
                outer.addWidget(top)
                outer.addWidget(bottom)
                outer.setSizes([500, 500])
                self.content_layout.addWidget(outer)
                self._fill_panes(current)

            else:  # MODE_TILE
                if n <= 4:
                    outer = self._configure_splitter(QSplitter(Qt.Orientation.Vertical))
                    top = self._configure_splitter(QSplitter(Qt.Orientation.Horizontal))
                    bottom = self._configure_splitter(QSplitter(Qt.Orientation.Horizontal))
                    panes = [self._make_pane() for _ in range(max(n, 1))]
                    while len(panes) < 4:
                        panes.append(self._make_pane())
                    top.addWidget(panes[0])
                    top.addWidget(panes[1])
                    bottom.addWidget(panes[2])
                    bottom.addWidget(panes[3])
                    top.setSizes([500, 500])
                    bottom.setSizes([500, 500])
                    outer.addWidget(top)
                    outer.addWidget(bottom)
                    outer.setSizes([500, 500])
                    self.content_layout.addWidget(outer)
                    self._fill_panes(current, fill_all=True)
                else:
                    cols = 3
                    grid = QWidget()
                    gl = QGridLayout(grid)
                    gl.setContentsMargins(0, 0, 0, 0)
                    gl.setSpacing(6)
                    for i in range(n):
                        gl.addWidget(self._make_pane(), i // cols, i % cols)
                    self.content_layout.addWidget(grid)
                    self._fill_panes(current, fill_all=True)

            for page in self._pages:
                if page.parent() is None:
                    # 未放入窗格的会话仍保持存活，挂到隐藏托管
                    page.hide()
                    page.setParent(self)
        finally:
            self._building = False

    def _on_pane_maximize(self, pane: SessionPane) -> None:
        if self._mode == MODE_SINGLE or len(self._panes) <= 1:
            return
        if self._pane_focus is pane:
            self._pane_focus = None
            for p in self._panes:
                p.show()
                p.set_maximized_look(False)
        else:
            self._pane_focus = pane
            for p in self._panes:
                if p is pane:
                    p.show()
                    p.set_maximized_look(True)
                else:
                    p.hide()
                    p.set_maximized_look(False)
            self._set_active_pane(pane)

    def _fill_panes(self, preferred: SessionPage | None, fill_all: bool = False) -> None:
        if not self._panes:
            return
        pages = list(self._pages)
        if not pages:
            self._set_active_pane(self._panes[0])
            return

        # 优先把 preferred 放在第一格
        if preferred in pages:
            pages.remove(preferred)
            pages.insert(0, preferred)

        limit = len(self._panes) if fill_all or self._mode == MODE_TILE else len(self._panes)
        for i, pane in enumerate(self._panes):
            if i < len(pages) and i < limit:
                pane.attach(pages[i])
            else:
                pane.attach(None)

        # 激活 preferred 所在窗格
        for pane in self._panes:
            if pane.page is preferred:
                self._set_active_pane(pane)
                break
        else:
            self._set_active_pane(self._panes[0])

    def _place_page_in_focus(self, page: SessionPage) -> None:
        if self._mode == MODE_SINGLE:
            if self._panes:
                self._panes[0].attach(page)
                self._set_active_pane(self._panes[0])
            return

        # 已在某个窗格中：聚焦即可
        for pane in self._panes:
            if pane.page is page:
                self._set_active_pane(pane)
                return

        # 否则放入当前活动窗格（替换）
        pane = self._active_pane or (self._panes[0] if self._panes else None)
        if pane is None:
            return
        # 若有空窗格优先填空
        for p in self._panes:
            if p.page is None:
                pane = p
                break
        old = pane.page
        pane.attach(page)
        self._set_active_pane(pane)
        # 被挤出的页面若别处没有展示，保持隐藏存活
        if old and all(p.page is not old for p in self._panes):
            old.setParent(self)
            old.hide()

    def _set_active_pane(self, pane: SessionPane) -> None:
        self._active_pane = pane
        for p in self._panes:
            p.set_active(p is pane)
        if pane.page:
            pane.page.terminal.setFocus()
            self.active_changed.emit(pane.page)

    def _sync_tab_to_page(self, page: SessionPage) -> None:
        try:
            idx = self._pages.index(page)
        except ValueError:
            return
        if self.tab_bar.currentIndex() != idx:
            self.tab_bar.blockSignals(True)
            self.tab_bar.setCurrentIndex(idx)
            self.tab_bar.blockSignals(False)

    # ----- 事件 -----
    def _on_tab_changed(self, index: int) -> None:
        if self._building or index < 0 or index >= len(self._pages):
            return
        page = self._pages[index]
        self._place_page_in_focus(page)
        self.active_changed.emit(page)

    def _on_tab_clicked(self, index: int) -> None:
        if index < 0 or index >= len(self._pages):
            return
        page = self._pages[index]
        self._place_page_in_focus(page)
        if page:
            page.terminal.setFocus()

    def _on_pane_clicked(self, pane: SessionPane) -> None:
        self._set_active_pane(pane)
        if pane.page:
            self._sync_tab_to_page(pane.page)
            self.active_changed.emit(pane.page)

    def _on_pane_close(self, page: SessionPage | None) -> None:
        if page is None:
            return
        try:
            idx = self._pages.index(page)
        except ValueError:
            return
        self._close_tab(idx)

    def _close_tab(self, index: int) -> None:
        if index < 0 or index >= len(self._pages):
            return
        page = self._pages[index]
        if page.is_connected():
            ret = QMessageBox.question(
                self,
                "关闭会话",
                f"会话「{page.title()}」仍在连接中，确定关闭？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return
        page.stop()
        self._pages.pop(index)
        self.tab_bar.removeTab(index)
        page.deleteLater()
        self._rebuild_layout()
        self.active_changed.emit(self.current_page())

    def _on_page_title(self, page: SessionPage) -> None:
        try:
            idx = self._pages.index(page)
        except ValueError:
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
        self.tab_bar.setTabText(idx, title)
        for pane in self._panes:
            if pane.page is page:
                pane.refresh_title()
