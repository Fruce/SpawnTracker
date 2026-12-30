"""Tests for shared output formatting and the pop-out window."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.core.models import SpawnEntry, Wave, create_recording
from src.core.output import recording_wave_lines
from src.ui.screens import HomeScreen, PopOutWindow


class OutputFormatTests(unittest.TestCase):
    def setUp(self) -> None:
        recording = create_recording("Run", "map-id")
        first_wave = Wave((SpawnEntry("cliff", "unknown"), SpawnEntry("boat", "unknown")))
        self.recording = type(recording)(
            recording.id,
            recording.name,
            recording.map_id,
            recording.created_at,
            recording.modified_at,
            (first_wave,) + recording.waves[1:],
        )

    def test_format_a_uses_numbered_dot_and_middle_dot(self) -> None:
        lines = recording_wave_lines(self.recording, "A")
        self.assertEqual(lines[0], "1. Cliff · Boat")
        self.assertEqual(lines[14], "15. ---")

    def test_format_b_uses_wave_label_and_commas(self) -> None:
        lines = recording_wave_lines(self.recording, "B")
        self.assertEqual(lines[0], "Wave 1: Cliff, Boat")

    def test_format_c_uses_em_dash_and_slashes(self) -> None:
        lines = recording_wave_lines(self.recording, "C")
        self.assertEqual(lines[0], "1 — Cliff / Boat")


class HomeScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_initializes_all_recording_rows_and_actions(self) -> None:
        home = HomeScreen()
        self.assertEqual(len(home.recording_rows), 15)
        self.assertIsNotNone(home.show_more_button)
        self.assertIsNotNone(home.copy_button)
        self.assertIsNotNone(home.popout_button)


class PopOutWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        recording = create_recording("Run", "map-id")
        first_wave = Wave((SpawnEntry("cliff", "unknown"),))
        self.recording = type(recording)(
            recording.id,
            recording.name,
            recording.map_id,
            recording.created_at,
            recording.modified_at,
            (first_wave,) + recording.waves[1:],
        )

    def test_open_state_format_show_more_and_pin(self) -> None:
        window = PopOutWindow()
        window.set_recording(self.recording, "The Shores of Vengeance", "A")

        self.assertFalse(hasattr(window, "title_label"))
        self.assertFalse(hasattr(window, "copy_button"))

        self.assertFalse(window._expanded)
        self.assertTrue(window.wave_labels[0].isHidden() is False)
        self.assertTrue(window.wave_row_widgets[7].isHidden())

        window.set_output_format("B")
        self.assertEqual(window.wave_labels[0].text(), "Wave 1: Cliff")

        window._toggle_show_more()
        self.assertTrue(window._expanded)
        self.assertFalse(window.wave_row_widgets[14].isHidden())

        window._toggle_pinned()
        self.assertTrue(window._pinned)
        self.assertTrue(window.pin_button.isChecked())
        self.assertTrue(bool(window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))

        window._toggle_pinned()
        self.assertFalse(window._pinned)

        window.close()

    def test_first_row_contains_pin_and_show_more(self) -> None:
        window = PopOutWindow()
        window.set_recording(self.recording, "The Shores of Vengeance", "A")

        first_row_layout = window.wave_row_widgets[0].layout()
        self.assertIsNotNone(first_row_layout)
        widgets = [first_row_layout.itemAt(index).widget() for index in range(first_row_layout.count())]

        self.assertIn(window.pin_button, widgets)
        self.assertIn(window.show_more_button, widgets)
        window.close()


if __name__ == "__main__":
    unittest.main()
