"""Reference-guided, compact placeholder screens for SpawnTracker."""

from __future__ import annotations

import ctypes
import json
import re
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDate, QEvent, QObject, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QIcon, QMouseEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGraphicsBlurEffect,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QMenu,
    QSizePolicy,
    QToolButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QApplication,
    QStackedLayout,
)

from ..core.models import Recording, SpawnEntry, Wave
from ..core.output import recording_wave_lines, zone_display_name
from .theme import Metrics


_ICON_DIR = Path(__file__).resolve().parents[1] / "assets" / "icons"
_ENTRY_UP_ICON = QIcon(str(_ICON_DIR / "triangle-up.svg"))
_ENTRY_UP_DISABLED_ICON = QIcon(str(_ICON_DIR / "triangle-up-disabled.svg"))
_ENTRY_DOWN_ICON = QIcon(str(_ICON_DIR / "triangle-down.svg"))
_ENTRY_DOWN_DISABLED_ICON = QIcon(str(_ICON_DIR / "triangle-down-disabled.svg"))
_ENTRY_REMOVE_ICON = QIcon(str(_ICON_DIR / "x.svg"))
_ENTRY_REMOVE_HOVER_ICON = QIcon(str(_ICON_DIR / "x-hover.svg"))


def _catalog_identifier(label: str) -> str:
    """Turn a confirmed display label into a stable lowercase catalog key."""
    return re.sub(r"[^a-z0-9]+", "-", label.casefold()).strip("-")


