"""兼容旧导入：实际主题见 theme.py。"""

from servercmd.theme import build_stylesheet, current_theme

FONT_SIZE = 12
FONT_FAMILY = "Consolas"


class _ColorProxy(dict):
    def __getitem__(self, key):
        return current_theme().colors[key]

    def get(self, key, default=None):
        return current_theme().colors.get(key, default)


COLORS = _ColorProxy()


def refresh_font_constants() -> None:
    pass


def app_stylesheet() -> str:
    return build_stylesheet(current_theme(), FONT_SIZE)
