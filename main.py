
"""Launch the SpawnTracker desktop application."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from src.ui.main_window import MainWindow
from src.ui.theme import load_stylesheet


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("SpawnTracker")
    app.setOrganizationName("SpawnTracker")

    stylesheet = Path(__file__).parent / "src" / "assets" / "style.qss"
    app.setStyleSheet(load_stylesheet(stylesheet))

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
