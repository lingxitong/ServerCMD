"""窗口圆角：Win11 DWM + 无边框透明圆角壳。"""

from __future__ import annotations

import sys
from ctypes import byref, c_int, sizeof, windll

from PySide6.QtCore import QPoint, QRect, Qt, Signal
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
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from servercmd.theme import current_theme

DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2


def apply_dwm_rounded_corners(hwnd: int) -> bool:
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        value = c_int(DWMWCP_ROUND)
        hr = windll.dwmapi.DwmSetWindowAttribute(
            int(hwnd),
            DWMWA_WINDOW_CORNER_PREFERENCE,
            byref(value),
            sizeof(value),
        )
        return hr == 0
    except Exception:
        return False


class TitleBar(QWidget):
    """无边框窗口标题栏：拖动 / 最小化 / 最大化 / 关闭。"""

    minimize_requested = Signal()
    maximize_requested = Signal()
    close_requested = Signal()

    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setFixedHeight(38)
        self._drag_pos: QPoint | None = None

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 0, 8, 0)
        root.setSpacing(6)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("TitleBarLabel")
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        root.addWidget(self.title_label)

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

    def set_title(self, text: str) -> None:
        self.title_label.setText(text)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            self._drag_pos = event.globalPosition().toPoint() - win.frameGeometry().topLeft()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            win = self.window()
            if win.isMaximized():
                return
            win.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_requested.emit()
        super().mouseDoubleClickEvent(event)


class RoundedShell(QWidget):
    """圆角外壳：绘制整体圆角背景，并裁剪外轮廓。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RoundedShell")
        self._radius = 16
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)

    def content_layout(self) -> QVBoxLayout:
        return self._root

    def set_shell_radius(self, radius: int) -> None:
        self._radius = max(0, int(radius))
        self.update()
        self._apply_mask()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_mask()

    def _apply_mask(self) -> None:
        r = self._radius
        if r <= 0 or self.width() <= 0 or self.height() <= 0:
            self.clearMask()
            return
        path = QPainterPath()
        path.addRoundedRect(0, 0, float(self.width()), float(self.height()), float(r), float(r))
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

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
            # 内高光描边，做出轻玻璃分层感
            pen = QPen(QColor(c.get("border_light", c["border"])))
            pen.setWidthF(1.0)
            painter.setPen(pen)
            painter.drawPath(path)
            hi = QPainterPath()
            hi.addRoundedRect(1.5, 1.5, self.width() - 3.0, self.height() - 3.0, float(r - 1), float(r - 1))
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
