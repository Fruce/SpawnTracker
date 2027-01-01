"""Geometry checks and review screenshots for the existing Qt screens."""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

import PySide6
import pytest
from PySide6.QtCore import QPoint, Qt, qVersion
from PySide6.QtGui import QFont, QFontDatabase, QFontMetrics
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QWidget

import src.ui.main_window as main_window_module
from src.core.models import SpawnEntry, Wave, create_recording
from src.core.repositories import JsonRecordingRepository
from src.ui.main_window import MainWindow
from src.ui.theme import Metrics, load_stylesheet


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = PROJECT_ROOT / "test-artifacts" / "gui"


@pytest.fixture
def app(qtbot):
    application = QApplication.instance()
    assert application is not None
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "bahnschrift.ttf"
    if font_path.is_file() and "Bahnschrift" not in QFontDatabase.families():
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        assert font_id >= 0, f"Could not load screenshot font: {font_path}"
    if "Bahnschrift" in QFontDatabase.families():
        application.setFont(QFont("Bahnschrift"))
    stylesheet = PROJECT_ROOT / "src" / "assets" / "style.qss"
    application.setStyleSheet(load_stylesheet(stylesheet))
    return application


@pytest.fixture
def window_factory(qtbot, app, monkeypatch: pytest.MonkeyPatch, tmp_path):
    repository = JsonRecordingRepository(tmp_path / "recordings.json")
    monkeypatch.setattr(
        main_window_module,
        "JsonRecordingRepository",
        lambda _application_path: repository,
    )

    def create_window() -> MainWindow:
        window = MainWindow()
        qtbot.addWidget(window)
        window.show()
        qtbot.waitUntil(window.isVisible)
        return window

    return create_window, repository


def _capture(widget: QWidget, relative_path: str) -> Path:
    path = ARTIFACT_ROOT / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    QApplication.processEvents()
    pixmap = widget.grab()
    assert not pixmap.isNull(), f"Could not capture {relative_path}"
    assert pixmap.save(str(path), "PNG"), f"Could not write {path}"
    return path


def _write_environment(app: QApplication) -> None:
    font_family = app.font().family()
    screen = app.primaryScreen()
    logical_dpi = screen.logicalDotsPerInch() if screen is not None else "unknown"
    details = (
        f"Python: {sys.version.split()[0]}",
        f"PySide6: {PySide6.__version__}",
        f"Qt: {qVersion()}",
        f"Platform: {app.platformName()}",
        f"QT_QPA_PLATFORM: {app.platformName()}",
        f"QT_SCALE_FACTOR: {os.environ.get('QT_SCALE_FACTOR', '1')}",
        f"QT_FONT_DPI: {os.environ.get('QT_FONT_DPI', '96')}",
        f"Application font: {font_family}",
        f"Screen logical DPI: {logical_dpi}",
    )
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    (ARTIFACT_ROOT / "environment.txt").write_text(
        "\n".join(details) + "\n", encoding="utf-8"
    )


def _assert_widget_tree_in_bounds(root: QWidget) -> None:
    """Check visible child geometry against each immediate parent rectangle."""
    for widget in root.findChildren(QWidget):
        if not widget.isVisible():
            continue
        parent = widget.parentWidget()
        if parent is None:
            continue

        geometry = widget.geometry()
        assert geometry.x() >= 0, f"{widget.objectName() or widget!r} starts left of parent"
        assert geometry.y() >= 0, f"{widget.objectName() or widget!r} starts above parent"
        assert geometry.x() + geometry.width() <= parent.width() + 1, (
            f"{widget.objectName() or widget!r} extends past its parent's right edge"
        )
        assert geometry.y() + geometry.height() <= parent.height() + 1, (
            f"{widget.objectName() or widget!r} extends past its parent's bottom edge"
        )


def _assert_label_text_fits(root: QWidget) -> None:
    """Check visible, non-wrapped labels for horizontal text clipping."""
    for label in root.findChildren(QLabel):
        text = label.text().strip()
        if not label.isVisible() or not text:
            continue
        metrics = QFontMetrics(label.font())
        contents = label.contentsRect()
        if label.wordWrap():
            text_height = metrics.boundingRect(
                contents, int(Qt.TextFlag.TextWordWrap), text
            ).height()
            assert text_height <= contents.height() + 1, (
                f"Wrapped text in {label.objectName() or label!r} is taller than its contents"
            )
        else:
            text_width = metrics.horizontalAdvance(text)
            assert text_width <= contents.width() + 1, (
                f"Text in {label.objectName() or label!r} is wider than its contents"
            )


def _assert_no_unexpected_sibling_overlap(root: QWidget) -> None:
    """Check sibling overlap, excluding the app's intentional layered panels."""
    intentional_overlay_parents = {
        "homePanel", "recordingRow", "mapCard", "entryRow", "rowContent",
    }
    parents = (root, *root.findChildren(QWidget))

    for parent in parents:
        if parent.objectName() in intentional_overlay_parents:
            continue
        if isinstance(parent, QMainWindow) and parent is not root:
            continue
        # Pop-out toolbar floats over the first row by design.
        if parent.windowTitle() == "SpawnTracker Pop-out":
            continue

        children = parent.findChildren(
            QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
        )
        visible = [child for child in children if child.isVisible()]
        for index, first in enumerate(visible):
            for second in visible[index + 1:]:
                overlap = first.geometry().intersected(second.geometry())
                assert overlap.width() <= 1 or overlap.height() <= 1, (
                    f"Unexpected overlap between {first.objectName() or first!r} "
                    f"and {second.objectName() or second!r} under "
                    f"{parent.objectName() or parent!r}"
                )


