"""Qt interaction tests for SpawnTracker recording workflows."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QPushButton

import src.ui.main_window as main_window_module
import src.ui.screens as screens_module
from src.core.models import SpawnEntry, Wave, create_recording
from src.core.output import recording_wave_lines
from src.core.repositories import JsonRecordingRepository
from src.ui.main_window import MainWindow


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("The Shores of Vengeance", "the-shores-of-vengeance"),
        ("The Defense of Aoi Village", "the-defense-of-aoi-village"),
        ("The Shadows of War", "the-shadows-of-war"),
        ("Blood in the Snow", "blood-in-the-snow"),
        ("Twilight & Ashes", "twilight-ashes"),
        ("Blood & Steel", "blood-steel"),
        ("  Hut  Cliff!  ", "hut-cliff"),
    ],
)
def test_catalog_identifier_preserves_existing_name_to_id_rules(label, expected):
    assert screens_module._catalog_identifier(label) == expected


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """Redirect MainWindow persistence to an isolated temporary JSON file."""
    temporary_repository = JsonRecordingRepository(tmp_path / "recordings.json")
    monkeypatch.setattr(
        main_window_module,
        "JsonRecordingRepository",
        lambda _application_path: temporary_repository,
    )
    return temporary_repository


@pytest.fixture
def main_window(qtbot, repository):
    def create_window():
        window = MainWindow()
        qtbot.addWidget(window)
        window.show()
        return window

    return create_window


def _click(qtbot, widget) -> None:
    qtbot.mouseClick(widget, Qt.MouseButton.LeftButton)


def _start_new_recording(qtbot, window: MainWindow, map_name: str) -> None:
    _click(qtbot, window.home_screen.create_button)
    assert window.stack.currentIndex() == MainWindow.MAP_SELECTION

    map_button = next(
        button for button in window.map_selection_screen.map_buttons
        if button.accessibleName() == map_name.upper()
    )
    _click(qtbot, map_button)
    assert window.stack.currentIndex() == MainWindow.WAVE_EDITOR


def _add_zone(qtbot, editor, zone_name: str) -> None:
    zone_button = next(
        button for button in editor.zone_buttons
        if button.text() == zone_name.upper()
    )
    _click(qtbot, zone_button)


def _recording_with_first_wave(entries=()):
    base = create_recording("Blood & Steel", "blood-steel")
    return replace(base, waves=(Wave(tuple(entries)),) + base.waves[1:])


def _click_unsaved_dialog_button(qtbot, window: MainWindow, object_name: str) -> None:
    def click_button() -> None:
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, QDialog)
        button = dialog.findChild(QPushButton, object_name)
        assert button is not None
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)

    QTimer.singleShot(0, click_button)
    _click(qtbot, window.wave_editor_screen.back_button)


def test_initialization_navigation_map_selection_and_editor(qtbot, main_window):
    window = main_window()
    assert window.stack.currentIndex() == MainWindow.HOME
    assert not window.home_screen.edit_button.isEnabled()

    _click(qtbot, window.home_screen.create_button)
    assert window.stack.currentIndex() == MainWindow.MAP_SELECTION

    _click(qtbot, window.map_selection_screen.back_button)
    assert window.stack.currentIndex() == MainWindow.HOME

    _start_new_recording(qtbot, window, "Blood & Steel")
    assert window.wave_editor_screen.wave_title_label.text() == "WAVE 01"
    assert [button.text() for button in window.wave_editor_screen.zone_buttons] == [
        "CAMP", "CLIFF", "ISLAND"
    ]

    _click(qtbot, window.wave_editor_screen.back_button)
    assert window.stack.currentIndex() == MainWindow.HOME


def test_corrupt_recording_load_shows_error_dialog(qtbot, main_window, repository, monkeypatch):
    repository.path.write_text("{ invalid json", encoding="utf-8")
    dialogs = []

    def record_critical(parent, title, message):
        dialogs.append((parent, title, message))

    monkeypatch.setattr(QMessageBox, "critical", record_critical)
    window = main_window()
    qtbot.waitUntil(lambda: bool(dialogs))

    parent, title, message = dialogs[0]
    assert parent is window
    assert title == "Could not load recordings"
    assert "The existing recording file was left untouched." in message


@pytest.mark.parametrize(
    ("catalog_contents", "expected_error"),
    [
        (b"{}", RuntimeError),
        (b'[{"name":"Blood & Steel","zones":{}}]', RuntimeError),
        (b'[{"name":"Blood & Steel"}]', RuntimeError),
        (b"{", RuntimeError),
        (b"\xff", RuntimeError),
        (b'[{"name":"Another Map","zones":[]}]', ValueError),
    ],
)
def test_map_catalog_errors_keep_a_clear_boundary(
    qtbot, main_window, tmp_path, monkeypatch, catalog_contents, expected_error
):
    window = main_window()
    temporary_catalog = tmp_path / "maps.json"
    temporary_catalog.write_bytes(catalog_contents)
    project_catalog = (
        Path(screens_module.__file__).resolve().parents[2]
        / "data"
        / "maps.json"
    )
    original_open = Path.open

    def open_temporary_catalog(path, *args, **kwargs):
        if path == project_catalog:
            return original_open(temporary_catalog, *args, **kwargs)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_temporary_catalog)

    with pytest.raises(expected_error):
        window.wave_editor_screen.set_placeholder_map("Blood & Steel")


def test_editor_adds_reorders_removes_and_enforces_capacity(qtbot, main_window):
    window = main_window()
    _start_new_recording(qtbot, window, "Blood & Steel")
    editor = window.wave_editor_screen

    _add_zone(qtbot, editor, "Camp")
    _add_zone(qtbot, editor, "Cliff")
    _add_zone(qtbot, editor, "Island")

    assert [entry.zone_id for entry in editor.recording_waves()[0].entries] == [
        "camp", "cliff", "island"
    ]
    assert all(not button.isEnabled() for button in editor.zone_buttons)
    _click(qtbot, editor.zone_buttons[0])
    assert len(editor.recording_waves()[0].entries) == 3

    first_row = editor.entry_rows[0]
    # Reveal the hover-only control before sending a real Qt click under offscreen QPA.
    first_row.down_button.show()
    _click(qtbot, first_row.down_button)

    assert [entry.zone_id for entry in editor.recording_waves()[0].entries] == [
        "cliff", "camp", "island"
    ]

    second_row = editor.entry_rows[1]
    second_row.remove_button.show()
    _click(qtbot, second_row.remove_button)

    assert [entry.zone_id for entry in editor.recording_waves()[0].entries] == [
        "cliff", "island"
    ]
    assert editor.zone_buttons[0].isEnabled()


def test_entry_controls_use_cached_icons_for_enabled_states(qtbot, main_window):
    window = main_window()
    _start_new_recording(qtbot, window, "Blood & Steel")
    editor = window.wave_editor_screen

    first_row = editor.entry_rows[0]
    assert first_row.up_button.icon().cacheKey() == (
        screens_module._ENTRY_UP_DISABLED_ICON.cacheKey()
    )
    assert first_row.remove_button.icon().cacheKey() == (
        screens_module._ENTRY_REMOVE_ICON.cacheKey()
    )

    _add_zone(qtbot, editor, "Camp")
    _add_zone(qtbot, editor, "Cliff")

    assert first_row.down_button.icon().cacheKey() == (
        screens_module._ENTRY_DOWN_ICON.cacheKey()
    )
    assert editor.entry_rows[1].up_button.icon().cacheKey() == (
        screens_module._ENTRY_UP_ICON.cacheKey()
    )


def test_wave_navigation_stays_within_first_and_last_wave(qtbot, main_window):
    window = main_window()
    _start_new_recording(qtbot, window, "Blood & Steel")
    editor = window.wave_editor_screen

    _click(qtbot, editor.previous_button)
    assert editor.wave_selector.currentIndex() == 0

    for _ in range(14):
        _click(qtbot, editor.next_button)
    assert editor.wave_selector.currentIndex() == 14
    assert editor.wave_title_label.text() == "WAVE 15"

    _click(qtbot, editor.next_button)
    assert editor.wave_selector.currentIndex() == 14
    _click(qtbot, editor.previous_button)
    assert editor.wave_selector.currentIndex() == 13


def test_new_recording_is_saved_and_reloaded_from_temporary_storage(
    qtbot, main_window, repository
):
    window = main_window()
    _start_new_recording(qtbot, window, "Blood & Steel")
    _add_zone(qtbot, window.wave_editor_screen, "Camp")

    _click(qtbot, window.wave_editor_screen.save_button)

    saved = repository.load_active()
    assert saved is not None
    assert saved.map_id == "blood-steel"
    assert saved.waves[0].entries == (SpawnEntry("camp", "unknown"),)
    assert window.stack.currentIndex() == MainWindow.HOME
    assert window.home_screen.edit_button.isEnabled()

    _click(qtbot, window.home_screen.edit_button)
    assert window.stack.currentIndex() == MainWindow.WAVE_EDITOR
    assert window.wave_editor_screen.entry_rows[0].entry_label.text() == "CAMP"
    assert window.wave_editor_screen.recording_waves()[0].entries == saved.waves[0].entries


def test_edit_existing_recording_saves_changed_wave_data(qtbot, main_window, repository):
    original = _recording_with_first_wave((SpawnEntry("camp", "unknown"),))
    repository.save_active(original)
    window = main_window()

    _click(qtbot, window.home_screen.edit_button)
    assert window.wave_editor_screen.entry_rows[0].entry_label.text() == "CAMP"
    _add_zone(qtbot, window.wave_editor_screen, "Cliff")
    _click(qtbot, window.wave_editor_screen.save_button)

    saved = repository.load_active()
    assert saved is not None
    assert saved.id == original.id
    assert saved.map_id == original.map_id
    assert [entry.zone_id for entry in saved.waves[0].entries] == ["camp", "cliff"]
    assert window.stack.currentIndex() == MainWindow.HOME


def test_unsaved_back_cancel_discards_editor_changes(qtbot, main_window, repository):
    original = _recording_with_first_wave((SpawnEntry("camp", "unknown"),))
    repository.save_active(original)
    window = main_window()

    _click(qtbot, window.home_screen.edit_button)
    _add_zone(qtbot, window.wave_editor_screen, "Cliff")
    _click_unsaved_dialog_button(qtbot, window, "saveDialogCancel")

    assert window.stack.currentIndex() == MainWindow.HOME
    assert repository.load_active() == original


def test_unsaved_back_save_commits_editor_changes(qtbot, main_window, repository):
    original = _recording_with_first_wave((SpawnEntry("camp", "unknown"),))
    repository.save_active(original)
    window = main_window()

    _click(qtbot, window.home_screen.edit_button)
    _add_zone(qtbot, window.wave_editor_screen, "Cliff")
    _click_unsaved_dialog_button(qtbot, window, "saveDialogSave")

    saved = repository.load_active()
    assert saved is not None
    assert [entry.zone_id for entry in saved.waves[0].entries] == ["camp", "cliff"]
    assert window.stack.currentIndex() == MainWindow.HOME


@pytest.mark.parametrize(("format_index", "output_format"), [(0, "A"), (1, "B"), (2, "C")])
def test_clipboard_uses_selected_format_and_recording_header(
    qtbot, main_window, repository, format_index, output_format
):
    recording = _recording_with_first_wave((
        SpawnEntry("camp", "unknown"),
        SpawnEntry("cliff", "unknown"),
    ))
    repository.save_active(recording)
    window = main_window()

    _click(qtbot, window.home_screen.format_buttons[format_index])
    _click(qtbot, window.home_screen.copy_button)

    expected = (
        f"{window.home_screen.date_label.text()}\n"
        f"{window.home_screen.title_label.text()}\n\n"
        + "\n".join(recording_wave_lines(recording, output_format))
    )
    assert QApplication.clipboard().text() == expected


def test_clipboard_runtime_failure_does_not_escape_gui_handler(
    qtbot, main_window, monkeypatch
):
    window = main_window()
    window.home_screen.set_current_recording(
        _recording_with_first_wave((SpawnEntry("camp", "unknown"),)),
        "Blood & Steel",
    )

    class UnavailableClipboard:
        def setText(self, _text):
            raise RuntimeError("clipboard unavailable")

    monkeypatch.setattr(
        QApplication,
        "clipboard",
        staticmethod(lambda: UnavailableClipboard()),
    )

    window.home_screen._copy_visible_recording()


def test_popout_controls_and_state_follow_recording_and_format(qtbot, main_window, repository):
    original = _recording_with_first_wave((SpawnEntry("camp", "unknown"),))
    repository.save_active(original)
    window = main_window()

    _click(qtbot, window.home_screen.popout_button)
    popout = window._popout_window
    assert popout is not None
    assert popout._recording == original

    _click(qtbot, window.home_screen.format_buttons[1])
    assert popout._output_format == "B"
    assert popout.entry_labels[0][0].text() == "Camp"

    qtbot.mouseMove(popout, QPoint(popout.width() - 10, 15))
    qtbot.waitUntil(popout.controls_widget.isVisible)
    _click(qtbot, popout.show_more_button)
    assert not popout._expanded
    assert popout.wave_row_widgets[7][0].isHidden()

    _click(qtbot, window.home_screen.edit_button)
    _add_zone(qtbot, window.wave_editor_screen, "Cliff")
    _click(qtbot, window.wave_editor_screen.save_button)
    assert popout._recording == repository.load_active()
    assert popout._output_format == "B"

    popout.close()
    qtbot.waitUntil(lambda: window._popout_window is None)
    _click(qtbot, window.home_screen.popout_button)
    assert window._popout_window is not None
    assert window._popout_window._output_format == "B"
    window._popout_window.close()


def test_popout_pin_button_updates_state_with_stubbed_windows_api(
    qtbot, main_window, repository, monkeypatch
):
    class StubFunction:
        argtypes = None
        restype = None

        def __init__(self):
            self.calls = []

        def __call__(self, *args):
            self.calls.append(args)
            return 1

    set_window_pos = StubFunction()

    class StubUser32:
        SetWindowPos = set_window_pos

    monkeypatch.setattr(
        screens_module.ctypes,
        "WinDLL",
        lambda *_args, **_kwargs: StubUser32(),
        raising=False,
    )

    window = main_window()
    _start_new_recording(qtbot, window, "Blood & Steel")
    _click(qtbot, window.wave_editor_screen.save_button)
    _click(qtbot, window.home_screen.popout_button)
    popout = window._popout_window
    assert popout is not None

    qtbot.mouseMove(popout, QPoint(popout.width() - 10, 15))
    qtbot.waitUntil(popout.controls_widget.isVisible)
    _click(qtbot, popout.pin_button)

    assert popout._pinned
    assert popout.pin_button.isChecked()
    assert popout.pin_button.property("pinned") == "yes"
    assert len(set_window_pos.calls) == 1

    popout.close()






def test_zone_variant_popup_adds_selected_catalog_variant(qtbot, main_window):
    window = main_window()
    _start_new_recording(qtbot, window, "The Shores of Vengeance")
    editor = window.wave_editor_screen
    cliff_button = next(button for button in editor.zone_buttons if button.text() == "CLIFF")

    # Offscreen QPA does not reliably deliver the global hover timer; open through the same editor action boundary.
    editor._add_zone(cliff_button.text())
    menu = editor._active_zone_menu
    assert menu is not None and menu.isVisible()

    action = next(action for action in menu.actions() if action.text() == "Hut Cliff")
    qtbot.mouseClick(
        menu,
        Qt.MouseButton.LeftButton,
        pos=menu.actionGeometry(action).center(),
    )

    assert editor.recording_waves()[0].entries == (SpawnEntry("cliff", "hut-cliff"),)


