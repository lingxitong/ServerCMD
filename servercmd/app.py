"""应用入口逻辑。"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from servercmd.fonts import load_pixel_fonts
from servercmd.main_window import MainWindow
from servercmd.settings import load_settings
from servercmd.storage import ensure_app_dir
from servercmd.theme import apply_theme


def run() -> int:
    ensure_app_dir()
    app = QApplication(sys.argv)
    app.setApplicationName("ServerCMD")
    app.setStyle("Fusion")

    load_pixel_fonts()
    settings = load_settings()
    apply_theme(settings.theme, settings.font_size)

    window = MainWindow()
    window.show()
    return app.exec()
