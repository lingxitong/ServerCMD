"""加载内置像素字体。"""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase

from servercmd.paths import assets_dir

_FONT_DIR = assets_dir() / "fonts"

# 运行时解析到的字体族名
UI_FONT_FAMILY = "Zpix"
MONO_FONT_FAMILY = "Zpix"
TITLE_FONT_FAMILY = "Press Start 2P"


def load_pixel_fonts() -> dict[str, str]:
    """注册 assets/fonts 下的像素字体，返回逻辑名 → 实际族名。"""
    global UI_FONT_FAMILY, MONO_FONT_FAMILY, TITLE_FONT_FAMILY
    mapping = {
        "zpix.ttf": "Zpix",
        "PressStart2P-Regular.ttf": "Press Start 2P",
    }
    resolved: dict[str, str] = {}
    for filename, fallback in mapping.items():
        path = _FONT_DIR / filename
        if not path.exists():
            resolved[fallback] = fallback
            continue
        font_id = QFontDatabase.addApplicationFont(str(path))
        families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
        family = families[0] if families else fallback
        resolved[fallback] = family

    UI_FONT_FAMILY = resolved.get("Zpix", "Zpix")
    MONO_FONT_FAMILY = UI_FONT_FAMILY
    TITLE_FONT_FAMILY = resolved.get("Press Start 2P", "Press Start 2P")
    return resolved


def pixel_font(size: int = 12, title: bool = False) -> QFont:
    family = TITLE_FONT_FAMILY if title else UI_FONT_FAMILY
    font = QFont(family, size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    # 关闭抗锯齿，保留像素棱角
    font.setStyleStrategy(
        QFont.StyleStrategy.NoAntialias
        | QFont.StyleStrategy.PreferQuality
        | QFont.StyleStrategy.NoSubpixelAntialias
    )
    font.setKerning(False)
    return font