def _collect_layout_issues(root: QWidget, issues: list[str]) -> None:
    for check in (
        _assert_widget_tree_in_bounds,
        _assert_label_text_fits,
        _assert_no_unexpected_sibling_overlap,
    ):
        try:
            check(root)
        except AssertionError as error:
            issues.append(str(error))


def _click(qtbot, widget: QWidget) -> None:
    qtbot.mouseClick(widget, Qt.MouseButton.LeftButton)


def _start_new_recording(qtbot, window: MainWindow, map_name: str) -> None:
    _click(qtbot, window.home_screen.create_button)
    map_button = next(
        button for button in window.map_selection_screen.map_buttons
        if button.accessibleName() == map_name.upper()
    )
    _click(qtbot, map_button)
    assert window.stack.currentWidget() is window.wave_editor_screen


def _add_zone(qtbot, editor, zone_name: str) -> None:
    button = next(item for item in editor.zone_buttons if item.text() == zone_name.upper())
    _click(qtbot, button)


def test_home_geometry_resize_and_screenshots(qtbot, app, window_factory):
    window, _repository = window_factory
    window = window()
    issues = []
    qtbot.mouseMove(window, QPoint(1, 1))
    qtbot.wait(25)

    assert window.width() == Metrics.WINDOW_WIDTH
    collapsed_size = window.size()
    window.resize(collapsed_size.width() + 80, collapsed_size.height() + 80)
    assert window.size() == collapsed_size
    _collect_layout_issues(window, issues)
    _capture(window, "home/collapsed.png")

    _click(qtbot, window.home_screen.show_more_button)
    qtbot.waitUntil(lambda: window.home_screen.expanded)
    assert window.height() == Metrics.home_window_height(Metrics.TOTAL_RECORDING_ROWS)
    assert window.home_screen.recording_rows[-1].isVisible()
    _collect_layout_issues(window, issues)
    _capture(window, "home/expanded.png")
    _write_environment(app)
    assert not issues, "Layout issues:\\n" + "\\n".join(issues)


def test_map_selection_and_wave_editor_layout_states(qtbot, window_factory):
    window, _repository = window_factory
    window = window()
    issues = []
    qtbot.mouseMove(window, QPoint(1, 1))
    qtbot.wait(25)

    _click(qtbot, window.home_screen.create_button)
    assert window.stack.currentWidget() is window.map_selection_screen
    _collect_layout_issues(window, issues)
    _capture(window, "map-selection/default.png")

    _click(qtbot, next(
        button for button in window.map_selection_screen.map_buttons
        if button.accessibleName() == "BLOOD & STEEL"
    ))
    editor = window.wave_editor_screen
    assert window.stack.currentWidget() is editor
    assert editor.isVisible()

    _collect_layout_issues(window, issues)
    _capture(window, "wave-editor/first-empty.png")

    _add_zone(qtbot, editor, "Camp")
    _collect_layout_issues(window, issues)
    _capture(window, "wave-editor/first-one-entry.png")

    _add_zone(qtbot, editor, "Cliff")
    _add_zone(qtbot, editor, "Island")
    _collect_layout_issues(window, issues)
    _capture(window, "wave-editor/first-three-entries.png")

    for _ in range(14):
        _click(qtbot, editor.next_button)
    assert editor.wave_title_label.text() == "WAVE 15"
    _collect_layout_issues(window, issues)
    _capture(window, "wave-editor/last-wave.png")
    assert not issues, "Layout issues:\\n" + "\\n".join(issues)


def test_popout_geometry_resizing_and_screenshots(qtbot, window_factory):
    window, repository = window_factory
    recording = create_recording("Blood & Steel", "blood-steel")
    recording = replace(
        recording,
        waves=(Wave((
            SpawnEntry("camp", "unknown"),
            SpawnEntry("cliff", "unknown"),
        )),) + recording.waves[1:],
    )
    repository.save_active(recording)
    window = window()
    issues = []

    _click(qtbot, window.home_screen.popout_button)
    popout = window._popout_window
    assert popout is not None and popout.isVisible()
    _collect_layout_issues(popout, issues)
    _capture(popout, "popout/expanded.png")

    popout.resize(260, 500)
    qtbot.waitUntil(lambda: popout.size().width() == 260)
    _collect_layout_issues(popout, issues)
    assert popout.width() >= popout.minimumWidth()

    qtbot.mouseMove(popout, QPoint(popout.width() - 10, 15))
    qtbot.waitUntil(popout.controls_widget.isVisible)
    _click(qtbot, popout.show_more_button)
    assert not popout._expanded
    _collect_layout_issues(popout, issues)
    _capture(popout, "popout/collapsed.png")
    assert popout.width() == 260
    assert not issues, "Layout issues:\\n" + "\\n".join(issues)

    popout.close()