class _CenteredButtonTooltip(QObject):
    """Show compact button tips quickly, centered directly above the control."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._target: QWidget | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(120)
        self._timer.timeout.connect(self._show)

        self._popup = QFrame(None, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self._popup.setObjectName("hoverTooltip")
        self._popup.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        layout = QHBoxLayout(self._popup)
        layout.setContentsMargins(0, 0, 0, 0)
        self._label = QLabel(self._popup)
        self._label.setObjectName("hoverTooltipLabel")
        layout.addWidget(self._label)

    def watch(self, button: QWidget, text: str) -> None:
        button.setProperty("hoverTooltipText", text)
        button.setToolTip("")
        button.installEventFilter(self)

    def eventFilter(self, watched: QObject, event) -> bool:  # noqa: N802 - Qt override
        if event.type() == QEvent.Type.Enter:
            self._target = watched if isinstance(watched, QWidget) else None
            self._timer.start()
        elif event.type() in (QEvent.Type.Leave, QEvent.Type.MouseButtonPress):
            self._timer.stop()
            self._popup.hide()
            self._target = None
        return False

    def _show(self) -> None:
        button = self._target
        if button is None or not button.underMouse():
            return
        self._label.setText(str(button.property("hoverTooltipText") or ""))
        self._popup.adjustSize()
        center = button.mapToGlobal(QPoint(button.width() // 2, 0))
        x = center.x() - self._popup.width() // 2
        y = center.y() - self._popup.height() - 5
        screen = QApplication.screenAt(center)
        if screen is not None:
            bounds = screen.availableGeometry()
            x = max(bounds.left(), min(x, bounds.right() - self._popup.width()))
            y = max(bounds.top(), y)
        self._popup.move(x, y)
        self._popup.show()


class _GoldHoverMapButton(QPushButton):
    """Map choice with a text-only gold hover treatment."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.setAccessibleName(text)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Metrics.OUTER_PADDING, 0, Metrics.OUTER_PADDING, 0)
        layout.setSpacing(0)
        name = QLabel(text)
        name.setObjectName("mapName")
        name.setProperty("mapHover", "no")
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hover_labels = (name,)
        self.name_label = name
        self._top_rule = QFrame(self)
        self._top_rule.setObjectName("mapHoverRule")
        self._top_rule.hide()
        self._bottom_rule = QFrame(self)
        self._bottom_rule.setObjectName("mapHoverRule")
        self._bottom_rule.hide()
        layout.addStretch(1)
        layout.addWidget(name)
        layout.addStretch(1)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(4)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(240, 199, 94, 135))
        shadow.setEnabled(False)
        self.setGraphicsEffect(shadow)

    def set_label_text(self, text: str) -> None:
        self.name_label.setText(text)
        self.setAccessibleName(text)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._set_hover_text(True)
        effect = self.graphicsEffect()
        if effect is not None:
            effect.setEnabled(True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._set_hover_text(False)
        effect = self.graphicsEffect()
        if effect is not None:
            effect.setEnabled(False)
        super().leaveEvent(event)

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self._position_hover_rules()

    def _position_hover_rules(self) -> None:
        rule_width = int(self.width() * 0.95)
        rule_left = (self.width() - rule_width) // 2
        self._top_rule.setGeometry(
            rule_left, 0, rule_width, Metrics.BORDER_WIDTH
        )
        self._bottom_rule.setGeometry(
            rule_left, self.height() - Metrics.BORDER_WIDTH,
            rule_width, Metrics.BORDER_WIDTH
        )

    def _set_hover_text(self, hovered: bool) -> None:
        self._top_rule.setVisible(hovered)
        self._bottom_rule.setVisible(hovered)
        for label in self._hover_labels:
            label.setProperty("mapHover", "yes" if hovered else "no")
            label.style().unpolish(label)
            label.style().polish(label)
            label.update()


class _EntryRow(QFrame):
    """Entry row that reveals its reorder and remove controls on hover."""

    def __init__(self) -> None:
        super().__init__()
        self._hover_controls: list[QPushButton] = []
        self._has_entry = False

    def set_has_entry(self, has_entry: bool) -> None:
        self._has_entry = has_entry
        self.setProperty("hasEntry", has_entry)
        self.style().unpolish(self)
        self.style().polish(self)
        self._update_controls()

    def add_hover_control(self, control: QPushButton) -> None:
        policy = control.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        control.setSizePolicy(policy)
        control.setVisible(False)
        self._hover_controls.append(control)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().enterEvent(event)
        self._update_controls()

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().leaveEvent(event)
        QTimer.singleShot(15, self._update_controls)

    def _update_controls(self) -> None:
        cursor_in_row = self.rect().contains(self.mapFromGlobal(QCursor.pos()))
        for control in self._hover_controls:
            control.setVisible(cursor_in_row and self._has_entry)


class _HoverIconButton(QPushButton):
    """Swap only the icon color while the delete button is hovered."""

    def __init__(self) -> None:
        super().__init__()
        self.setIcon(_ENTRY_REMOVE_ICON)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.setIcon(_ENTRY_REMOVE_HOVER_ICON)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.setIcon(_ENTRY_REMOVE_ICON)
        super().leaveEvent(event)


def _separator(vertical: bool = False, accent: bool = False) -> QFrame:
    line = QFrame()
    line.setObjectName("accentSeparator" if accent else "separator")
    line.setFrameShape(QFrame.Shape.NoFrame)
    if vertical:
        line.setFixedSize(Metrics.BORDER_WIDTH, Metrics.HEADER_SEPARATOR_HEIGHT)
    else:
        line.setFixedHeight(1)
    return line



class PopOutWindow(QWidget):
    """Compact independently movable recording view."""

    closed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SpawnTracker Pop-out")
        self.setWindowFlag(Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

        self.setMinimumSize(170, 44)
        self.resize(360, 580)

        self._recording: Recording | None = None
        self._map_name = ""
        self._output_format = "A"
        self._expanded = True
        self._pinned = False

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(2)

        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"

        # Pin button.
        # Floating controls.
        self.controls_widget = QWidget(self)
        self.controls_widget.setStyleSheet("background: transparent;")

        controls_layout = QHBoxLayout(self.controls_widget)
        controls_layout.setContentsMargins(2, 2, 2, 2)
        controls_layout.setSpacing(7)

        button_style = """
            QToolButton {
                background-color: #151d26;
                border: 1px solid #75613e;
                border-radius: 7px;
                padding: 0px;
            }

            QToolButton:hover {
                background-color: #293440;
                border: 1px solid #f5c26b;
            }

            QToolButton:pressed {
                background-color: #3a3020;
                border: 1px solid #f5c26b;
            }

            QToolButton[pinned="yes"] {
                background-color: #3a3020;
                border: 1px solid #f5c26b;
            }
        """

        # Pin button.
        self.pin_button = QToolButton(self.controls_widget)
        self.pin_button.setObjectName("pinButton")
        self.pin_button.setStyleSheet(button_style)
        self.pin_button.setCheckable(True)
        self.pin_button.setIcon(QIcon(str(icon_dir / "pin.svg")))
        self.pin_button.setIconSize(QSize(17, 17))
        self.pin_button.setFixedSize(30, 30)
        self.pin_button.setAccessibleName("Pin window")
        self.pin_button.setToolTip("Pin window")
        self.pin_button.clicked.connect(self._toggle_pinned)

        # Collapse / expand button.
        self.show_more_button = QToolButton(self.controls_widget)
        self.show_more_button.setObjectName("popOutActionButton")
        self.show_more_button.setStyleSheet(button_style)
        self.show_more_button.setIcon(
            QIcon(str(icon_dir / "chevrons-up.svg"))
        )
        self.show_more_button.setIconSize(QSize(17, 17))
        self.show_more_button.setFixedSize(30, 30)
        self.show_more_button.setAccessibleName("Show less")
        self.show_more_button.setToolTip("Show less")
        self.show_more_button.clicked.connect(self._toggle_show_more)

        controls_layout.addWidget(self.pin_button)
        controls_layout.addWidget(self.show_more_button)

        self.controls_widget.hide()

        # Shared grid for all 15 waves.
        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(0)
        self.grid.setVerticalSpacing(2)

        self.wave_labels: list[QLabel] = []
        self.wave_row_widgets: list[list[QLabel]] = []
        self.separator_labels: list[QLabel] = []

        self._build_rows(icon_dir)
        root.addLayout(self.grid, 1)

        self._update_column_widths()

        # Hover and click detection is limited to this pop-out
        self._controls_dismissed = False

        self.installEventFilter(self)

        for widget in self.findChildren(QWidget):
            widget.installEventFilter(self)

    def _build_rows(self, icon_dir: Path) -> None:
        """Build all waves using shared, aligned entry columns."""
        self.wave_labels.clear()
        self.wave_row_widgets.clear()

        for index in range(15):
            number = index + 1
            is_boss_wave = number in {3, 6, 9, 12, 15}
            shade = (
                "#1e1d1a"
                if is_boss_wave
                else "#111820" if index % 2 == 0 else "#0e131a"
            )

            cells: list[QLabel] = []

            # Wave number.
            number_label = QLabel(f"{number}.")
            number_label.setAlignment(
                Qt.AlignmentFlag.AlignRight
                | Qt.AlignmentFlag.AlignVCenter
            )
            self.grid.addWidget(number_label, index, 0)
            cells.append(number_label)

            # Three entries with fixed separator columns.
            for column in range(3):
                if column:
                    separator = QLabel("•")
                    separator.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.grid.addWidget(
                        separator, index, column * 2
                    )
                    self.separator_labels.append(separator)
                    cells.append(separator)

                entry = QLabel("—")
                entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
                entry.setMinimumWidth(0)
                entry.setWordWrap(True)

                font = entry.font()
                font.setPointSize(font.pointSize() + 1)
                entry.setFont(font)

                self.grid.addWidget(
                    entry, index, column * 2 + 1
                )
                cells.append(entry)

            # Alternating subtle row backgrounds.
            for cell in cells:
                cell.setMinimumHeight(30)
                cell.setStyleSheet(
                    f"background-color: {shade};"
                    + ("color: #f5c26b;" if is_boss_wave else "")
                    + "padding: 2px 5px;"
                )

            self.wave_labels.append(cells[2])
            self.wave_row_widgets.append(cells)

        # References to the three entry labels in every wave.
        self.entry_labels = [
            [
                self.grid.itemAtPosition(row, col).widget()
                for col in (1, 3, 5)
            ]
            for row in range(15)
        ]

    def _update_column_widths(self) -> None:
        """Keep columns aligned while allowing natural word wrapping."""
        for column, grid_column in enumerate((1, 3, 5)):
            minimum_width = 0

            for row in self.entry_labels:
                label = row[column]
                metrics = QFontMetrics(label.font())

                for word in label.text().split():
                    minimum_width = max(
                        minimum_width,
                        metrics.horizontalAdvance(word) + 14,
                    )

            self.grid.setColumnMinimumWidth(
                grid_column,
                max(35, minimum_width),
            )

        self.grid.setColumnMinimumWidth(0, 28)
        self.grid.setColumnMinimumWidth(2, 20)
        self.grid.setColumnMinimumWidth(4, 20)

        for column in (1, 3, 5):
            self.grid.setColumnStretch(column, 1)

        self.grid.activate()

    def set_recording(
        self,
        recording: Recording | None,
        map_name: str,
        output_format: str,
    ) -> None:
        self._recording = recording
        self._map_name = map_name
        self._output_format = output_format.upper()
        self._render_recording()

    def set_output_format(self, output_format: str) -> None:
        self._output_format = output_format.upper()
        self._render_recording()

    def _render_recording(self) -> None:
        separators = {
            "A": "•",
            "B": "|",
            "C": "/",
        }
        separator = separators.get(self._output_format, "•")

        for label in self.separator_labels:
            label.setText(separator)

        for wave_index, row in enumerate(self.entry_labels):
            entries = (
                self._recording.waves[wave_index].entries
                if self._recording is not None
                and wave_index < len(self._recording.waves)
                else ()
            )

            for column, label in enumerate(row):
                if column < len(entries):
                    entry = entries[column]
                    zone = zone_display_name(entry.zone_id)

                    # Format B deliberately excludes all subzones.
                    if self._output_format == "B":
                        text = zone

                    elif entry.spawn_variant_id.casefold() == "unknown":
                        text = zone

                    else:
                        variant = entry.spawn_variant_id.replace(
                            "-", " "
                        ).title()

                        variant = re.sub(
                            rf"\b{re.escape(zone)}\b",
                            "",
                            variant,
                            flags=re.IGNORECASE,
                        )
                        variant = " ".join(variant.split())

                        text = (
                            f"{zone} ({variant})"
                            if variant else zone
                        )
                else:
                    text = "—"

                label.setText(text)
                label.setToolTip(
                    f"Wave {wave_index + 1}: {text}"
                )

        self._update_column_widths()

    def _toggle_pinned(self) -> None:
        self._pinned = not self._pinned

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_window_pos = user32.SetWindowPos

        set_window_pos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        ]
        set_window_pos.restype = wintypes.BOOL

        HWND_TOPMOST = wintypes.HWND(-1)
        HWND_NOTOPMOST = wintypes.HWND(-2)

        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOACTIVATE = 0x0010

        hwnd = wintypes.HWND(int(self.winId()))

        result = set_window_pos(
            hwnd,
            HWND_TOPMOST if self._pinned else HWND_NOTOPMOST,
            0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )

        if not result:
            self._pinned = not self._pinned
            return

        self.pin_button.setChecked(self._pinned)
        self.pin_button.setProperty(
            "pinned", "yes" if self._pinned else "no"
        )
        self.pin_button.style().unpolish(self.pin_button)
        self.pin_button.style().polish(self.pin_button)

        text = "Unpin window" if self._pinned else "Pin window"
        self.pin_button.setToolTip(text)
        self.pin_button.setAccessibleName(text)

    def _toggle_show_more(self) -> None:
        self._expanded = not self._expanded
        current_width = self.width()

        for cells in self.wave_row_widgets:
            for cell in cells:
                cell.setVisible(self._expanded)

        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"

        if self._expanded:
            icon_name = "chevrons-up.svg"
            text = "Show less"
            height = 580
        else:
            icon_name = "chevrons-down.svg"
            text = "Show more"
            height = 44

        self.show_more_button.setIcon(
            QIcon(str(icon_dir / icon_name))
        )
        self.show_more_button.setToolTip(text)
        self.show_more_button.setAccessibleName(text)

        # Change height only; preserve the current width.
        self.resize(current_width, height)

    def eventFilter(self, watched, event) -> bool:
        event_type = event.type()

        if watched is self and event_type == QEvent.Type.Enter:
            self._controls_dismissed = False
            self.controls_widget.show()

        elif watched is self and event_type == QEvent.Type.Leave:
            QTimer.singleShot(0, self._update_hover_controls)

        elif event_type == QEvent.Type.MouseButtonRelease:
            # Clicking either toolbar button must not dismiss it.
            if watched in (self.pin_button, self.show_more_button):
                return super().eventFilter(watched, event)

            self._controls_dismissed = True
            QTimer.singleShot(0, self.controls_widget.hide)

        return super().eventFilter(watched, event)


    def _update_hover_controls(self) -> None:
        if (
            not self.frameGeometry().contains(QCursor.pos())
            or self._controls_dismissed
        ):
            self.controls_widget.hide()

    def closeEvent(self, event) -> None:
        self.closed.emit()
        super().closeEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)

        toolbar_width = 2 + 30 + 7 + 30 + 2
        toolbar_height = 38

        self.controls_widget.setGeometry(
            self.width() - toolbar_width - 8,
            6,
            toolbar_width,
            toolbar_height,
        )

        self.controls_widget.raise_()

