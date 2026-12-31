"""Shared UI sizing and theme values for the application."""

from __future__ import annotations

from pathlib import Path


class Metrics:
    # Fixed client-area width from the screenshot; Home height fits its content.
    WINDOW_WIDTH = 430
    WINDOW_HEIGHT = 327
    WAVE_EDITOR_WINDOW_HEIGHT = 381
    OUTER_PADDING = 4
    PANEL_GAP = 4
    VERTICAL_PADDING = 2
    VERTICAL_SECTION_GAP = 2
    ROW_GAP = 4
    ROW_HEIGHT = 36
    MAP_ROW_CONTENT_HEIGHT = 34
    MAP_ROW_GAP = 8
    SELECTED_ROW_HEIGHT = 52
    SHOW_MORE_HEIGHT = 24
    HEADER_SEPARATOR_HEIGHT = 24
    BUTTON_HEIGHT = 28
    ICON_SIZE = 16
    LIST_ACTION_BUTTON_SIZE = 28
    LIST_ACTION_CONTENT_SIZE = 22
    LIST_ACTION_ICON_SIZE = 16
    HEADER_HEIGHT = 36
    EDITOR_HEADER_HEIGHT = 44
    EDITOR_HEADER_BUTTON_HEIGHT = 42
    EDITOR_HEADER_FONT_SIZE = 16
    MAP_HEADING_HEIGHT = 44
    FOOTER_HEIGHT = 40
    PANEL_RADIUS = 6
    BORDER_WIDTH = 1
    RIGHT_COLUMN_WIDTH = 120
    BODY_FONT_SIZE = 13
    SECONDARY_FONT_SIZE = 12
    MAP_FONT_SIZE = 14
    INITIAL_RECORDING_ROWS = 7
    TOTAL_RECORDING_ROWS = 15

    @classmethod
    def list_panel_height(cls, row_count: int) -> int:
        return (
            2 * cls.BORDER_WIDTH
            + row_count * cls.ROW_HEIGHT
            + max(0, row_count - 1) * cls.ROW_GAP
            + cls.ROW_GAP
            + cls.LIST_ACTION_BUTTON_SIZE
        )

    @classmethod
    def home_window_height(cls, row_count: int) -> int:
        return (
            2 * cls.VERTICAL_PADDING
            + cls.HEADER_HEIGHT
            + cls.VERTICAL_SECTION_GAP
            + cls.list_panel_height(row_count)
        )


COLORS = {
    "WINDOW": "#080b0f",
    "PANEL": "#0d1117",
    "CARD": "#131920",
    "BORDER": "#222b36",
    "DIVIDER": "#3b4c60",
    "TEXT": "#d7dce2",
    "MUTED": "#728496",
    "SELECTED": "#1f2833",
    "HOVER": "#18212b",
    "HOVER_LIGHT": "#293544",
    "GOLD": "#d4af5f",
    "GOLD_HOVER": "#f0c75e",
}


def load_stylesheet(path: str | Path) -> str:
    """Load the QSS file and expand the shared palette and dimension tokens."""
    stylesheet = Path(path).read_text(encoding="utf-8")
    tokens = {f"@{name}@": value for name, value in COLORS.items()}
    metrics = {
        "OUTER_PADDING": Metrics.OUTER_PADDING,
        "PANEL_GAP": Metrics.PANEL_GAP,
        "ROW_GAP": Metrics.ROW_GAP,
        "ROW_HEIGHT": Metrics.ROW_HEIGHT,
        "MAP_ROW_CONTENT_HEIGHT": Metrics.MAP_ROW_CONTENT_HEIGHT,
        "SELECTED_ROW_HEIGHT": Metrics.SELECTED_ROW_HEIGHT,
        "SHOW_MORE_HEIGHT": Metrics.SHOW_MORE_HEIGHT,
        "HEADER_SEPARATOR_HEIGHT": Metrics.HEADER_SEPARATOR_HEIGHT,
        "BUTTON_HEIGHT": Metrics.BUTTON_HEIGHT,
        "ICON_SIZE": Metrics.ICON_SIZE,
        "LIST_ACTION_BUTTON_SIZE": Metrics.LIST_ACTION_BUTTON_SIZE,
        "LIST_ACTION_CONTENT_SIZE": Metrics.LIST_ACTION_CONTENT_SIZE,
        "LIST_ACTION_ICON_SIZE": Metrics.LIST_ACTION_ICON_SIZE,
        "HEADER_HEIGHT": Metrics.HEADER_HEIGHT,
        "EDITOR_HEADER_HEIGHT": Metrics.EDITOR_HEADER_HEIGHT,
        "EDITOR_HEADER_BUTTON_HEIGHT": Metrics.EDITOR_HEADER_BUTTON_HEIGHT,
        "EDITOR_HEADER_FONT_SIZE": Metrics.EDITOR_HEADER_FONT_SIZE,
        "MAP_HEADING_HEIGHT": Metrics.MAP_HEADING_HEIGHT,
        "FOOTER_HEIGHT": Metrics.FOOTER_HEIGHT,
        "PANEL_RADIUS": Metrics.PANEL_RADIUS,
        "BORDER_WIDTH": Metrics.BORDER_WIDTH,
        "RIGHT_COLUMN_WIDTH": Metrics.RIGHT_COLUMN_WIDTH,
        "BODY_FONT_SIZE": Metrics.BODY_FONT_SIZE,
        "SECONDARY_FONT_SIZE": Metrics.SECONDARY_FONT_SIZE,
        "MAP_FONT_SIZE": Metrics.MAP_FONT_SIZE,
    }
    tokens.update({f"@{name}@": f"{value}px" for name, value in metrics.items()})
    for token, value in tokens.items():
        stylesheet = stylesheet.replace(token, value)
    return stylesheet
