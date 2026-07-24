"""
AI-Translation 入口。
面向控制算法与机器人领域的专业 AI 翻译工具。
"""

import sys

from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow
from src.version import __version__, __app_name__


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(__app_name__)
    app.setOrganizationName(__app_name__)
    app.setApplicationDisplayName(f"{__app_name__} v{__version__}")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