class HomeScreen(QWidget):
    """Compact homepage with selected-row actions and a fixed action column."""

    create_new_requested = Signal()
    edit_existing_requested = Signal()
    popout_requested = Signal()
    format_changed = Signal(str)
    expanded_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.expanded = False
        self._output_format = "A"
        self._current_recording: Recording | None = None
        self._current_map_name = ""
        root = QVBoxLayout(self)
        root.setContentsMargins(Metrics.OUTER_PADDING, Metrics.VERTICAL_PADDING,
                                Metrics.OUTER_PADDING, Metrics.VERTICAL_PADDING)
        root.setSpacing(Metrics.VERTICAL_SECTION_GAP)

        header_panel = QFrame()
        header_panel.setObjectName("homeHeader")
        header = QHBoxLayout(header_panel)
        header.setContentsMargins(Metrics.OUTER_PADDING, 0, 0, 0)
        header.setSpacing(Metrics.ROW_GAP)
        self.date_label = QLabel(QDate.currentDate().toString("dd.MM.yy"))
        self.date_label.setObjectName("homeDate")
        self.date_label.setContentsMargins(0, 0, Metrics.ROW_GAP, 0)
        self.title_label = QLabel("MAP NAME")
        self.title_label.setObjectName("homeTitle")
        header.addWidget(self.date_label)
        header.addWidget(_separator(vertical=True, accent=True))
        header.addWidget(self.title_label, 1, Qt.AlignmentFlag.AlignCenter)
        format_label = QLabel("FORMAT")
        format_label.setObjectName("mutedLabel")
        format_label.setContentsMargins(Metrics.ROW_GAP, 0, 0, 0)
        header.addWidget(_separator(vertical=True))
        header.addWidget(format_label)
        header.addWidget(_separator(vertical=True))

        self.format_group = QButtonGroup(self)
        self.format_group.setExclusive(True)
        self.format_buttons: list[QPushButton] = []
        segment = QFrame()
        segment.setObjectName("formatSegment")
        segment.setFixedWidth(Metrics.RIGHT_COLUMN_WIDTH)
        segment_layout = QHBoxLayout(segment)
        segment_layout.setContentsMargins(Metrics.BORDER_WIDTH, Metrics.BORDER_WIDTH,
                                          Metrics.BORDER_WIDTH, Metrics.BORDER_WIDTH)
        segment_layout.setSpacing(0)
        for index, name in enumerate(("A", "B", "C")):
            button = QPushButton(name)
            button.setObjectName("formatTab")
            button.setCheckable(True)
            button.setFixedHeight(Metrics.BUTTON_HEIGHT)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.format_group.addButton(button)
            self.format_buttons.append(button)
            segment_layout.addWidget(button, 1)
            if index < 2:
                segment_layout.addWidget(_separator(vertical=True))
        self.format_buttons[0].setChecked(True)
        for button in self.format_buttons:
            button.clicked.connect(
                lambda checked=False, name=button.text(): self._set_output_format(name)
            )
        header.addWidget(segment)
        header_panel.setFixedHeight(Metrics.HEADER_HEIGHT)
        root.addWidget(header_panel)

        content = QHBoxLayout()
        content.setSpacing(Metrics.PANEL_GAP)

        self.recordings_panel = QFrame()
        self.recordings_panel.setObjectName("homePanel")
        recordings = QGridLayout(self.recordings_panel)
        recordings.setContentsMargins(Metrics.OUTER_PADDING, 0, 0, 0)
        recordings.setSpacing(0)
        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        self._button_tooltip = _CenteredButtonTooltip(self)

        self.recording_rows: list[QFrame] = []
        self.wave_detail_labels: list[QLabel] = []
        scroll = QScrollArea()
        scroll.setObjectName("recordingScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        row_container = QWidget()
        row_container.setObjectName("recordingRows")
        row_layout = QVBoxLayout(row_container)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(Metrics.ROW_GAP)
        for number in range(1, Metrics.TOTAL_RECORDING_ROWS + 1):
            row = self._recording_row(number, icon_dir, with_actions=(number == 1))
            row_layout.addWidget(row)
            row.setVisible(number <= Metrics.INITIAL_RECORDING_ROWS)            
            self.recording_rows.append(row)
        scroll.setWidget(row_container)
        recordings.addWidget(scroll, 0, 0)
        self.show_more_button = self._icon_button(
            icon_dir / "chevron-down.svg", "Show more"
        )
        self.show_more_button.clicked.connect(self._toggle_show_more)
        self.show_more_button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._button_tooltip.watch(
            self.show_more_button, self.show_more_button.accessibleName()
        )
        recordings.addWidget(
            self.show_more_button,
            0,
            0,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
        )
        self.show_more_button.raise_()


        self.recordings_panel.setFixedHeight(
            Metrics.list_panel_height(Metrics.INITIAL_RECORDING_ROWS)
        )
        content.addWidget(self.recordings_panel, 1, Qt.AlignmentFlag.AlignTop)

        self.actions_panel = QFrame()
        self.actions_panel.setObjectName("actionsPanel")
        self.actions_panel.setFixedWidth(Metrics.RIGHT_COLUMN_WIDTH)
        self.actions_panel.setFixedHeight(
            Metrics.list_panel_height(Metrics.INITIAL_RECORDING_ROWS)
        )
        action_layout = QVBoxLayout(self.actions_panel)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(0)
        self.create_button = QPushButton()
        self.create_button.setObjectName("actionTile")
        self.create_button.setText("NEW")
        self.create_button.setIcon(QIcon(str(icon_dir / "plus-gold.svg")))
        self.create_button.setIconSize(QSize(Metrics.ICON_SIZE, Metrics.ICON_SIZE))
        self.create_button.setAccessibleName("Create New")
        self.create_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.edit_button = QPushButton()
        self.edit_button.setObjectName("actionTile")
        self.edit_button.setText("EDIT")
        self.edit_button.setIcon(QIcon(str(icon_dir / "edit-gold.svg")))
        self.edit_button.setIconSize(QSize(Metrics.ICON_SIZE, Metrics.ICON_SIZE))
        self.edit_button.setAccessibleName("Edit Existing")
        self.edit_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.create_button.clicked.connect(self.create_new_requested.emit)
        self.edit_button.clicked.connect(self.edit_existing_requested.emit)
        action_layout.addWidget(self.create_button, 1)
        action_layout.addWidget(_separator())
        action_layout.addWidget(self.edit_button, 1)
        content.addWidget(self.actions_panel)
        root.addLayout(content, 1)

    def set_panel_height(self, height: int) -> None:
        """Keep the recordings and action columns aligned to the window height."""
        self.recordings_panel.setFixedHeight(height)
        self.actions_panel.setFixedHeight(height)

    
    def _recording_row(self, number: int, icon_dir: Path, with_actions: bool = False) -> QFrame:
        """Build one numbered recording row with row-1 actions."""
        card = QFrame()
        card.setObjectName("recordingRow")
        card.setFixedHeight(Metrics.ROW_HEIGHT)

        is_boss_wave = number in {3, 6, 9, 12, 15}
        row_shade = (
            "#1e1d1a"
            if is_boss_wave
            else "#111820" if number % 2 == 1 else "#0e131a"
        )
        card.setStyleSheet(
            f"QFrame#recordingRow {{ background-color: {row_shade}; }}"
        )

        # Layered layout: title, number and actions share the full row.
        stack = QStackedLayout(card)
        stack.setContentsMargins(Metrics.ROW_GAP, 0, 0, Metrics.ROW_GAP)
        stack.setStackingMode(QStackedLayout.StackingMode.StackAll)

        line_content = QWidget()
        line_content.setObjectName("rowContent")

        line_layout = QGridLayout(line_content)
        line_layout.setContentsMargins(0, 0, 0, 0)
        line_layout.setSpacing(0)

        title = QLabel("—")
        title.setObjectName("recordingTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setMinimumWidth(0)
        title.setSizePolicy(
            QSizePolicy.Policy.Ignored,
            QSizePolicy.Policy.Preferred,
        )
        title.setStyleSheet(
            "font-weight: normal;"
            + (" color: #f5c26b;" if is_boss_wave else "")
        )

        if number == 7:
            blur = QGraphicsBlurEffect(title)
            blur.setBlurRadius(1.5)
            blur.setEnabled(not self.expanded)
            title.setGraphicsEffect(blur)

        number_label = QLabel(f"{number}.")
        number_label.setObjectName("recordingNumber")
        number_label.setFixedWidth(20)

        if is_boss_wave:
            number_label.setStyleSheet("color: #f5c26b;")

        line_layout.addWidget(title, 0, 0)
        line_layout.addWidget(
            number_label,
            0, 0,
            alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )

        self.wave_detail_labels.append(title)
        stack.addWidget(line_content)

        if with_actions:
            actions_panel = QWidget()
            actions_panel.setAttribute(
                Qt.WidgetAttribute.WA_TranslucentBackground, True
            )
            actions_panel.setStyleSheet("background: transparent;")

            actions_layout = QHBoxLayout(actions_panel)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            actions_layout.setSpacing(2)

            self.copy_button = self._icon_button(
                icon_dir / "copy.svg", "Copy"
            )
            self.copy_button.clicked.connect(self._copy_visible_recording)
            self.copy_button.setEnabled(False)

            self.popout_button = self._icon_button(
                icon_dir / "external-link.svg", "Pop-out"
            )
            self.popout_button.clicked.connect(self.popout_requested.emit)
            self.popout_button.setEnabled(False)

            for button in (self.copy_button, self.popout_button):
                button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                self._button_tooltip.watch(button, button.accessibleName())

            actions_layout.addStretch(1)

            for button in (self.copy_button, self.popout_button):
                actions_layout.addWidget(
                    button,
                    alignment=Qt.AlignmentFlag.AlignTop,
                )

            stack.addWidget(actions_panel)
            stack.setCurrentWidget(actions_panel)

        return card

    @staticmethod
    def _icon_button(icon_path: Path, tooltip: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("listActionButton")
        button.setIcon(QIcon(str(icon_path)))
        button.setIconSize(QSize(Metrics.LIST_ACTION_ICON_SIZE, Metrics.LIST_ACTION_ICON_SIZE))
        button.setFixedSize(Metrics.LIST_ACTION_BUTTON_SIZE, Metrics.LIST_ACTION_BUTTON_SIZE)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        return button

    def set_current_recording(self, recording: Recording, map_name: str) -> None:
        """Show the active recording's date, map, and formatted wave lines."""
        self._current_recording = recording
        self._current_map_name = map_name
        self.date_label.setText(
            datetime.fromisoformat(recording.created_at.replace("Z", "+00:00"))
            .astimezone()
            .strftime("%d.%m.%y")
        )
        short_names = {
            "The Shores of Vengeance": "THE SHORES",
            "The Defense of Aoi Village": "AOI VILLAGE",
            "The Shadows of War": "SHADOWS OF WAR",
            "Blood in the Snow": "BLOOD IN THE SNOW",
            "Twilight & Ashes": "TWILIGHT & ASHES",
            "Blood & Steel": "BLOOD & STEEL",
        }

        self.title_label.setText(short_names.get(map_name, map_name).upper())
        self._render_recording()
        if self.popout_button is not None:
            self.popout_button.setEnabled(True)
        if self.copy_button is not None:
            self.copy_button.setEnabled(True)

    def _render_recording(self) -> None:
        if self._current_recording is None:
            for index, label in enumerate(self.wave_detail_labels):
                label.setText("–")
            return
        lines = recording_wave_lines(self._current_recording, self._output_format)
        for index, (label, line) in enumerate(zip(self.wave_detail_labels, lines, strict=True)):
            display_line = line

            
            display_line = re.sub(r"^\d+\.\s*", "", line)

            label.setText(display_line)

    def _set_output_format(self, output_format: str) -> None:
        self._output_format = output_format.upper()
        self._render_recording()
        self.format_changed.emit(self._output_format)

    def visible_copy_text(self) -> str:
        limit = 15

        date = self.date_label.text()
        map_name = self.title_label.text()

        wave_text = "\n".join(
            recording_wave_lines(self._current_recording, self._output_format)[:limit]
        )

        return (
            f"{date}\n"
            f"{map_name}\n\n"
            f"{wave_text}"
        )

    def _copy_visible_recording(self) -> None:
        if self._current_recording is None:
            return
        try:
            clipboard = QApplication.clipboard()
            if clipboard is None:
                raise RuntimeError("No system clipboard is available")
            clipboard.setText(self.visible_copy_text())
        except Exception:
            return

    def _toggle_show_more(self) -> None:
        self.expanded = not self.expanded
        show_all = self.expanded

        for index, row in enumerate(self.recording_rows):
            row.setVisible(show_all or index < Metrics.INITIAL_RECORDING_ROWS)

        # Keep Wave 7 softened only while collapsed.
        if len(self.wave_detail_labels) >= 7:
            wave_7_effect = self.wave_detail_labels[6].graphicsEffect()
            if wave_7_effect is not None:
                wave_7_effect.setEnabled(not show_all)

        if self.show_more_button is not None:
            icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
            icon_name = "chevron-up.svg" if show_all else "chevron-down.svg"
            self.show_more_button.setIcon(QIcon(str(icon_dir / icon_name)))

            text = "Show less" if show_all else "Show more"
            self.show_more_button.setToolTip(text)
            self.show_more_button.setAccessibleName(text)
            self.show_more_button.setProperty("hoverTooltipText", text)

        panel_height = Metrics.list_panel_height(
            Metrics.TOTAL_RECORDING_ROWS if show_all else Metrics.INITIAL_RECORDING_ROWS
        )
        self.recordings_panel.setFixedHeight(panel_height)
        self.actions_panel.setFixedHeight(panel_height)
        self.expanded_changed.emit(show_all)

class MapSelectionScreen(QWidget):
    """Select one of the six confirmed map names."""

    back_requested = Signal()
    map_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(Metrics.OUTER_PADDING, Metrics.OUTER_PADDING,
                                Metrics.OUTER_PADDING, Metrics.OUTER_PADDING)
        root.setSpacing(0)
        columns = QHBoxLayout()
        columns.setSpacing(Metrics.PANEL_GAP)

        map_panel = QFrame()
        map_panel.setObjectName("mapPanel")
        map_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        panel_layout = QVBoxLayout(map_panel)
        panel_layout.setContentsMargins(Metrics.OUTER_PADDING, Metrics.OUTER_PADDING,
                                        Metrics.OUTER_PADDING, Metrics.OUTER_PADDING)
        panel_layout.setSpacing(Metrics.ROW_GAP)

        self.actions_panel = QFrame()
        self.actions_panel.setObjectName("actionsPanel")
        self.actions_panel.setFixedWidth(Metrics.RIGHT_COLUMN_WIDTH)
        action_layout = QVBoxLayout(self.actions_panel)
        action_layout.setContentsMargins(0, 0, 0, 0)
        self.back_button = QPushButton("BACK")
        self.back_button.setObjectName("actionTile")
        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        self.back_button.setIcon(QIcon(str(icon_dir / "arrow-left-gold.svg")))
        self.back_button.setIconSize(QSize(Metrics.ICON_SIZE, Metrics.ICON_SIZE))
        self.back_button.setAccessibleName("Back")
        self.back_button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.back_button.clicked.connect(self.back_requested.emit)
        action_layout.addWidget(self.back_button)

        title = QLabel("SELECT MAP")
        title.setObjectName("pageTitle")
        title.setFixedHeight(Metrics.MAP_HEADING_HEIGHT)
        title.setContentsMargins(0, Metrics.PANEL_GAP, 0, 0)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        panel_layout.addWidget(title)
        panel_layout.addWidget(_separator())
        map_list_layout = QVBoxLayout()
        map_list_layout.setContentsMargins(0, 0, 0, 0)
        map_list_layout.setSpacing(Metrics.MAP_ROW_GAP)

        self.map_buttons: list[QPushButton] = []
        self.map_names = (
            "The Shores of Vengeance",
            "The Defense of Aoi Village",
            "The Shadows of War",
            "Blood in the Snow",
            "Twilight & Ashes",
            "Blood & Steel",
        )
        for label in self.map_names:
            card = _GoldHoverMapButton(label.upper())
            card.setObjectName("mapCard")
            card.setFixedHeight(Metrics.ROW_HEIGHT)
            card.clicked.connect(lambda checked=False, map_name=label: self.map_selected.emit(map_name))
            self.map_buttons.append(card)
            map_list_layout.addWidget(card)
        panel_layout.addLayout(map_list_layout)
        columns.addWidget(map_panel, 1)
        columns.addWidget(self.actions_panel)
        root.addLayout(columns)


class WaveEditorScreen(QWidget):
    """Reference-proportioned editor with shared bottom navigation."""

    back_requested = Signal()
    save_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._wave_entries: dict[int, list[tuple[str, str] | None]] = {}
        self._original_snapshot = tuple((None, None, None) for _ in range(15))
        self._available_zones: tuple[str, ...] = ()
        self._zone_catalog: dict[str, dict] = {}
        self._hovered_zone_name = ""
        self._hovered_zone_button: QPushButton | None = None

        self._zone_hover_timer = QTimer(self)
        self._zone_hover_timer.setSingleShot(True)
        self._zone_hover_timer.setInterval(300)
        self._zone_hover_timer.timeout.connect(
            self._open_hovered_zone_popup
        )

        self._active_zone_name = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        top_header = QWidget(self)
        top_header.setObjectName("editorHeader")
        top_header.setFixedHeight(Metrics.EDITOR_HEADER_HEIGHT)
        top_layout = QHBoxLayout(top_header)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(0)

        wave_section = QWidget(top_header)
        wave_layout = QHBoxLayout(wave_section)
        wave_layout.setContentsMargins(18, 0, 18, 0)
        wave_layout.setSpacing(9)
        self.wave_title_label = QLabel("WAVE 01")
        self.wave_title_label.setObjectName("editorHeading")
        self.wave_title_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.wave_selector = QComboBox(top_header)
        self.wave_selector.setObjectName("waveSelector")
        self.wave_selector.addItems([f"{number:02d}" for number in range(1, 16)])
        self.wave_selector.setAccessibleName("Select wave")
        self.wave_selector.hide()
        wave_menu = QMenu(self)
        wave_menu.setMinimumWidth(70)
        for index in range(15):
            action = wave_menu.addAction(f"    {index + 1:02d}   ")
            action.triggered.connect(
                lambda checked=False, selected=index:
                self.wave_selector.setCurrentIndex(selected)
            )
        wave_dropdown = QToolButton(wave_section)
        wave_dropdown.setObjectName("waveDropdownButton")
        wave_dropdown.setAccessibleName("Choose wave")
        wave_dropdown.setIcon(
            QIcon(str(Path(__file__).resolve().parents[1] / "assets" / "icons" / "chevron-down.svg"))
        )
        wave_dropdown.setIconSize(QSize(14, 14))
        wave_dropdown.setFixedSize(22, 24)
        wave_dropdown.setMenu(wave_menu)
        wave_dropdown.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        wave_layout.addWidget(self.wave_title_label)
        wave_layout.addWidget(wave_dropdown)
        wave_layout.addStretch(1)
        top_layout.addWidget(wave_section, 1)

        navigation_section = QWidget(top_header)
        navigation_layout = QHBoxLayout(navigation_section)
        navigation_layout.setContentsMargins(4, 0, 4, 0)
        navigation_layout.setSpacing(Metrics.ROW_GAP)
        self.next_button = QPushButton("NEXT")
        self.next_button.setObjectName("nextWaveButton")
        self.next_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.next_button.clicked.connect(self._next_wave)
        self.previous_button = QPushButton("PREV")
        self.previous_button.setObjectName("nextWaveButton")
        self.previous_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.previous_button.clicked.connect(self._previous_wave)
        navigation_layout.addWidget(self.previous_button, 1)
        navigation_layout.addWidget(_separator(vertical=True, accent=True))
        navigation_layout.addWidget(self.next_button, 1)
        top_layout.addWidget(navigation_section, 1)
        root.addWidget(top_header)

        panels = QHBoxLayout()
        panels.setSpacing(0)
        self.entries_panel = QFrame()
        self.entries_panel.setObjectName("editorPanelLeft")
        left = QVBoxLayout(self.entries_panel)
        left.setContentsMargins(3, 0, 3, 0)
        left.setSpacing(3)

        self.entry_rows: list[QFrame] = []
        for number in range(1, 4):
            row = self._entry_row(number)
            row.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
            )
            left.addWidget(row, 1)
        self.wave_selector.currentIndexChanged.connect(self._render_entries)
        self.wave_selector.currentIndexChanged.connect(self._update_wave_title)
        panels.addWidget(self.entries_panel, 1)

        self.zones_panel = QFrame()
        self.zones_panel.setObjectName("editorPanelRight")
        right = QVBoxLayout(self.zones_panel)
        right.setContentsMargins(3, 0, 3, 0)
        right.setSpacing(3)

        self.zone_buttons: list[QPushButton] = []
        for number in range(1, 4):
            zone = QPushButton(f"Zone placeholder {number}")
            zone.setObjectName("zonePlaceholder")
            zone.setProperty("zoneHover", "no")
            zone.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
            )
            
            zone.clicked.connect(
                lambda checked=False, button=zone: self._handle_zone_click(button)
            )
            right.addWidget(zone, 1)
            self.zone_buttons.append(zone)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        panels.addWidget(self.zones_panel, 1)
        root.addLayout(panels, 1)

        root.addWidget(_separator())
        footer_bar = QFrame(self)
        footer_bar.setObjectName("editorFooter")
        footer_bar.setFixedHeight(Metrics.FOOTER_HEIGHT)
        footer = QHBoxLayout(footer_bar)
        footer.setContentsMargins(0, 0, 0, 0)
        footer.setSpacing(0)
        self.save_button = QPushButton("SAVE")
        self.save_button.setObjectName("actionTile")
        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        self.save_button.setIcon(QIcon(str(icon_dir / "save-gold.svg")))
        self.save_button.setIconSize(QSize(Metrics.ICON_SIZE, Metrics.ICON_SIZE))
        self.save_button.setAccessibleName("Save")
        self.save_button.clicked.connect(self.save_requested.emit)
        self.save_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.back_button = QPushButton("BACK")
        self.back_button.setObjectName("actionTile")
        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        self.back_button.setIcon(QIcon(str(icon_dir / "arrow-left-gold.svg")))
        self.back_button.setIconSize(QSize(Metrics.ICON_SIZE, Metrics.ICON_SIZE))
        self.back_button.setAccessibleName("Back")
        self.back_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.back_button.clicked.connect(self.back_requested.emit)
        footer.addWidget(self.save_button, 1)
        footer.addWidget(_separator(vertical=True, accent=True))
        footer.addWidget(self.back_button, 1)
        root.addWidget(footer_bar)

    def _update_wave_title(self, index: int) -> None:
        self.wave_title_label.setText(f"WAVE {index + 1:02d}")

    
    def _entry_row(self, number: int) -> QFrame:
        row = _EntryRow()
        row.setObjectName("entryRow")

        layout = QGridLayout(row)
        layout.setContentsMargins(16, 10, 10, 10)
        layout.setSpacing(0)

        # Entry name: centred across the full row.
        entry_label = QLabel("—", row)
        entry_label.setObjectName("entryZone")
        entry_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        entry_label.setWordWrap(True)
        entry_label.setMinimumWidth(0)
        entry_label.setContentsMargins(48, 0, 40, 0)
        entry_label.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        layout.addWidget(entry_label, 0, 0)

        # Left-side controls.
        controls = QWidget(row)
        controls.setStyleSheet("background: transparent; border: none;")

        controls_layout = QHBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(0)

        number_label = QLabel(f"{number}.")
        number_label.setObjectName("entryNumber")
        number_label.setFixedWidth(20)
        controls_layout.addWidget(number_label)

        reorder = QVBoxLayout()
        reorder.setContentsMargins(0, 0, 0, 0)
        reorder.setSpacing(7)

        up = QPushButton()
        up.setObjectName("entryArrow")
        up.setIcon(_ENTRY_UP_ICON)
        up.setIconSize(QSize(12, 12))
        up.setFixedSize(24, 15)
        up.setAccessibleName("Move entry up")

        down = QPushButton()
        down.setObjectName("entryArrow")
        down.setIcon(_ENTRY_DOWN_ICON)
        down.setIconSize(QSize(12, 12))
        down.setFixedSize(24, 15)
        down.setAccessibleName("Move entry down")

        reorder.addWidget(up)
        reorder.addWidget(down)
        controls_layout.addLayout(reorder)

        controls.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        layout.addWidget(
            controls, 0, 0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )

        # Overlaid remove button.
        remove = _HoverIconButton()
        remove.setParent(row)
        remove.setObjectName("entryRemoveControl")
        remove.setIconSize(QSize(28, 28))
        remove.setFixedSize(32, 32)
        remove.setAccessibleName("Remove entry")

        layout.addWidget(
            remove, 0, 0,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        )

        up.clicked.connect(
            lambda checked=False, index=number - 1:
            self._move_entry(index, -1)
        )
        down.clicked.connect(
            lambda checked=False, index=number - 1:
            self._move_entry(index, 1)
        )
        remove.clicked.connect(
            lambda checked=False, index=number - 1:
            self._remove_entry(index)
        )

        row.entry_label = entry_label
        row.up_button = up
        row.down_button = down
        row.remove_button = remove

        for control in (up, down, remove):
            row.add_hover_control(control)

        self.entry_rows.append(row)
        return row


    def set_placeholder_map(self, map_name: str) -> None:
        """Load the selected map's zones from the JSON catalog."""
        catalog_path = Path(__file__).resolve().parents[2] / "data" / "maps.json"

        try:
            with catalog_path.open("r", encoding="utf-8-sig") as file:
                maps = json.load(file)
            if not isinstance(maps, list):
                raise TypeError("catalog root must be a list")

            selected_map = next(
                (map_data for map_data in maps if map_data["name"] == map_name),
                None,
            )
            if selected_map is None:
                raise ValueError(f"Map not found in catalog: {map_name}")

            zones = selected_map["zones"]
            if not isinstance(zones, list):
                raise TypeError("map zones must be a list")
            zone_catalog = {zone["id"]: zone for zone in zones}
            available_zones = tuple(zone["name"].upper() for zone in zones)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Could not load map catalog: {error}") from error
        except (AttributeError, KeyError, TypeError) as error:
            raise RuntimeError(f"Could not load map catalog: {error}") from error

        self.zones_panel.setToolTip("")
        self._wave_entries.clear()
        self.wave_selector.setCurrentIndex(0)
        self._zone_catalog = zone_catalog
        self._available_zones = available_zones

        for button, name in zip(
            self.zone_buttons,
            self._available_zones,
            strict=True,
        ):
            button.setText(name)

        self._render_entries()

    def load_recording(self, recording: Recording) -> None:
        """Load saved waves using the selected map's catalog names."""
        self._wave_entries = {}

        for wave_index, wave in enumerate(recording.waves):
            loaded: list[tuple[str, str] | None] = []

            for entry in wave.entries:
                zone_data = self._zone_catalog.get(entry.zone_id)

                if zone_data is not None:
                    zone = zone_data["name"].upper()
                    variants = zone_data.get("spawn_variants", [])
                    variant_data = next(
                        (
                            item for item in variants
                            if item["id"] == entry.spawn_variant_id
                        ),
                        None,
                    )
                    variant = variant_data["name"] if variant_data else ""
                else:
                    zone = entry.zone_id.replace("-", " ").upper()
                    variant = (
                        ""
                        if entry.spawn_variant_id.casefold() == "unknown"
                        else entry.spawn_variant_id.replace("-", " ").title()
                    )

                loaded.append((zone, variant))

            loaded.extend([None] * (3 - len(loaded)))
            self._wave_entries[wave_index] = loaded

        self.wave_selector.setCurrentIndex(0)
        self._original_snapshot = self._wave_snapshot()
        self._render_entries()

    def recording_waves(self) -> tuple[Wave, ...]:
        """Build all fifteen ordered waves from the editor's entry slots."""
        waves: list[Wave] = []
        for wave_index in range(15):
            entries = self._wave_entries.get(wave_index, [None, None, None])
            saved_entries = tuple(
                SpawnEntry(
                    zone_id=_catalog_identifier(zone),
                    spawn_variant_id=(
                        _catalog_identifier(variant) if variant.strip() else "unknown"
                    ),
                )
                for slot in entries
                if slot is not None
                for zone, variant in (slot,)
            )
            waves.append(Wave(saved_entries))
        return tuple(waves)

    def has_unsaved_changes(self) -> bool:
        return self._wave_snapshot() != self._original_snapshot

    def _wave_snapshot(self) -> tuple[tuple[tuple[str, str] | None, ...], ...]:
        return tuple(
            tuple(self._wave_entries.get(index, [None, None, None]))
            for index in range(15)
        )

    def _current_entries(self) -> list[tuple[str, str] | None]:
        wave_index = self.wave_selector.currentIndex()
        return self._wave_entries.setdefault(wave_index, [None, None, None])

    
    
    def _render_entries(self, *_args) -> None:
        entries = self._current_entries()

        for index, (row, entry) in enumerate(
            zip(self.entry_rows, entries, strict=True)
        ):
            entry_text = "—"

            if entry is not None:
                zone_name = entry[0]
                entry_text = zone_name

                zone_id = _catalog_identifier(zone_name)
                zone_data = self._zone_catalog.get(zone_id, {})

                if zone_data.get("spawn_variants"):
                    if entry[1]:
                        variant_name = re.sub(
                            rf"\b{re.escape(zone_name)}\b",
                            "",
                            entry[1],
                            flags=re.IGNORECASE,
                        )
                        variant_name = " ".join(
                            variant_name.split()
                        ).upper()

                        if variant_name:
                            entry_text += f" ({variant_name})"
                    else:
                        entry_text += " (??)"

            row.entry_label.setText(entry_text)
            row.set_has_entry(entry is not None)

            # Determine whether each entry can move.
            can_move_up = entry is not None and index > 0
            can_move_down = (
                entry is not None and index < len(entries) - 1
            )

            # Update button states.
            row.up_button.setEnabled(can_move_up)
            row.down_button.setEnabled(can_move_down)

            # Update triangle icons.
            row.up_button.setIcon(
                _ENTRY_UP_ICON if can_move_up else _ENTRY_UP_DISABLED_ICON
            )
            row.down_button.setIcon(
                _ENTRY_DOWN_ICON if can_move_down else _ENTRY_DOWN_DISABLED_ICON
            )

            row.remove_button.setEnabled(entry is not None)

        has_empty_slot = any(entry is None for entry in entries)

        for button in self.zone_buttons:
            can_select = bool(self._available_zones) and has_empty_slot
            button.setEnabled(can_select)

            if not can_select:
                self._set_zone_button_hover(button, False)

    def _close_zone_popup(self) -> None:
        menu = getattr(self, "_active_zone_menu", None)

        if menu is not None:
            menu.close()
            self._active_zone_menu = None

        self._active_zone_name = ""
        self._hovered_zone_name = ""

    def _set_zone_button_hover(
        self, button: QPushButton, hovered: bool
    ) -> None:
        if not button.isEnabled():
            hovered = False

        button.setProperty("zoneHover", "yes" if hovered else "no")

        button.style().unpolish(button)
        button.style().polish(button)
        button.update()

    def _check_zone_hover_boundary(self) -> None:
        cursor_pos = QCursor.pos()
        button = self._hovered_zone_button

        cursor_inside_zone = (
            button is not None
            and button.rect().contains(
                button.mapFromGlobal(cursor_pos)
            )
        )

        menu = getattr(self, "_active_zone_menu", None)

        cursor_inside_popup = (
            menu is not None
            and menu.isVisible()
            and menu.frameGeometry().contains(cursor_pos)
        )

        # Keep the highlight and popup while inside either area.
        if cursor_inside_zone or cursor_inside_popup:
            return

        # Cursor has left both areas.
        self._zone_hover_timer.stop()

        if button is not None:
            self._set_zone_button_hover(button, False)
            self._hovered_zone_button = None

        self._close_zone_popup()

    def _open_hovered_zone_popup(self) -> None:
        button = self._hovered_zone_button

        if button is None:
            return

        cursor_inside = button.rect().contains(
            button.mapFromGlobal(QCursor.pos())
        )

        if not cursor_inside:
            self._check_zone_hover_boundary()
            return

        self._add_zone(button.text())

    def eventFilter(self, watched: QObject, event) -> bool:
        event_type = event.type()

        mouse_events = (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.MouseButtonDblClick,
        )

        if (
            isinstance(event, QMouseEvent)
            and event_type in mouse_events
            and event.button() == Qt.MouseButton.LeftButton
        ):
            click_pos = event.globalPosition().toPoint()

            active_menu = getattr(self, "_active_zone_menu", None)
            menu_visible = (
                active_menu is not None and active_menu.isVisible()
            )

            cursor_inside_menu = (
                menu_visible
                and active_menu.frameGeometry().contains(click_pos)
            )

            clicked_zone = next(
                (
                    button for button in self.zone_buttons
                    if button.isVisible()
                    and button.rect().contains(
                        button.mapFromGlobal(click_pos)
                    )
                ),
                None,
            )

            # Handle clicks on the zone that owns the open popup.
            if (
                menu_visible
                and clicked_zone is not None
                and clicked_zone.text() == self._active_zone_name
                and not cursor_inside_menu
            ):
                if event_type == QEvent.Type.MouseButtonDblClick:
                    zone_name = clicked_zone.text()

                    self._zone_hover_timer.stop()
                    self._close_zone_popup()
                    self._add_zone_entry(zone_name, "")

                # Consume single-click events so QMenu cannot dismiss itself.
                return True

            # Handle double-clicks when the popup isn't open.
            if (
                event_type == QEvent.Type.MouseButtonDblClick
                and clicked_zone is not None
                and not cursor_inside_menu
            ):
                zone_name = clicked_zone.text()
                zone_data = self._zone_catalog.get(
                    _catalog_identifier(zone_name), {}
                )

                if zone_data.get("spawn_variants"):
                    self._zone_hover_timer.stop()
                    self._close_zone_popup()
                    self._add_zone_entry(zone_name, "")
                    return True

        # Continue monitoring the original zone and popup boundaries.
        if event_type in (
            QEvent.Type.Enter,
            QEvent.Type.Leave,
            QEvent.Type.MouseMove,
        ):
            self._check_zone_hover_boundary()

        if watched in self.zone_buttons:
            if event_type == QEvent.Type.Enter:
                if self._hovered_zone_button is not watched:
                    previous_button = self._hovered_zone_button

                    if previous_button is not None:
                        self._set_zone_button_hover(
                            previous_button, False
                        )

                    self._zone_hover_timer.stop()
                    self._close_zone_popup()

                    self._hovered_zone_button = watched
                    self._set_zone_button_hover(watched, True)

                    zone_name = watched.text()
                    zone_id = _catalog_identifier(zone_name)
                    zone_data = self._zone_catalog.get(zone_id, {})

                    if zone_data.get("spawn_variants"):
                        self._hovered_zone_name = zone_name
                        self._zone_hover_timer.start()
                    else:
                        self._hovered_zone_name = ""

        return super().eventFilter(watched, event)

    def _handle_zone_click(self, button: QPushButton) -> None:
        """Add zones without subzones on a single click."""
        zone_name = button.text()
        zone_data = self._zone_catalog.get(
            _catalog_identifier(zone_name), {}
        )

        if zone_data.get("spawn_variants"):
            return

        self._add_zone_entry(zone_name, "")


    def _add_zone(self, zone_name: str) -> None:
        """Open a subzone menu when the selected zone has subzones."""
        if zone_name not in self._available_zones:
            return

        entries = self._current_entries()
        if not any(entry is None for entry in entries):
            return

        zone_id = _catalog_identifier(zone_name)
        zone_data = self._zone_catalog.get(zone_id)

        if zone_data is None:
            return

        variants = zone_data.get("spawn_variants", [])

        if variants:
            # Don't create another popup if one is already visible.
            active_menu = getattr(self, "_active_zone_menu", None)
            if active_menu is not None and active_menu.isVisible():
                return

            menu = QMenu(self)
            self._active_zone_menu = menu
            self._active_zone_name = zone_name

            for index, variant in enumerate(variants):
                if index > 0:
                    menu.addSeparator()

                action = menu.addAction(variant["name"])
                action.triggered.connect(
                    lambda checked=False, selected=variant["name"]:
                    self._add_zone_entry(zone_name, selected)
                )



            # Slightly more compact menu styling.
            menu.setMinimumWidth(165)
            menu.setStyleSheet("""
                QMenu {
                    border: 2px solid #d4af5f;
                    border-radius: 6px;
                    padding: 4px;
                    font-size: 13px;
                }

                QMenu::item {
                    padding: 7px 12px;
                    min-height: 22px;
                }

                QMenu::item:selected {
                    background: #30303a;
                    color: #f0c75e;
                }

                QMenu::separator {
                    height: 1px;
                    background-color: rgba(212, 175, 95, 100);
                    margin: 3px 9px;
                }
            """)


            menu.ensurePolished()
            menu_size = menu.sizeHint()

            # Find the corresponding zone button.
            zone_button = next(
                (
                    button for button in self.zone_buttons
                    if button.text() == zone_name
                ),
                None,
            )

            if zone_button is None:
                return

            # Centre the popup on the boundary between both panels.
            panel_boundary = self.entries_panel.mapToGlobal(
                QPoint(self.entries_panel.width(), 0)
            )


            # Vertical centre of the corresponding zone button.
            zone_center = zone_button.mapToGlobal(
                QPoint(0, zone_button.height() // 2)
            )

            x = panel_boundary.x() - menu_size.width() // 2
            y = zone_center.y() - menu_size.height() // 2

            screen = QApplication.screenAt(zone_center)

            if screen is not None:
                bounds = screen.availableGeometry()
                x = max(
                    bounds.left(),
                    min(x, bounds.right() - menu_size.width() + 1),
                )
                y = max(
                    bounds.top(),
                    min(y, bounds.bottom() - menu_size.height() + 1),
                )

            menu.popup(QPoint(x, y))

            return

        self._add_zone_entry(zone_name, "")



    def _add_zone_entry(self, zone_name: str, variant_name: str) -> None:
        """Add a zone and optional subzone to the first empty entry slot."""
        entries = self._current_entries()

        for index, entry in enumerate(entries):
            if entry is None:
                entries[index] = (zone_name, variant_name)
                self._render_entries()
                return

    def _move_entry(self, index: int, direction: int) -> None:
        entries = self._current_entries()
        target = index + direction
        if not 0 <= target < len(entries) or entries[index] is None:
            return
        entries[index], entries[target] = entries[target], entries[index]
        self._render_entries()

    def _remove_entry(self, index: int) -> None:
        entries = self._current_entries()
        if 0 <= index < len(entries):
            entries[index] = None
            self._render_entries()

    def _previous_wave(self) -> None:
        self.wave_selector.setCurrentIndex(max(0, self.wave_selector.currentIndex() - 1))

    def _next_wave(self) -> None:
        self.wave_selector.setCurrentIndex(min(14, self.wave_selector.currentIndex() + 1))
