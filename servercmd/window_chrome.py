"""窗口圆角：Win11 DWM + 无边框透明圆角壳。"""

from __future__ import annotations

import sys
from ctypes import byref, c_int, sizeof, windll

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QRegion,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenuBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from servercmd.theme import current_theme

DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2
DWMWCP_DONOTROUND = 1


def apply_dwm_rounded_corners(hwnd: int, enable: bool = True) -> bool:
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        value = c_int(DWMWCP_ROUND if enable else DWMWCP_DONOTROUND)
        hr = windll.dwmapi.DwmSetWindowAttribute(
            int(hwnd),
            DWMWA_WINDOW_CORNER_PREFERENCE,
            byref(value),
            sizeof(value),
        )
        return hr == 0
    except Exception:
        return False


def rounded_mask(width: int, height: int, radius: int) -> QRegion:
    if radius <= 0 or width <= 0 or height <= 0:
        return QRegion(0, 0, width, height)
    path = QPainterPath()
    path.addRoundedRect(0, 0, float(width), float(height), float(radius), float(radius))
    return QRegion(path.toFillPolygon().toPolygon())


class TitleBar(QWidget):
    """单行顶栏：品牌名 + 菜单 + 窗口按钮（可拖动）。"""

    minimize_requested = Signal()
    maximize_requested = Signal()
    close_requested = Signal()

    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setFixedHeight(40)
        self._drag_pos: QPoint | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 0, 6, 0)
        root.setSpacing(4)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("TitleBarLabel")
        self.title_label.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        # 标签默认会吃掉鼠标；交给父级做拖窗
        self.title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        root.addWidget(self.title_label)

        self.menu_bar = QMenuBar()
        self.menu_bar.setObjectName("AppMenuBar")
        self.menu_bar.setNativeMenuBar(False)
        self.menu_bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        root.addWidget(self.menu_bar, 1)

        self.btn_min = QPushButton("—")
        self.btn_max = QPushButton("□")
        self.btn_close = QPushButton("×")
        for b, name in (
            (self.btn_min, "TitleBtnMin"),
            (self.btn_max, "TitleBtnMax"),
            (self.btn_close, "TitleBtnClose"),
        ):
            b.setObjectName(name)
            b.setFixedSize(36, 28)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            root.addWidget(b)

        self.btn_min.clicked.connect(self.minimize_requested.emit)
        self.btn_max.clicked.connect(self.maximize_requested.emit)
        self.btn_close.clicked.connect(self.close_requested.emit)

        # 子控件上的按下也要能拖窗（否则只有点到空隙才能动）
        self.title_label.installEventFilter(self)
        self.menu_bar.installEventFilter(self)

    def set_title(self, text: str) -> None:
        self.title_label.setText(text)

    def _is_window_button(self, widget: QObject | None) -> bool:
        w = widget
        while w is not None and w is not self:
            if w in (self.btn_min, self.btn_max, self.btn_close):
                return True
            w = w.parent() if isinstance(w, QObject) else None
        return False

    def _menu_hit(self, menu_local_pos: QPoint) -> bool:
        return self.menu_bar.actionAt(menu_local_pos) is not None

    def _start_move(self, global_pos: QPoint | None = None) -> None:
        """开始拖动窗口：优先用 Win32 原生拖，失败再退回手动 move。"""
        win = self.window()
        if win is None or win.isMaximized():
            return
        if sys.platform == "win32":
            try:
                hwnd = int(win.winId())
                # WM_NCLBUTTONDOWN = 0x00A1, HTCAPTION = 2
                windll.user32.ReleaseCapture()
                windll.user32.SendMessageW(hwnd, 0x00A1, 2, 0)
                return
            except Exception:
                pass
        if global_pos is not None:
            self._drag_pos = global_pos - win.frameGeometry().topLeft()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        et = event.type()
        if obj is self.title_label:
            if et == QEvent.Type.MouseButtonDblClick and isinstance(event, QMouseEvent):
                if event.button() == Qt.MouseButton.LeftButton:
                    self.maximize_requested.emit()
                    return True
            if et == QEvent.Type.MouseButtonPress and isinstance(event, QMouseEvent):
                if event.button() == Qt.MouseButton.LeftButton:
                    self._start_move(event.globalPosition().toPoint())
                    return True
        if obj is self.menu_bar:
            if et == QEvent.Type.MouseButtonDblClick and isinstance(event, QMouseEvent):
                if event.button() == Qt.MouseButton.LeftButton and not self._menu_hit(event.position().toPoint()):
                    self.maximize_requested.emit()
                    return True
            if et == QEvent.Type.MouseButtonPress and isinstance(event, QMouseEvent):
                if event.button() == Qt.MouseButton.LeftButton:
                    # 点在菜单项上：放行；点在空白处：拖窗
                    if not self._menu_hit(event.position().toPoint()):
                        self._start_move(event.globalPosition().toPoint())
                        return True
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if self._is_window_button(child):
                super().mousePressEvent(event)
                return
            if child is self.menu_bar and self._menu_hit(self.menu_bar.mapFrom(self, event.position().toPoint())):
                super().mousePressEvent(event)
                return
            self._start_move(event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        # 仅作为 Win32 拖窗失败时的后备
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            win = self.window()
            if win is None or win.isMaximized():
                return
            win.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not self._is_window_button(child):
                if child is self.menu_bar and self._menu_hit(self.menu_bar.mapFrom(self, event.position().toPoint())):
                    super().mouseDoubleClickEvent(event)
                    return
                self.maximize_requested.emit()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)


