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
        first_wave = Wave((
            SpawnEntry("cliff", "unknown"),
            SpawnEntry("boat", "unknown"),
        ))
        self.recording = type(recording)(
            recording.id,
            recording.name,
            recording.map_id,
            recording.created_at,
            recording.modified_at,
            (first_wave,) + recording.waves[1:],
        )

    def test_format_a_uses_numbered_dot_and_bullet(self) -> None:
        lines = recording_wave_lines(self.recording, "A")
        self.assertEqual(lines[0], "1. Cliff • Boat")
        self.assertEqual(lines[14], "15. —")

    def test_format_b_uses_numbered_dot_and_vertical_bar(self) -> None:
        lines = recording_wave_lines(self.recording, "B")
        self.assertEqual(lines[0], "1. Cliff | Boat")

    def test_format_c_uses_numbered_dot_and_slashes(self) -> None:
        lines = recording_wave_lines(self.recording, "C")
        self.assertEqual(lines[0], "1. Cliff / Boat")

    def test_invalid_format_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            recording_wave_lines(self.recording, "D")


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

        self.assertTrue(window._expanded)
        self.assertFalse(window.wave_row_widgets[0][0].isHidden())

        window._toggle_show_more()
        self.assertFalse(window._expanded)
        self.assertTrue(window.wave_row_widgets[7][0].isHidden())

        window._toggle_show_more()
        self.assertTrue(window._expanded)
        self.assertFalse(window.wave_row_widgets[14][0].isHidden())

        window.set_output_format("B")
        self.assertEqual(window.entry_labels[0][0].text(), "Cliff")

        window.close()

    def test_first_row_contains_pin_and_show_more_controls(self) -> None:
        window = PopOutWindow()
        self.assertIs(window.pin_button.parentWidget(), window.controls_widget)
        self.assertIs(window.show_more_button.parentWidget(), window.controls_widget)
        window.close()


if __name__ == "__main__":
    unittest.main()
