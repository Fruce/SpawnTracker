"""Main window, recording lifecycle, and stacked scene navigation."""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
)

from ..core.models import Recording, create_recording, utc_timestamp
from ..core.repositories import JsonRecordingRepository, PersistenceError
from .screens import HomeScreen, MapSelectionScreen, PopOutWindow, WaveEditorScreen
from .theme import Metrics


def _catalog_identifier(label: str) -> str:
    """Convert a confirmed display name into a stable JSON catalog key."""
    return re.sub(r"[^a-z0-9]+", "-", label.casefold()).strip("-")


class MainWindow(QMainWindow):
    """Own the app screens and persist active recording edits."""

    HOME = 0
    MAP_SELECTION = 1
    WAVE_EDITOR = 2

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SpawnTracker")

        recordings_path = Path(__file__).resolve().parents[2] / "data" / "recordings.json"
        self.recording_repository = JsonRecordingRepository(recordings_path)
        self._load_error: str | None = None
        try:
            active_recording = self.recording_repository.load_active()
            self.recordings = [active_recording] if active_recording is not None else []
        except PersistenceError as error:
            self.recordings = []
            self._load_error = str(error)
        self._current_recording: Recording | None = None
        self._current_map_name = ""
        self._is_new_recording = False
        self._output_format = "A"
        self._popout_window: PopOutWindow | None = None

        self.stack = QStackedWidget(self)
        self.setCentralWidget(self.stack)

        self.home_screen = HomeScreen()
        self.map_selection_screen = MapSelectionScreen()
        self.wave_editor_screen = WaveEditorScreen()
        self.stack.addWidget(self.home_screen)
        self.stack.addWidget(self.map_selection_screen)
        self.stack.addWidget(self.wave_editor_screen)

        self._home_collapsed_height = max(
            Metrics.WINDOW_HEIGHT,
            Metrics.home_window_height(Metrics.INITIAL_RECORDING_ROWS),
            self.map_selection_screen.sizeHint().height(),
        )
        self._home_collapsed_panel_height = (
            self._home_collapsed_height
            - 2 * Metrics.VERTICAL_PADDING
            - Metrics.HEADER_HEIGHT
            - Metrics.VERTICAL_SECTION_GAP
        )
        self.home_screen.set_panel_height(self._home_collapsed_panel_height)
        self.setFixedSize(Metrics.WINDOW_WIDTH, self._home_collapsed_height)

        self.home_screen.create_new_requested.connect(self.show_map_selection)
        self.home_screen.edit_existing_requested.connect(self.edit_existing_recording)
        self.home_screen.popout_requested.connect(self.open_popout)
        self.home_screen.format_changed.connect(self._change_output_format)
        self.home_screen.expanded_changed.connect(self._resize_for_home_list)
        self.map_selection_screen.back_requested.connect(self.show_home)
        self.map_selection_screen.map_selected.connect(self.begin_new_recording)
        self.wave_editor_screen.back_requested.connect(self.handle_editor_back)
        self.wave_editor_screen.save_requested.connect(self.save_current_recording)

        if self.recordings:
            self._current_recording = self.recordings[-1]
            self._current_map_name = self._map_name_for_id(self._current_recording.map_id)
            self.home_screen.set_current_recording(
                self._current_recording, self._current_map_name
            )
        self.home_screen.edit_button.setEnabled(bool(self.recordings))

        self.show_home()
        QTimer.singleShot(0, self._position_for_expanded_home)
        if self._load_error is not None:
            QTimer.singleShot(0, self._show_load_error)

    def _show_load_error(self) -> None:
        QMessageBox.critical(
            self,
            "Could not load recordings",
            f"The existing recording file was left untouched.\n\n{self._load_error}",
        )

    def _resize_for_home_list(self, expanded: bool) -> None:
        if expanded:
            panel_height = Metrics.list_panel_height(Metrics.TOTAL_RECORDING_ROWS)
            window_height = Metrics.home_window_height(Metrics.TOTAL_RECORDING_ROWS)
        else:
            panel_height = self._home_collapsed_panel_height
            window_height = self._home_collapsed_height
        self.home_screen.set_panel_height(panel_height)
        self.setFixedSize(self.width(), window_height)
        if expanded:
            self._center_window_vertically()

    def _center_window_vertically(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        frame = self.frameGeometry()
        monitor_center_y = screen.availableGeometry().center().y()
        if frame.center().y() <= monitor_center_y:
            return
        target_top = monitor_center_y - frame.height() // 2
        vertical_offset = target_top - frame.top()
        self.move(self.x(), self.y() + vertical_offset)

    def _position_for_expanded_home(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            frame = self.frameGeometry()
            frame_chrome_height = frame.height() - self.height()
            expanded_height = Metrics.home_window_height(Metrics.TOTAL_RECORDING_ROWS)
            expanded_frame_height = expanded_height + frame_chrome_height
            target_top = available.center().y() - expanded_frame_height // 2
            vertical_offset = target_top - frame.top()
            self.move(self.x(), self.y() + vertical_offset)

    def show_home(self) -> None:
        self.setFixedSize(Metrics.WINDOW_WIDTH, self._home_collapsed_height)
        self.stack.setCurrentIndex(self.HOME)

    def show_map_selection(self) -> None:
        if self.recordings:
            answer = QMessageBox.question(
                self,
                "Create New Recording",
                "Creating a new recording will replace the saved recording. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.stack.setCurrentIndex(self.MAP_SELECTION)
        self.setFixedSize(Metrics.WINDOW_WIDTH, self.map_selection_screen.sizeHint().height())

    def begin_new_recording(self, map_name: str) -> None:
        recording = create_recording(
            name=map_name,
            map_id=_catalog_identifier(map_name),
        )
        self._open_recording(recording, map_name, is_new=True)

    def edit_existing_recording(self) -> None:
        recording = self._current_recording
        if recording is None:
            QMessageBox.information(self, "Edit Existing", "There are no saved recordings yet.")
            return

        map_name = self._map_name_for_id(recording.map_id)
        self._open_recording(recording, map_name, is_new=False)

    def _open_recording(
        self, recording: Recording, map_name: str, *, is_new: bool
    ) -> None:
        self._current_recording = recording
        self._current_map_name = map_name
        self._is_new_recording = is_new
        self.wave_editor_screen.set_placeholder_map(map_name)
        self.wave_editor_screen.load_recording(recording)
        self.setFixedSize(Metrics.WINDOW_WIDTH, Metrics.WAVE_EDITOR_WINDOW_HEIGHT)
        self.stack.setCurrentIndex(self.WAVE_EDITOR)

    def save_current_recording(self) -> None:
        recording = self._current_recording
        if recording is None:
            return
        updated = replace(
            recording,
            modified_at=utc_timestamp(),
            waves=self.wave_editor_screen.recording_waves(),
        )
        try:
            self.recording_repository.save_active(updated)
        except PersistenceError as error:
            QMessageBox.critical(self, "Could not save recording", str(error))
            return

        self.recordings = [updated]
        self._current_recording = updated
        self._is_new_recording = False
        self.home_screen.set_current_recording(updated, self._current_map_name)
        if self._popout_window is not None:
            self._popout_window.set_recording(
                updated, self._current_map_name, self._output_format
            )
        self.home_screen.edit_button.setEnabled(True)
        self.wave_editor_screen.load_recording(updated)
        self.show_home()

    def handle_editor_back(self) -> None:
        if not self.wave_editor_screen.has_unsaved_changes():
            self.show_home()
            return

        dialog = QMessageBox(self)
        dialog.setWindowTitle("Unsaved changes")
        dialog.setText("Save your changes before returning to the home page?")
        dialog.setIcon(QMessageBox.Icon.Question)
        save_option = dialog.addButton(QMessageBox.StandardButton.Save)
        dialog.addButton(QMessageBox.StandardButton.Cancel)
        dialog.setDefaultButton(QMessageBox.StandardButton.Save)
        dialog.exec()
        if dialog.clickedButton() is save_option:
            self.save_current_recording()
        else:
            self.show_home()

    def _map_name_for_id(self, map_id: str) -> str:
        for name in self.map_selection_screen.map_names:
            if _catalog_identifier(name) == map_id:
                return name
        return map_id.replace("-", " ").title()

    def open_popout(self) -> None:
        if self._current_recording is None:
            QMessageBox.information(self, "Pop-out", "There is no saved recording yet.")
            return
        if self._popout_window is not None:
            self._popout_window.set_recording(
                self._current_recording, self._current_map_name, self._output_format
            )
            self._popout_window.show()
            self._popout_window.raise_()
            self._popout_window.activateWindow()
            return
        self._popout_window = PopOutWindow()
        self._popout_window.closed.connect(self._popout_closed)
        self._popout_window.set_recording(
            self._current_recording, self._current_map_name, self._output_format
        )
        self._popout_window.show()

    def _popout_closed(self) -> None:
        self._popout_window = None

    def _change_output_format(self, output_format: str) -> None:
        self._output_format = output_format.upper()
        if self._popout_window is not None:
            self._popout_window.set_output_format(self._output_format)