class RoundedShell(QWidget):
    """圆角外壳：绘制整体圆角背景。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RoundedShell")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._radius = 16
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)

    def content_layout(self) -> QVBoxLayout:
        return self._root

    def set_shell_radius(self, radius: int) -> None:
        self._radius = max(0, int(radius))
        self.update()

    def paintEvent(self, _event) -> None:
        theme = current_theme()
        c = theme.colors
        r = self._radius
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        path = QPainterPath()
        path.addRoundedRect(0.5, 0.5, self.width() - 1.0, self.height() - 1.0, float(r), float(r))
        if getattr(theme, "glass", False):
            grad = QLinearGradient(0, 0, 0, self.height())
            grad.setColorAt(0.0, QColor(c.get("shell_hi", c["bg_panel"])))
            grad.setColorAt(0.45, QColor(c["bg"]))
            grad.setColorAt(1.0, QColor(c.get("shell_lo", c["bg_deep"])))
            painter.fillPath(path, grad)
            pen = QPen(QColor(c.get("border_light", c["border"])))
            pen.setWidthF(1.0)
            painter.setPen(pen)
            painter.drawPath(path)
            hi = QPainterPath()
            hi.addRoundedRect(1.5, 1.5, self.width() - 3.0, self.height() - 3.0, float(max(0, r - 1)), float(max(0, r - 1)))
            painter.setPen(QPen(QColor(255, 255, 255, 18)))
            painter.drawPath(hi)
        else:
            painter.fillPath(path, QColor(c["bg"]))
            painter.setPen(QColor(c.get("border_light", c["border"])))
            painter.drawPath(path)


_EDGE = 6


class EdgeResizer:
    """无边框窗口边缘拖拽缩放。"""

    def __init__(self, window: QWidget):
        self.window = window
        self._mode: str | None = None
        self._origin_geo: QRect | None = None
        self._origin_mouse: QPoint | None = None

    def hit_test(self, pos: QPoint) -> str | None:
        w, h = self.window.width(), self.window.height()
        x, y = pos.x(), pos.y()
        left, right = x <= _EDGE, x >= w - _EDGE
        top, bottom = y <= _EDGE, y >= h - _EDGE
        if top and left:
            return "tl"
        if top and right:
            return "tr"
        if bottom and left:
            return "bl"
        if bottom and right:
            return "br"
        if left:
            return "l"
        if right:
            return "r"
        if top:
            return "t"
        if bottom:
            return "b"
        return None

    def update_cursor(self, pos: QPoint) -> None:
        mode = self.hit_test(pos)
        cursors = {
            "l": Qt.CursorShape.SizeHorCursor,
            "r": Qt.CursorShape.SizeHorCursor,
            "t": Qt.CursorShape.SizeVerCursor,
            "b": Qt.CursorShape.SizeVerCursor,
            "tl": Qt.CursorShape.SizeFDiagCursor,
            "br": Qt.CursorShape.SizeFDiagCursor,
            "tr": Qt.CursorShape.SizeBDiagCursor,
            "bl": Qt.CursorShape.SizeBDiagCursor,
        }
        if mode in cursors:
            self.window.setCursor(cursors[mode])
        else:
            self.window.unsetCursor()

    def begin(self, pos: QPoint) -> bool:
        mode = self.hit_test(pos)
        if mode is None or self.window.isMaximized():
            return False
        self._mode = mode
        self._origin_geo = self.window.geometry()
        self._origin_mouse = self.window.mapToGlobal(pos)
        return True

    def drag(self, global_pos: QPoint) -> None:
        if not self._mode or not self._origin_geo or not self._origin_mouse:
            return
        delta = global_pos - self._origin_mouse
        geo = QRect(self._origin_geo)
        min_w, min_h = 880, 520
        m = self._mode
        if "l" in m:
            geo.setLeft(min(geo.right() - min_w, self._origin_geo.left() + delta.x()))
        if "r" in m:
            geo.setRight(max(geo.left() + min_w, self._origin_geo.right() + delta.x()))
        if "t" in m:
            geo.setTop(min(geo.bottom() - min_h, self._origin_geo.top() + delta.y()))
        if "b" in m:
            geo.setBottom(max(geo.top() + min_h, self._origin_geo.bottom() + delta.y()))
        self.window.setGeometry(geo)

    def end(self) -> None:
        self._mode = None
        self._origin_geo = None
        self._origin_mouse = None
