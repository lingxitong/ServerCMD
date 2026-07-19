"""基于 pyte 的终端控件（等宽网格绘制 / 主题 / Tab 补全）。"""

from __future__ import annotations

import pyte
from PySide6.QtCore import QEvent, QTimer, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontInfo,
    QFontMetrics,
    QKeyEvent,
    QPainter,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import QApplication, QWidget

from servercmd.theme import Theme, current_theme, ui_font_for_theme


def _terminal_font(theme: Theme, size: int) -> QFont:
    """终端必须用真正的等宽字体，否则光标列与文字会对不齐。"""
    if theme.pixel_font:
        return ui_font_for_theme(theme, size)
    for family in ("Cascadia Mono", "Consolas", "Cascadia Code", "Lucida Console", "Courier New"):
        font = QFont(family, size)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        info = QFontInfo(font)
        if info.fixedPitch() or family in info.family():
            return font
    font = QFont("monospace", size)
    font.setStyleHint(QFont.StyleHint.TypeWriter)
    font.setFixedPitch(True)
    return font


class TerminalWidget(QWidget):
    """字符网格终端：接收 SSH 字节流，回传键盘输入。"""

    input_ready = Signal(bytes)
    size_changed = Signal(int, int)  # cols, rows

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)

        self._font_size = 12
        self._theme = current_theme()
        self._apply_font_metrics()

        self._cols = 80
        self._rows = 24
        self._screen = pyte.Screen(self._cols, self._rows)
        self._stream = pyte.ByteStream(self._screen)

        self._cursor_visible = True
        self._connected = False
        self._ctrl_c_is_copy = False
        self._cmd_buf = ""
        self._refresh_colors()

        self._blink = QTimer(self)
        self._blink.setInterval(530)
        self._blink.timeout.connect(self._toggle_cursor)
        self._blink.start()

        self._dirty = True
        self._refresh = QTimer(self)
        self._refresh.setInterval(16)
        self._refresh.timeout.connect(self._maybe_update)
        self._refresh.start()

        # 拖动窗口/分屏时会连续触发 resize；本地网格可即时更新，
        # 远端 PTY 必须防抖，否则 bash 会对每次 SIGWINCH 重绘 prompt 刷屏。
        self._pending_pty: tuple[int, int] | None = None
        self._last_pty: tuple[int, int] | None = None
        self._pty_timer = QTimer(self)
        self._pty_timer.setSingleShot(True)
        self._pty_timer.setInterval(120)
        self._pty_timer.timeout.connect(self._emit_pty_size)

    def focusNextPrevChild(self, _next: bool) -> bool:
        """阻止 Tab/Shift+Tab 切换窗口焦点，交给远程 shell 做补全。"""
        return False

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.KeyPress:
            ke = event  # type: ignore[assignment]
            if isinstance(ke, QKeyEvent) and ke.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                if self._connected:
                    self.keyPressEvent(ke)
                    return True
        return super().event(event)

    def apply_theme(self, theme: Theme | None = None) -> None:
        self._theme = theme or current_theme()
        self._refresh_colors()
        self._apply_font_metrics()
        self._recalc_size()
        self._dirty = True
        self.update()

    def set_font_size(self, size: int) -> None:
        self._font_size = max(10, min(28, size))
        self._apply_font_metrics()
        self._recalc_size()
        self._dirty = True
        self.update()

    def set_ctrl_c_copy(self, enabled: bool) -> None:
        self._ctrl_c_is_copy = enabled

    def set_connected(self, ok: bool) -> None:
        self._connected = ok
        self._dirty = True

    def feed(self, data: bytes) -> None:
        if not data:
            return
        try:
            self._stream.feed(data)
        except Exception:
            try:
                self._stream.feed(data.decode("utf-8", errors="replace").encode("utf-8"))
            except Exception:
                pass
        self._dirty = True

    def clear_screen(self) -> None:
        self._screen.reset()
        self._dirty = True

    def cols_rows(self) -> tuple[int, int]:
        return self._cols, self._rows

    def _refresh_colors(self) -> None:
        c = self._theme.colors
        self._bg = QColor(c.get("bg_deep", c["bg"]))
        self._fg = QColor(c["fg"])
        self._cursor_color = QColor(c["accent"])
        self._grid = QColor(c["border"])
        self._grid.setAlpha(40 if self._theme.grid else 0)
        self._scan = QColor(0, 0, 0, 45 if self._theme.scanlines else 0)
        self._accent_hot = QColor(c["accent_hot"])
        self._accent = QColor(c["accent"])
        self._fg_dim = QColor(c["fg_dim"])

    def _apply_font_metrics(self) -> None:
        self._font = _terminal_font(self._theme, self._font_size)
        self._fm = QFontMetrics(self._font)
        pad = 2 if self._theme.pixel_font else 1
        # 用多个字符取最大宽，避免某些字体 "W" 偏窄
        advances = [
            self._fm.horizontalAdvance("W"),
            self._fm.horizontalAdvance("M"),
            self._fm.horizontalAdvance("0"),
            self._fm.averageCharWidth(),
        ]
        self._cell_w = max(7, int(max(advances)))
        self._cell_h = max(14, self._fm.height() + pad)

    def _toggle_cursor(self) -> None:
        self._cursor_visible = not self._cursor_visible
        self._dirty = True

    def _maybe_update(self) -> None:
        if self._dirty:
            self._dirty = False
            self.update()

    def _recalc_size(self) -> None:
        cols = max(20, (self.width() - 4) // max(1, self._cell_w))
        rows = max(5, self.height() // max(1, self._cell_h))
        if cols != self._cols or rows != self._rows:
            self._cols, self._rows = cols, rows
            self._screen.resize(rows, cols)
            self._pending_pty = (cols, rows)
            self._pty_timer.start()

    def _emit_pty_size(self) -> None:
        size = self._pending_pty or (self._cols, self._rows)
        if size == self._last_pty:
            return
        self._last_pty = size
        self.size_changed.emit(size[0], size[1])

    def flush_pty_size(self) -> None:
        """连接建立后立刻同步一次最终尺寸。"""
        self._pty_timer.stop()
        self._pending_pty = (self._cols, self._rows)
        self._emit_pty_size()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._recalc_size()
        self._dirty = True

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        aa = not self._theme.pixel_font
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, aa)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.fillRect(self.rect(), self._bg)

        if self._theme.grid and self._grid.alpha() > 0:
            painter.setPen(QPen(self._grid, 1))
            step = self._cell_w * 4
            for x in range(0, self.width(), step):
                painter.drawLine(x, 0, x, self.height())
            for y in range(0, self.height(), self._cell_h):
                painter.drawLine(0, y, self.width(), y)

        painter.setFont(self._font)
        painter.setPen(self._fg)
        ox = 2
        baseline = self._fm.ascent()

        # 逐格绘制：光标列与字符列严格对齐（整行 drawText 在非完美等宽时会跑偏）
        # pyte buffer 行是稀疏 defaultdict，不能用 len(row) 判断列数
        buf = self._screen.buffer
        for y in range(self._rows):
            row = buf[y]
            py = y * self._cell_h + baseline
            for x in range(self._cols):
                cell = row[x]
                ch = getattr(cell, "data", None) or ""
                if not ch or ch == " ":
                    continue
                painter.drawText(ox + x * self._cell_w, py, ch)

        if self._cursor_visible and self._connected:
            cx = int(self._screen.cursor.x)
            cy = int(self._screen.cursor.y)
            if 0 <= cy < self._rows and 0 <= cx < self._cols:
                x = cx * self._cell_w + ox
                y = cy * self._cell_h
                painter.fillRect(x, y, self._cell_w, self._cell_h, self._cursor_color)
                ch = " "
                try:
                    cell = self._screen.buffer[cy][cx]
                    ch = getattr(cell, "data", None) or " "
                except Exception:
                    pass
                if ch and ch != " ":
                    painter.setPen(self._bg)
                    painter.drawText(x, y + baseline, ch)

        if self._theme.scanlines and self._scan.alpha() > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._scan)
            for y in range(0, self.height(), 4):
                painter.drawRect(0, y, self.width(), 1)

        if not self._connected:
            lines = self._theme.idle_lines
            colors = (self._accent_hot, self._accent, self._fg_dim)
            for i, text in enumerate(lines):
                painter.setPen(colors[i % len(colors)])
                painter.drawText(12, 32 + i * (self._cell_h + 4), text)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if not self._connected:
            super().keyPressEvent(event)
            return

        key = event.key()
        mods = event.modifiers()
        text = event.text()

        if key == Qt.Key.Key_Tab and not (mods & Qt.KeyboardModifier.ShiftModifier):
            self.input_ready.emit(b"\t")
            from servercmd.sound import get_sound_engine

            get_sound_engine().play("tab")
            event.accept()
            return
        if key in (Qt.Key.Key_Backtab, Qt.Key.Key_Tab) and (
            mods & Qt.KeyboardModifier.ShiftModifier or key == Qt.Key.Key_Backtab
        ):
            self.input_ready.emit(b"\x1b[Z")
            event.accept()
            return

        if mods == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_C:
            if self._ctrl_c_is_copy:
                return
            self.input_ready.emit(b"\x03")
            self._cmd_buf = ""
            event.accept()
            return
        if mods == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_V:
            clip = QApplication.clipboard().text()
            if clip:
                self._cmd_buf += clip.replace("\r", "").replace("\n", "")
                self.input_ready.emit(clip.encode("utf-8", errors="replace"))
            event.accept()
            return
        if mods == Qt.KeyboardModifier.ControlModifier and key == Qt.Key.Key_L:
            self.input_ready.emit(b"\x0c")
            from servercmd.sound import get_sound_engine

            get_sound_engine().play("clear")
            event.accept()
            return

        mapping = {
            Qt.Key.Key_Return: b"\r",
            Qt.Key.Key_Enter: b"\r",
            Qt.Key.Key_Backspace: b"\x7f",
            Qt.Key.Key_Escape: b"\x1b",
            Qt.Key.Key_Up: b"\x1b[A",
            Qt.Key.Key_Down: b"\x1b[B",
            Qt.Key.Key_Right: b"\x1b[C",
            Qt.Key.Key_Left: b"\x1b[D",
            Qt.Key.Key_Home: b"\x1b[H",
            Qt.Key.Key_End: b"\x1b[F",
            Qt.Key.Key_PageUp: b"\x1b[5~",
            Qt.Key.Key_PageDown: b"\x1b[6~",
            Qt.Key.Key_Delete: b"\x1b[3~",
            Qt.Key.Key_Insert: b"\x1b[2~",
            Qt.Key.Key_F1: b"\x1bOP",
            Qt.Key.Key_F2: b"\x1bOQ",
            Qt.Key.Key_F3: b"\x1bOR",
            Qt.Key.Key_F4: b"\x1bOS",
            Qt.Key.Key_F5: b"\x1b[15~",
            Qt.Key.Key_F6: b"\x1b[17~",
            Qt.Key.Key_F7: b"\x1b[18~",
            Qt.Key.Key_F8: b"\x1b[19~",
            Qt.Key.Key_F9: b"\x1b[20~",
            Qt.Key.Key_F10: b"\x1b[21~",
            Qt.Key.Key_F11: b"\x1b[23~",
            Qt.Key.Key_F12: b"\x1b[24~",
        }
        if key in mapping:
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._on_submit_command()
            elif key == Qt.Key.Key_Backspace:
                self._cmd_buf = self._cmd_buf[:-1]
            self.input_ready.emit(mapping[key])
            event.accept()
            return

        if mods == Qt.KeyboardModifier.ControlModifier and text:
            ch = text.upper()
            if len(ch) == 1 and "A" <= ch <= "Z":
                self.input_ready.emit(bytes([ord(ch) - 64]))
                event.accept()
                return

        if text:
            if text.isprintable():
                self._cmd_buf += text
            self.input_ready.emit(text.encode("utf-8", errors="replace"))
            event.accept()
            return

        super().keyPressEvent(event)

    def _on_submit_command(self) -> None:
        from servercmd.sound import get_sound_engine

        line = self._cmd_buf.strip()
        self._cmd_buf = ""
        eng = get_sound_engine()
        if not line:
            eng.play("key")
            return
        cmd = line.split(maxsplit=1)[0].lower()
        if cmd in ("cd", "chdir", "pushd", "popd"):
            eng.play("cd")
        elif cmd in ("clear", "cls", "reset"):
            eng.play("clear")
        elif cmd in ("ls", "ll", "dir", "pwd"):
            eng.play("ui")
        elif cmd in ("exit", "logout"):
            eng.play("ui")
        else:
            eng.play("key")

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self._dirty = True
