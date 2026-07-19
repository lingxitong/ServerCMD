"""多界面主题定义与样式表生成。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from servercmd import fonts as font_mod


@dataclass
class Theme:
    id: str
    name: str
    colors: dict[str, str]
    pixel_font: bool = False
    title_pixel: bool = False
    scanlines: bool = False
    grid: bool = False
    border_width: int = 1
    radius: int = 6  # 控件圆角（px）
    light: bool = False
    glass: bool = False  # 毛玻璃分层风格
    panel_title: str = "服务器列表"
    sftp_title: str = "文件传输 (SFTP)"
    status_prefix: str = ""
    window_suffix: str = ""
    tip_text: str = "[ ] 未连  [*] 已连  [~] 连接中  [!] 错误"
    idle_lines: tuple[str, ...] = (
        "会话未连接",
        "双击左侧服务器开始连接",
        "或使用「会话 → 快速连接」",
    )


THEMES: dict[str, Theme] = {
    "glass": Theme(
        id="glass",
        name="暮光玻璃",
        pixel_font=False,
        glass=True,
        border_width=1,
        radius=14,
        panel_title="服务器",
        sftp_title="文件传输",
        window_suffix="",
        tip_text="[ ] 未连接   [*] 已连接   [~] 连接中   [!] 错误",
        idle_lines=("尚未连接", "双击左侧服务器，或使用快速连接"),
        colors={
            "bg": "#12141A",
            "bg_deep": "#0C0D12",
            "bg_panel": "#1A1C24",
            "bg_alt": "#242733",
            "bg_glass": "#22252F",
            "fg": "#EDECE8",
            "fg_dim": "#8B909C",
            "accent": "#E0A85C",
            "accent_hot": "#F0C27A",
            "accent_cyan": "#7EB8C9",
            "border": "#2E323E",
            "border_light": "#3A3F4D",
            "border_dark": "#0A0B0F",
            "select": "#3A3428",
            "error": "#E86A6A",
            "warn": "#E0A85C",
            "tab_active": "#1A1C24",
            "tab_inactive": "#15171E",
            "menu_bg": "#1E212A",
            "menu_fg": "#EDECE8",
            "btn_face": "#2A2E3A",
            "btn_hi": "#343948",
            "btn_lo": "#14161C",
            "shell_hi": "#2A2E3A",
            "shell_lo": "#0E1016",
        },
    ),
    "pixel": Theme(
        id="pixel",
        name="像素风",
        pixel_font=True,
        title_pixel=True,
        scanlines=True,
        grid=True,
        border_width=3,
        radius=2,
        panel_title="◆ SERVER LIST",
        sftp_title="◆ FILE TRANSFER",
        status_prefix="◆ ",
        window_suffix=" ◆ PIXEL",
        tip_text="[ ] IDLE  [*] ON  [~] ...  [!] ERR",
        idle_lines=("> NO SIGNAL", "> 双击左侧服务器开始连接", "> 或 会话 / 快速连接"),
        colors={
            "bg": "#1A1C2C",
            "bg_deep": "#0F1020",
            "bg_panel": "#262B44",
            "bg_alt": "#333C57",
            "fg": "#E0F0E8",
            "fg_dim": "#7A8499",
            "accent": "#A8E72E",
            "accent_hot": "#FFCD75",
            "accent_cyan": "#41A6F6",
            "border": "#3D4663",
            "border_light": "#8B9BB4",
            "border_dark": "#0A0C14",
            "select": "#3E68D0",
            "error": "#FF6B6B",
            "warn": "#FFCD75",
            "tab_active": "#1A1C2C",
            "tab_inactive": "#262B44",
            "menu_bg": "#262B44",
            "menu_fg": "#E0F0E8",
            "btn_face": "#333C57",
            "btn_hi": "#5A6480",
            "btn_lo": "#15182A",
        },
    ),
    "classic_cmd": Theme(
        id="classic_cmd",
        name="经典 CMD",
        pixel_font=False,
        border_width=1,
        radius=4,
        panel_title="┌ 服务器列表",
        sftp_title="┌ 文件传输 (SFTP)",
        window_suffix=" — CMD",
        tip_text="状态: [ ]未连 [*]已连 [~]中 [!]错",
        idle_lines=(
            "会话未连接 — 从左侧双击服务器",
            "或使用「会话 → 快速连接」",
        ),
        colors={
            "bg": "#0C0C0C",
            "bg_deep": "#0C0C0C",
            "bg_panel": "#012456",
            "bg_alt": "#1A1A1A",
            "fg": "#CCCCCC",
            "fg_dim": "#808080",
            "accent": "#00FF00",
            "accent_hot": "#FFFF00",
            "accent_cyan": "#3B78FF",
            "border": "#555555",
            "border_light": "#888888",
            "border_dark": "#222222",
            "select": "#264F78",
            "error": "#FF5555",
            "warn": "#FFCC00",
            "tab_active": "#0C0C0C",
            "tab_inactive": "#1E1E1E",
            "menu_bg": "#F0F0F0",
            "menu_fg": "#000000",
            "btn_face": "#1A1A1A",
            "btn_hi": "#666666",
            "btn_lo": "#111111",
        },
    ),
    "matrix": Theme(
        id="matrix",
        name="黑客帝国",
        pixel_font=False,
        scanlines=True,
        border_width=1,
        radius=4,
        panel_title="▌ 节点列表",
        sftp_title="▌ 数据传输",
        status_prefix="▌ ",
        window_suffix=" — MATRIX",
        tip_text="[.] idle  [*] link  [~] sync  [!] fail",
        idle_lines=("wake up, neo...", "the matrix has you", "follow the white rabbit"),
        colors={
            "bg": "#020b02",
            "bg_deep": "#000000",
            "bg_panel": "#031a03",
            "bg_alt": "#0a220a",
            "fg": "#33FF66",
            "fg_dim": "#1A7A33",
            "accent": "#00FF41",
            "accent_hot": "#9AFF9A",
            "accent_cyan": "#00CC66",
            "border": "#0F3D0F",
            "border_light": "#1F6B1F",
            "border_dark": "#001400",
            "select": "#0B3D0B",
            "error": "#FF3333",
            "warn": "#AAFF00",
            "tab_active": "#000000",
            "tab_inactive": "#031a03",
            "menu_bg": "#031a03",
            "menu_fg": "#33FF66",
            "btn_face": "#0a220a",
            "btn_hi": "#1F6B1F",
            "btn_lo": "#001400",
        },
    ),
    "amber": Theme(
        id="amber",
        name="琥珀 CRT",
        pixel_font=False,
        scanlines=True,
        border_width=2,
        radius=6,
        panel_title="■ HOSTS",
        sftp_title="■ XFER",
        window_suffix=" — AMBER",
        tip_text="[ ] OFF  [*] ON  [~] ...  [!] ERR",
        idle_lines=("NO CARRIER", "Dial a host from the left panel"),
        colors={
            "bg": "#1A1000",
            "bg_deep": "#120A00",
            "bg_panel": "#2A1A00",
            "bg_alt": "#3A2500",
            "fg": "#FFB000",
            "fg_dim": "#8A5A00",
            "accent": "#FFCC33",
            "accent_hot": "#FFE066",
            "accent_cyan": "#FF9900",
            "border": "#664400",
            "border_light": "#CC8800",
            "border_dark": "#0A0600",
            "select": "#664400",
            "error": "#FF5522",
            "warn": "#FFDD55",
            "tab_active": "#120A00",
            "tab_inactive": "#2A1A00",
            "menu_bg": "#2A1A00",
            "menu_fg": "#FFB000",
            "btn_face": "#3A2500",
            "btn_hi": "#CC8800",
            "btn_lo": "#0A0600",
        },
    ),
    "slate": Theme(
        id="slate",
        name="石板暗色",
        pixel_font=False,
        border_width=1,
        radius=8,
        panel_title="服务器",
        sftp_title="文件传输",
        window_suffix="",
        tip_text="[ ] 未连接  [*] 已连接  [~] 连接中  [!] 错误",
        idle_lines=("尚未连接", "双击左侧服务器，或使用快速连接"),
        colors={
            "bg": "#1E1E1E",
            "bg_deep": "#151515",
            "bg_panel": "#252526",
            "bg_alt": "#2D2D30",
            "fg": "#D4D4D4",
            "fg_dim": "#858585",
            "accent": "#4EC9B0",
            "accent_hot": "#DCDCAA",
            "accent_cyan": "#569CD6",
            "border": "#3C3C3C",
            "border_light": "#6A6A6A",
            "border_dark": "#111111",
            "select": "#264F78",
            "error": "#F44747",
            "warn": "#CCA700",
            "tab_active": "#1E1E1E",
            "tab_inactive": "#2D2D30",
            "menu_bg": "#2D2D30",
            "menu_fg": "#D4D4D4",
            "btn_face": "#2D2D30",
            "btn_hi": "#6A6A6A",
            "btn_lo": "#111111",
        },
    ),
    "snow": Theme(
        id="snow",
        name="雪白浅色",
        pixel_font=False,
        border_width=1,
        radius=10,
        light=True,
        panel_title="服务器列表",
        sftp_title="文件传输",
        window_suffix=" — Light",
        tip_text="[ ] 未连接  [*] 已连接  [~] 连接中  [!] 错误",
        idle_lines=("尚未连接", "双击左侧服务器开始连接", "或使用「会话 → 快速连接」"),
        colors={
            "bg": "#F4F6F8",
            "bg_deep": "#FFFFFF",
            "bg_panel": "#EEF2F6",
            "bg_alt": "#E4EAF1",
            "fg": "#1F2933",
            "fg_dim": "#6B7785",
            "accent": "#0F766E",
            "accent_hot": "#B45309",
            "accent_cyan": "#2563EB",
            "border": "#D0D7DE",
            "border_light": "#E8EEF4",
            "border_dark": "#C5CDD6",
            "select": "#DBEAFE",
            "error": "#DC2626",
            "warn": "#D97706",
            "tab_active": "#FFFFFF",
            "tab_inactive": "#E8EEF4",
            "menu_bg": "#FFFFFF",
            "menu_fg": "#1F2933",
            "btn_face": "#FFFFFF",
            "btn_hi": "#F8FAFC",
            "btn_lo": "#D0D7DE",
        },
    ),
    "mist": Theme(
        id="mist",
        name="雾蓝浅色",
        pixel_font=False,
        border_width=1,
        radius=12,
        light=True,
        panel_title="服务器",
        sftp_title="传输",
        window_suffix=" — Mist",
        tip_text="[ ] 未连  [*] 已连  [~] 中  [!] 错",
        idle_lines=("等待连接…", "从左侧选择服务器，或快速连接"),
        colors={
            "bg": "#E8F1F8",
            "bg_deep": "#F7FBFF",
            "bg_panel": "#D9E8F5",
            "bg_alt": "#C9DDF0",
            "fg": "#16324F",
            "fg_dim": "#5A7A96",
            "accent": "#0E7490",
            "accent_hot": "#C2410C",
            "accent_cyan": "#0284C7",
            "border": "#B7CBDD",
            "border_light": "#D5E4F2",
            "border_dark": "#9BB4C9",
            "select": "#BAE6FD",
            "error": "#E11D48",
            "warn": "#EA580C",
            "tab_active": "#F7FBFF",
            "tab_inactive": "#D0E3F2",
            "menu_bg": "#F7FBFF",
            "menu_fg": "#16324F",
            "btn_face": "#F7FBFF",
            "btn_hi": "#FFFFFF",
            "btn_lo": "#B7CBDD",
        },
    ),
}


_current: Theme = THEMES["glass"]
_listeners: list[Callable[[Theme], None]] = []


def current_theme() -> Theme:
    return _current


def theme_list() -> list[Theme]:
    return list(THEMES.values())


def get_theme(theme_id: str) -> Theme:
    return THEMES.get(theme_id, THEMES["glass"])


def add_theme_listener(cb: Callable[[Theme], None]) -> None:
    _listeners.append(cb)


def ui_font_for_theme(theme: Theme | None = None, size: int = 12, title: bool = False) -> QFont:
    theme = theme or _current
    if theme.pixel_font or (title and theme.title_pixel):
        return font_mod.pixel_font(size if not title else max(8, size - 4), title=title and theme.title_pixel)
    if theme.glass:
        family = "Cascadia Code"
        font = QFont(family, size)
        font.setStyleHint(QFont.StyleHint.SansSerif)
        return font
    family = "Consolas" if not title else "Cascadia Mono"
    font = QFont(family, size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def build_stylesheet(theme: Theme, font_size: int = 12) -> str:
    c = theme.colors
    bw = theme.border_width
    r = max(0, int(theme.radius))
    r_sm = max(0, r // 2) if not theme.glass else max(6, r // 2)
    r_lg = (r + 4) if theme.glass else (r + 2 if r else 0)
    r_item = 10 if theme.glass else r_sm
    sel_fg = c["fg"] if theme.light or theme.glass else "#FFFFFF"
    menu_sel_fg = c["fg"] if theme.light or theme.glass else "#FFFFFF"
    if theme.pixel_font:
        ui = font_mod.UI_FONT_FAMILY
        title = font_mod.TITLE_FONT_FAMILY if theme.title_pixel else ui
        title_size = max(8, font_size - 4)
        font_stack = f'"{ui}"'
    elif theme.glass:
        ui = "Cascadia Code"
        title = "Cascadia Code"
        title_size = font_size + 1
        font_stack = '"Cascadia Code", "Microsoft YaHei UI", "Segoe UI", sans-serif'
    else:
        ui = "Consolas"
        title = "Consolas"
        title_size = font_size
        font_stack = f'"{ui}"'

    menu_bg = c["menu_bg"]
    menu_fg = c["menu_fg"]
    panel_bg = c.get("bg_glass", c["bg_panel"]) if theme.glass else c["bg_deep"]
    list_bg = c.get("bg_glass", c["bg_deep"]) if theme.glass else c["bg_deep"]
    item_pad = "8px 10px" if theme.glass else "3px 4px"
    item_min_h = 28 if theme.glass else 18
    btn_pad = "7px 16px" if theme.glass else "5px 14px"
    scroll_w = 10 if theme.glass else 12
    handle_bg = c["border_light"] if theme.glass else c["accent_cyan"]

    glass_extra = ""
    if theme.glass:
        glass_extra = f"""
    QWidget#TaskBarPanel {{
        background-color: {c["bg_panel"]};
        border-top: 1px solid {c["border"]};
        border-bottom-left-radius: {r_lg}px;
        border-bottom-right-radius: {r_lg}px;
    }}
    QLabel#TaskBarTitle {{
        color: {c["fg"]};
        font-weight: 600;
        background: transparent;
        border: none;
        padding: 0;
    }}
    QLabel#TaskBarCount {{
        color: {c["accent"]};
        background-color: {c["bg_alt"]};
        border: 1px solid {c["border"]};
        border-radius: 10px;
        padding: 2px 10px;
        min-width: 18px;
    }}
    QListWidget#TaskBarList {{
        background-color: transparent;
        border: none;
        outline: none;
        padding: 4px 8px 10px 8px;
    }}
    QListWidget#TaskBarList::item {{
        background-color: {c["bg_alt"]};
        border: 1px solid {c["border"]};
        border-radius: {r_item}px;
        padding: 10px 12px;
        margin: 3px 2px;
        min-height: 36px;
    }}
    QListWidget#TaskBarList::item:selected {{
        background-color: {c["select"]};
        border-color: {c["accent"]};
        color: {c["accent_hot"]};
    }}
    QListWidget#TaskBarList::item:hover:!selected {{
        background-color: {c["btn_face"]};
        border-color: {c["border_light"]};
    }}
    QLabel#TaskEmptyHint {{
        color: {c["fg_dim"]};
        padding: 18px 14px 22px 14px;
        background: transparent;
        border: none;
    }}
    QSplitter#SideTaskSplitter::handle {{
        background-color: {c["border"]};
        height: 1px;
        margin: 0 12px;
    }}
    QTreeWidget {{
        background-color: transparent;
        border: none;
        padding: 4px 6px;
    }}
    QCheckBox {{
        spacing: 8px;
        color: {c["fg"]};
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid {c["border_light"]};
        background: {c["bg_deep"]};
    }}
    QCheckBox::indicator:checked {{
        background: {c["accent"]};
        border-color: {c["accent"]};
    }}
    """

    return f"""
    * {{
        font-family: {font_stack};
        font-size: {font_size}px;
    }}
    QMainWindow {{
        background: transparent;
        color: {c["fg"]};
        font-family: {font_stack};
        font-size: {font_size}px;
    }}
    QWidget {{
        background-color: transparent;
        color: {c["fg"]};
        font-family: {font_stack};
        font-size: {font_size}px;
    }}
    QWidget#WindowHost, QWidget#RoundedShell, QWidget#AppBody {{
        background: transparent;
    }}
    QWidget#TitleBar {{
        background-color: {c["bg_panel"]};
        border-top-left-radius: {r_lg + 4}px;
        border-top-right-radius: {r_lg + 4}px;
        border-bottom: {bw}px solid {c["border"]};
    }}
    QLabel#TitleBarLabel {{
        color: {c["accent"]};
        font-weight: 600;
        background: transparent;
        padding-left: 6px;
        letter-spacing: 0.5px;
    }}
    QPushButton#TitleBtnMin, QPushButton#TitleBtnMax, QPushButton#TitleBtnClose {{
        background-color: {c["btn_face"]};
        color: {c["fg_dim"]};
        border: 1px solid {c["border"]};
        border-radius: {max(r_sm, 8)}px;
        padding: 0;
        min-height: 22px;
    }}
    QPushButton#TitleBtnMin:hover, QPushButton#TitleBtnMax:hover {{
        border-color: {c["accent"]};
        color: {c["accent_hot"]};
        background-color: {c["bg_alt"]};
    }}
    QPushButton#TitleBtnClose:hover {{
        background-color: {c["error"]};
        color: #FFFFFF;
        border-color: {c["error"]};
    }}
    QFrame#RoundedPanel {{
        background-color: {panel_bg};
        border: {bw}px solid {c["border"]};
        border-radius: {r_lg + 2}px;
    }}
    QStatusBar#AppStatusBar {{
        background-color: {c["bg_panel"]};
        color: {c["fg_dim"]};
        border-top: {bw}px solid {c["border"]};
        border-bottom-left-radius: {r_lg + 4}px;
        border-bottom-right-radius: {r_lg + 4}px;
        min-height: 28px;
    }}
    QMenuBar {{
        background-color: {menu_bg};
        color: {menu_fg};
        border-bottom: {bw}px solid {c["border"]};
        padding: 4px 10px;
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 6px 12px;
        color: {menu_fg};
        border: 1px solid transparent;
        border-radius: {r_item}px;
    }}
    QMenuBar::item:selected {{
        background: {c["select"]};
        color: {menu_sel_fg};
        border: 1px solid {c["border_light"]};
        border-radius: {r_item}px;
    }}
    QMenu {{
        background-color: {menu_bg};
        color: {menu_fg};
        border: {bw}px solid {c["border_light"]};
        border-radius: {r}px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 7px 24px 7px 14px;
        border-radius: {r_item}px;
    }}
    QMenu::item:selected {{
        background: {c["select"]};
        color: {c["accent_hot"]};
    }}
    QMenu::separator {{
        height: 1px;
        background: {c["border"]};
        margin: 5px 10px;
    }}
    QSplitter::handle {{
        background-color: {c["border"]};
        width: {2 if theme.glass else max(2, bw)}px;
        height: {2 if theme.glass else max(2, bw)}px;
        border-radius: {r_sm}px;
    }}
    QTreeWidget, QListWidget, QTableWidget {{
        background-color: {list_bg};
        color: {c["fg"]};
        border: {0 if theme.glass else bw}px solid {c["border_light"]};
        border-radius: {r}px;
        outline: none;
        alternate-background-color: {c["bg"]};
        gridline-color: {c["border"]};
        selection-background-color: {c["select"]};
        selection-color: {sel_fg};
    }}
    QTreeWidget::item, QListWidget::item {{
        padding: {item_pad};
        min-height: {item_min_h}px;
        border-radius: {r_item}px;
    }}
    QTreeWidget::item:selected, QListWidget::item:selected {{
        background-color: {c["select"]};
        color: {c["accent_hot"] if theme.glass else sel_fg};
    }}
    QTreeWidget::item:hover, QListWidget::item:hover {{
        background-color: {c["bg_alt"]};
    }}
    QHeaderView::section {{
        background-color: {c["bg_panel"]};
        color: {c["accent"]};
        border: 1px solid {c["border"]};
        border-radius: {r_sm}px;
        padding: 5px 10px;
    }}
    QTabWidget::pane {{
        border: {bw}px solid {c["border"]};
        border-radius: {r}px;
        background: {c["bg_deep"]};
        top: -1px;
    }}
    QTabBar::tab {{
        background: {c["tab_inactive"]};
        color: {c["fg_dim"]};
        border: {bw}px solid {c["border"]};
        border-bottom: none;
        border-top-left-radius: {r_item}px;
        border-top-right-radius: {r_item}px;
        padding: {"8px 16px" if theme.glass else "6px 14px"};
        margin-right: 4px;
        min-width: 70px;
    }}
    QTabBar::tab:selected {{
        background: {c["tab_active"]};
        color: {c["accent"]};
        border-color: {c["border_light"]};
    }}
    QTabBar::tab:hover:!selected {{
        color: {c["accent_hot"]};
    }}
    QLineEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {{
        background-color: {c["bg_deep"]};
        color: {c["fg"]};
        border: {bw}px solid {c["border"]};
        border-radius: {r_item if theme.glass else r}px;
        selection-background-color: {c["select"]};
        selection-color: {sel_fg};
        padding: {"6px 10px" if theme.glass else "4px 8px"};
    }}
    QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
        border-color: {c["accent"]};
    }}
    QComboBox::drop-down {{
        border-left: 1px solid {c["border"]};
        width: 22px;
        background: {c["btn_face"]};
        border-top-right-radius: {r_item if theme.glass else r}px;
        border-bottom-right-radius: {r_item if theme.glass else r}px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {c["bg_panel"]};
        color: {c["fg"]};
        selection-background-color: {c["select"]};
        selection-color: {sel_fg};
        border: {bw}px solid {c["border_light"]};
        border-radius: {r}px;
    }}
    QPushButton {{
        background-color: {c["btn_face"]};
        color: {c["fg"]};
        border: {bw}px solid {c["border"]};
        border-radius: {r_item if theme.glass else r}px;
        padding: {btn_pad};
        min-height: 22px;
    }}
    QPushButton:hover {{
        color: {c["accent_hot"]};
        border-color: {c["accent"]};
        background-color: {c["bg_alt"]};
    }}
    QPushButton:pressed {{
        background-color: {c["bg_deep"]};
        border-color: {c["accent_cyan"]};
    }}
    QPushButton:disabled {{
        color: {c["fg_dim"]};
        border-color: {c["border"]};
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: {scroll_w}px;
        border: none;
        border-radius: {r_sm}px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {handle_bg};
        min-height: 28px;
        border-radius: {r_sm}px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: transparent;
        height: {scroll_w}px;
        border: none;
        border-radius: {r_sm}px;
        margin: 2px 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: {handle_bg};
        min-width: 28px;
        border-radius: {r_sm}px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    QStatusBar {{
        background-color: {c["bg_panel"]};
        color: {c["fg_dim"]};
        border-top: {bw}px solid {c["border"]};
        min-height: 26px;
    }}
    QStatusBar::item {{ border: none; }}
    QStatusBar QLabel {{
        color: {c["fg_dim"]};
        padding: 0 10px;
        border-left: 1px solid {c["border"]};
        background: transparent;
    }}
    QLabel#PanelTitle {{
        color: {c["fg"]};
        padding: {"12px 14px" if theme.glass else "8px 12px"};
        border-bottom: {bw}px solid {c["border"]};
        background-color: {c["bg_panel"]};
        font-family: {font_stack};
        font-size: {title_size}px;
        font-weight: 600;
        border-top-left-radius: {r_lg + 2}px;
        border-top-right-radius: {r_lg + 2}px;
    }}
    QLabel#PixelTip {{
        color: {c["fg_dim"]};
        padding: {"8px 12px" if theme.glass else "6px 10px"};
        border-top: {bw}px solid {c["border"]};
        background-color: {c["bg_panel"]};
        border-bottom-left-radius: {r_lg + 2}px;
        border-bottom-right-radius: {r_lg + 2}px;
    }}
    QLabel#PaneTitle {{
        border-radius: {r_sm}px;
        padding: 2px 4px;
        color: {c["accent_hot"]};
    }}
    QLabel#PanePlaceholder {{
        color: {c["fg_dim"]};
        border-radius: {r}px;
    }}
    QFrame#SessionPane {{
        background-color: {c["bg_deep"]};
        border: {bw}px solid {c["border"]};
        border-radius: {r_lg}px;
    }}
    QDialog {{
        background-color: {c["bg"]};
        color: {c["fg"]};
        border: {bw}px solid {c["border_light"]};
        border-radius: {r_lg}px;
    }}
    QGroupBox {{
        border: {bw}px solid {c["border"]};
        border-radius: {r}px;
        margin-top: 12px;
        padding-top: 8px;
        color: {c["accent_hot"]};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 8px;
        padding: 0 4px;
        color: {c["accent"]};
    }}
    QProgressBar {{
        border: {bw}px solid {c["border"]};
        border-radius: {r_item if theme.glass else r}px;
        background: {c["bg_deep"]};
        text-align: center;
        color: {c["fg"]};
        height: 16px;
    }}
    QProgressBar::chunk {{
        background-color: {c["accent"]};
        border-radius: {max(0, (r_item if theme.glass else r) - 2)}px;
        margin: 1px;
    }}
    QMessageBox {{ background-color: {c["bg"]}; border-radius: {r}px; }}
    QMessageBox QLabel {{ color: {c["fg"]}; }}
    QToolTip {{
        background-color: {c["bg_panel"]};
        color: {c["fg"]};
        border: 1px solid {c["border_light"]};
        border-radius: {r_item}px;
        padding: 6px 10px;
    }}
    {glass_extra}
    """


def apply_theme(theme_id: str, font_size: int = 12) -> Theme:
    global _current
    _current = get_theme(theme_id)
    app = QApplication.instance()
    if app is not None:
        app.setFont(ui_font_for_theme(_current, font_size))
        app.setStyleSheet(build_stylesheet(_current, font_size))
    for cb in list(_listeners):
        try:
            cb(_current)
        except Exception:
            pass
    return _current
