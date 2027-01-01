from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

import src.ui.main_window as main_window_module
from src.core.models import create_recording
from src.core.repositories import JsonRecordingRepository
from src.ui.main_window import MainWindow


def _click(qtbot, widget):
    qtbot.mouseClick(widget, Qt.MouseButton.LeftButton)


def test_development_recording_path_remains_in_project_data(monkeypatch):
    monkeypatch.setattr(main_window_module.sys, "frozen", False, raising=False)

    expected = (
        Path(main_window_module.__file__).resolve().parents[2]
        / "data"
        / "recordings.json"
    )
    assert main_window_module._recordings_path() == expected


def test_packaged_recordings_use_local_app_data_and_persist(tmp_path, monkeypatch):
    monkeypatch.setattr(main_window_module.sys, "frozen", True, raising=False)
    install_dir = tmp_path / "Programs" / "SpawnTracker"
    monkeypatch.setattr(
        main_window_module.sys, "executable", str(install_dir / "SpawnTracker.exe")
    )
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "LocalAppData"))

    path = main_window_module._recordings_path()
    assert path == install_dir / "data" / "recordings.json"

    repository = JsonRecordingRepository(path)
    recording = create_recording("Isolated smoke test", "temporary-map")
    repository.save_active(recording)

    assert path.is_file()
    assert repository.load_active() == recording


def test_packaged_recording_migration_copies_legacy_file_without_deleting_it(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(main_window_module.sys, "frozen", True, raising=False)
    install_dir = tmp_path / "Programs" / "SpawnTracker"
    monkeypatch.setattr(
        main_window_module.sys, "executable", str(install_dir / "SpawnTracker.exe")
    )
    local_app_data = tmp_path / "LocalAppData"
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))
    legacy_path = local_app_data / "SpawnTracker" / "recordings.json"
    legacy_path.parent.mkdir(parents=True)
    recording = create_recording("Migration test", "temporary-map")
    JsonRecordingRepository(legacy_path).save_active(recording)

    destination = main_window_module._recordings_path()

    assert destination == install_dir / "data" / "recordings.json"
    assert JsonRecordingRepository(destination).load_active() == recording
    assert JsonRecordingRepository(legacy_path).load_active() == recording


def test_packaged_recording_migration_does_not_overwrite_destination(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(main_window_module.sys, "frozen", True, raising=False)
    install_dir = tmp_path / "Programs" / "SpawnTracker"
    monkeypatch.setattr(
        main_window_module.sys, "executable", str(install_dir / "SpawnTracker.exe")
    )
    local_app_data = tmp_path / "LocalAppData"
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))
    legacy_path = local_app_data / "SpawnTracker" / "recordings.json"
    destination = install_dir / "data" / "recordings.json"
    legacy_path.parent.mkdir(parents=True)
    destination.parent.mkdir(parents=True)
    JsonRecordingRepository(legacy_path).save_active(
        create_recording("Legacy test", "legacy-map")
    )
    existing = create_recording("Current test", "current-map")
    JsonRecordingRepository(destination).save_active(existing)

    assert main_window_module._recordings_path() == destination
    assert JsonRecordingRepository(destination).load_active() == existing
    assert JsonRecordingRepository(legacy_path).load_active().map_id == "legacy-map"


def test_packaged_storage_gui_workflow_saves_copies_and_reopens(
    qtbot, tmp_path, monkeypatch
):
    monkeypatch.setattr(main_window_module.sys, "frozen", True, raising=False)
    install_dir = tmp_path / "Programs" / "SpawnTracker"
    monkeypatch.setattr(
        main_window_module.sys, "executable", str(install_dir / "SpawnTracker.exe")
    )
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "LocalAppData"))

    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    _click(qtbot, window.home_screen.create_button)
    assert window.stack.currentIndex() == MainWindow.MAP_SELECTION

    map_button = next(
        button for button in window.map_selection_screen.map_buttons
        if button.accessibleName() == "BLOOD & STEEL"
    )
    _click(qtbot, map_button)
    assert window.stack.currentIndex() == MainWindow.WAVE_EDITOR

    camp_button = next(
        button for button in window.wave_editor_screen.zone_buttons
        if button.text() == "CAMP"
    )
    _click(qtbot, camp_button)
    _click(qtbot, window.wave_editor_screen.save_button)

    recording_path = install_dir / "data" / "recordings.json"
    assert recording_path.is_file()
    _click(qtbot, window.home_screen.copy_button)
    assert QApplication.clipboard().text() == window.home_screen.visible_copy_text()

    window.close()
    reopened_window = MainWindow()
    qtbot.addWidget(reopened_window)
    reopened_window.show()
    assert reopened_window.home_screen.edit_button.isEnabled()

    _click(qtbot, reopened_window.home_screen.edit_button)
    assert reopened_window.wave_editor_screen.entry_rows[0].entry_label.text() == "CAMP"
