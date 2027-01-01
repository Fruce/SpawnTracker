"""Shared pytest setup for isolated Qt tests."""

from __future__ import annotations

import os
import sys

import pytest

# Select Qt's headless platform before any test imports PySide6 widgets.
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"
os.environ["QT_FONT_DPI"] = "96"



@pytest.fixture(autouse=True)
def close_qt_top_level_widgets_after_test():
    """Close and release top-level Qt widgets created by each test."""
    yield

    widgets_module = sys.modules.get("PySide6.QtWidgets")
    if widgets_module is None:
        return

    app = widgets_module.QApplication.instance()
    if app is None:
        return

    for widget in app.topLevelWidgets():
        widget.close()
        widget.deleteLater()

    app.processEvents()

