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
    # —— 新增 10 种：参考 Linear / Vercel / Nord / SaaS Dashboard 等主流产品向配色 ——
    "carbon": Theme(
        id="carbon",
        name="碳黑青焰",
        glass=True,
        border_width=1,
        radius=12,
        panel_title="Servers",
        sftp_title="Transfer",
        tip_text="[ ] idle  [*] live  [~] …  [!] err",
        idle_lines=("No active session", "Connect a host from the left"),
        colors={
            "bg": "#18181B",
            "bg_deep": "#09090B",
            "bg_panel": "#27272A",
            "bg_alt": "#3F3F46",
            "bg_glass": "#1F1F23",
            "fg": "#FAFAFA",
            "fg_dim": "#A1A1AA",
            "accent": "#22D3EE",
            "accent_hot": "#67E8F9",
            "accent_cyan": "#2DD4BF",
            "border": "#3F3F46",
            "border_light": "#52525B",
            "border_dark": "#09090B",
            "select": "#164E63",
            "error": "#F87171",
            "warn": "#FBBF24",
            "tab_active": "#18181B",
            "tab_inactive": "#27272A",
            "menu_bg": "#27272A",
            "menu_fg": "#FAFAFA",
            "btn_face": "#3F3F46",
            "btn_hi": "#52525B",
            "btn_lo": "#18181B",
            "shell_hi": "#27272A",
            "shell_lo": "#09090B",
        },
    ),
    "nord": Theme(
        id="nord",
        name="极光北境",
        border_width=1,
        radius=10,
        panel_title="主机",
        sftp_title="传输",
        tip_text="[ ] 闲  [*] 通  [~] 中  [!] 错",
        idle_lines=("北极上空无信号", "从左侧连接一台服务器"),
        colors={
            "bg": "#2E3440",
            "bg_deep": "#242933",
            "bg_panel": "#3B4252",
            "bg_alt": "#434C5E",
            "fg": "#ECEFF4",
            "fg_dim": "#D8DEE9",
            "accent": "#88C0D0",
            "accent_hot": "#8FBCBB",
            "accent_cyan": "#81A1C1",
            "border": "#4C566A",
            "border_light": "#D8DEE9",
            "border_dark": "#242933",
            "select": "#5E81AC",
            "error": "#BF616A",
            "warn": "#EBCB8B",
            "tab_active": "#2E3440",
            "tab_inactive": "#3B4252",
            "menu_bg": "#3B4252",
            "menu_fg": "#ECEFF4",
            "btn_face": "#434C5E",
            "btn_hi": "#4C566A",
            "btn_lo": "#242933",
        },
    ),
    "ocean": Theme(
        id="ocean",
        name="深海仪表",
        glass=True,
        border_width=1,
        radius=12,
        panel_title="舰队",
        sftp_title="货舱",
        tip_text="[ ] 锚泊  [*] 在航  [~] 靠泊  [!] 告警",
        idle_lines=("海面上没有会话", "选择左侧主机出航"),
        colors={
            "bg": "#0C1E35",
            "bg_deep": "#071525",
            "bg_panel": "#1A2942",
            "bg_alt": "#243552",
            "bg_glass": "#152338",
            "fg": "#E0F2FE",
            "fg_dim": "#7DD3FC",
            "accent": "#38BDF8",
            "accent_hot": "#7DD3FC",
            "accent_cyan": "#34D399",
            "border": "#1E3A5F",
            "border_light": "#2A4A73",
            "border_dark": "#06101C",
            "select": "#0C4A6E",
            "error": "#F87171",
            "warn": "#FBBF24",
            "tab_active": "#0C1E35",
            "tab_inactive": "#1A2942",
            "menu_bg": "#1A2942",
            "menu_fg": "#E0F2FE",
            "btn_face": "#243552",
            "btn_hi": "#2A4A73",
            "btn_lo": "#071525",
            "shell_hi": "#1A2942",
            "shell_lo": "#071525",
        },
    ),
    "graphite": Theme(
        id="graphite",
        name="石墨极简",
        border_width=1,
        radius=8,
        panel_title="Hosts",
        sftp_title="Files",
        tip_text="[ ]  [∗]  [~]  [!]",
        idle_lines=("—", "Pick a server to begin"),
        colors={
            "bg": "#111111",
            "bg_deep": "#0A0A0A",
            "bg_panel": "#1A1A1A",
            "bg_alt": "#262626",
            "fg": "#F5F5F5",
            "fg_dim": "#A3A3A3",
            "accent": "#FAFAFA",
            "accent_hot": "#FFFFFF",
            "accent_cyan": "#D4D4D4",
            "border": "#2A2A2A",
            "border_light": "#404040",
            "border_dark": "#000000",
            "select": "#333333",
            "error": "#EF4444",
            "warn": "#EAB308",
            "tab_active": "#111111",
            "tab_inactive": "#1A1A1A",
            "menu_bg": "#1A1A1A",
            "menu_fg": "#F5F5F5",
            "btn_face": "#262626",
            "btn_hi": "#404040",
            "btn_lo": "#0A0A0A",
        },
    ),
    "sunset": Theme(
        id="sunset",
        name="暮橙仪表",
        glass=True,
        border_width=1,
        radius=12,
        panel_title="节点",
        sftp_title="投递",
        tip_text="[ ] 待命  [*] 在线  [~] 握手  [!] 故障",
        idle_lines=("黄昏未连线", "从左侧点亮一台主机"),
        colors={
            "bg": "#1C1917",
            "bg_deep": "#0C0A09",
            "bg_panel": "#292524",
            "bg_alt": "#44403C",
            "bg_glass": "#221F1C",
            "fg": "#FAFAF9",
            "fg_dim": "#A8A29E",
            "accent": "#F59E0B",
            "accent_hot": "#FBBF24",
            "accent_cyan": "#FB923C",
            "border": "#44403C",
            "border_light": "#57534E",
            "border_dark": "#0C0A09",
            "select": "#78350F",
            "error": "#F87171",
            "warn": "#FBBF24",
            "tab_active": "#1C1917",
            "tab_inactive": "#292524",
            "menu_bg": "#292524",
            "menu_fg": "#FAFAF9",
            "btn_face": "#44403C",
            "btn_hi": "#57534E",
            "btn_lo": "#0C0A09",
            "shell_hi": "#292524",
            "shell_lo": "#0C0A09",
        },
    ),
    "forest": Theme(
        id="forest",
        name="林夜翡翠",
        border_width=1,
        radius=10,
        panel_title="林地",
        sftp_title="运货",
        tip_text="[ ] 眠  [*] 醒  [~] 雾  [!] 警",
        idle_lines=("林中静悄悄", "连接左侧服务器开始工作"),
        colors={
            "bg": "#0F1F14",
            "bg_deep": "#0A140D",
            "bg_panel": "#1A2E1F",
            "bg_alt": "#243D2A",
            "fg": "#ECFDF5",
            "fg_dim": "#6EE7B7",
            "accent": "#34D399",
            "accent_hot": "#6EE7B7",
            "accent_cyan": "#A3E635",
            "border": "#1F3D28",
            "border_light": "#2D5A3A",
            "border_dark": "#071009",
            "select": "#065F46",
            "error": "#F87171",
            "warn": "#FDE047",
            "tab_active": "#0F1F14",
            "tab_inactive": "#1A2E1F",
            "menu_bg": "#1A2E1F",
            "menu_fg": "#ECFDF5",
            "btn_face": "#243D2A",
            "btn_hi": "#2D5A3A",
            "btn_lo": "#0A140D",
        },
    ),
    "paper": Theme(
        id="paper",
        name="纸白工坊",
        light=True,
        border_width=1,
        radius=10,
        panel_title="服务器",
        sftp_title="文件",
        tip_text="[ ] 未连  [*] 已连  [~] 中  [!] 错",
        idle_lines=("空白页", "从左侧选择服务器开始书写"),
        colors={
            "bg": "#F8FAFC",
            "bg_deep": "#FFFFFF",
            "bg_panel": "#F1F5F9",
            "bg_alt": "#E2E8F0",
            "fg": "#0F172A",
            "fg_dim": "#64748B",
            "accent": "#0EA5E9",
            "accent_hot": "#0284C7",
            "accent_cyan": "#06B6D4",
            "border": "#CBD5E1",
            "border_light": "#E2E8F0",
            "border_dark": "#94A3B8",
            "select": "#E0F2FE",
            "error": "#DC2626",
            "warn": "#D97706",
            "tab_active": "#FFFFFF",
            "tab_inactive": "#F1F5F9",
            "menu_bg": "#FFFFFF",
            "menu_fg": "#0F172A",
            "btn_face": "#FFFFFF",
            "btn_hi": "#F8FAFC",
            "btn_lo": "#CBD5E1",
        },
    ),
    "matcha": Theme(
        id="matcha",
        name="抹茶清风",
        light=True,
        border_width=1,
        radius=14,
        panel_title="主机",
        sftp_title="传送",
        tip_text="[ ] 静  [*] 通  [~] 雾  [!] 异",
        idle_lines=("茶烟未起", "左侧点选服务器即可开席"),
        colors={
            "bg": "#F3F7F0",
            "bg_deep": "#FCFFFB",
            "bg_panel": "#E7F0E3",
            "bg_alt": "#D5E5CF",
            "fg": "#1A2E1A",
            "fg_dim": "#5C7356",
            "accent": "#3F7D4E",
            "accent_hot": "#2F6B3D",
            "accent_cyan": "#4A9B6A",
            "border": "#C5D6BE",
            "border_light": "#DCE8D6",
            "border_dark": "#A8BFA0",
            "select": "#D8EDD4",
            "error": "#C23B3B",
            "warn": "#B8860B",
            "tab_active": "#FCFFFB",
            "tab_inactive": "#E7F0E3",
            "menu_bg": "#FCFFFB",
            "menu_fg": "#1A2E1A",
            "btn_face": "#FCFFFB",
            "btn_hi": "#F3F7F0",
            "btn_lo": "#C5D6BE",
        },
    ),
    "azure": Theme(
        id="azure",
        name="晴空云台",
        light=True,
        border_width=1,
        radius=14,
        panel_title="云主机",
        sftp_title="对象存储",
        tip_text="[ ] 离线  [*] 在线  [~] 同步  [!] 异常",
        idle_lines=("天空很干净", "连接左侧实例开始操作"),
        colors={
            "bg": "#F0F7FF",
            "bg_deep": "#FFFFFF",
            "bg_panel": "#E4EFFC",
            "bg_alt": "#D0E2F8",
            "fg": "#0B1F33",
            "fg_dim": "#5A7A96",
            "accent": "#2563EB",
            "accent_hot": "#1D4ED8",
            "accent_cyan": "#0891B2",
            "border": "#BFD3EA",
            "border_light": "#D9E6F5",
            "border_dark": "#9BB6D1",
            "select": "#DBEAFE",
            "error": "#E11D48",
            "warn": "#EA580C",
            "tab_active": "#FFFFFF",
            "tab_inactive": "#E4EFFC",
            "menu_bg": "#FFFFFF",
            "menu_fg": "#0B1F33",
            "btn_face": "#FFFFFF",
            "btn_hi": "#F0F7FF",
            "btn_lo": "#BFD3EA",
        },
    ),
    "copper": Theme(
        id="copper",
        name="铜锈工坊",
        glass=True,
        border_width=1,
        radius=10,
        panel_title="机架",
        sftp_title="装卸",
        tip_text="[ ] 冷  [*] 热  [~] 暖  [!] 熔",
        idle_lines=("工坊未开工", "左侧点选主机点火"),
        colors={
            "bg": "#1A1410",
            "bg_deep": "#100C09",
            "bg_panel": "#2A211A",
            "bg_alt": "#3D3228",
            "bg_glass": "#221A14",
            "fg": "#F5EDE4",
            "fg_dim": "#B8A090",
            "accent": "#D97757",
            "accent_hot": "#E8A07A",
            "accent_cyan": "#C4A484",
            "border": "#4A3B2F",
            "border_light": "#6B5444",
            "border_dark": "#0C0907",
            "select": "#5C3A28",
            "error": "#E85D5D",
            "warn": "#E8B84A",
            "tab_active": "#1A1410",
            "tab_inactive": "#2A211A",
            "menu_bg": "#2A211A",
            "menu_fg": "#F5EDE4",
            "btn_face": "#3D3228",
            "btn_hi": "#6B5444",
            "btn_lo": "#100C09",
            "shell_hi": "#2A211A",
            "shell_lo": "#100C09",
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
    QMainWindow {{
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
        font-weight: 700;
        background: transparent;
        padding: 0 8px 0 2px;
        letter-spacing: 0.4px;
    }}
    QMenuBar#AppMenuBar {{
        background: transparent;
        color: {menu_fg};
        border: none;
        padding: 0;
        margin: 0;
    }}
    QMenuBar#AppMenuBar::item {{
        background: transparent;
        padding: 6px 10px;
        color: {menu_fg};
        border: 1px solid transparent;
        border-radius: {r_item}px;
    }}
    QMenuBar#AppMenuBar::item:selected {{
        background: {c["select"]};
        color: {menu_sel_fg};
        border: 1px solid {c["border_light"]};
    }}
    QPushButton#TitleBtnMin, QPushButton#TitleBtnMax, QPushButton#TitleBtnClose {{
        background-color: transparent;
        color: {c["fg_dim"]};
        border: none;
        border-radius: {max(r_sm, 8)}px;
        padding: 0;
        min-height: 22px;
    }}
    QPushButton#TitleBtnMin:hover, QPushButton#TitleBtnMax:hover {{
        background-color: {c["bg_alt"]};
        color: {c["accent_hot"]};
    }}
    QPushButton#TitleBtnClose:hover {{
        background-color: {c["error"]};
        color: #FFFFFF;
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
        background-color: transparent;
        color: {menu_fg};
        border: none;
    }}
    QMenuBar::item {{
        background: transparent;
        padding: 6px 10px;
        color: {menu_fg};
        border-radius: {r_item}px;
    }}
    QMenuBar::item:selected {{
        background: {c["select"]};
        color: {menu_sel_fg};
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
        width: 6px;
        height: 6px;
        border-radius: {r_sm}px;
        margin: 1px;
    }}
    QSplitter#MainSplitter::handle, QSplitter#SessionSplitter::handle {{
        background-color: {c.get("border_light", c["border"])};
        width: 8px;
        height: 8px;
        border-radius: {r_sm}px;
        margin: 2px;
    }}
    QSplitter#MainSplitter::handle:hover, QSplitter#SessionSplitter::handle:hover {{
        background-color: {c["accent"]};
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
