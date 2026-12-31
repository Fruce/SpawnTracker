"""Reference-guided, compact placeholder screens for SpawnTracker."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDate, QEvent, QObject, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QIcon, QMouseEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGraphicsBlurEffect,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QMenu,
    QSizePolicy,
    QToolButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QApplication,
)

from ..core.models import Recording, SpawnEntry, Wave
from ..core.output import recording_wave_lines
from .theme import Metrics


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

    def __init__(self, normal_icon: Path, hover_icon: Path) -> None:
        super().__init__()
        self._normal_icon = QIcon(str(normal_icon))
        self._hover_icon = QIcon(str(hover_icon))
        self.setIcon(self._normal_icon)

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.setIcon(self._hover_icon)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.setIcon(self._normal_icon)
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
        self.setMinimumSize(300, 260)
        self.resize(360, 300)

        self._recording: Recording | None = None
        self._map_name = ""
        self._output_format = "A"
        self._expanded = False
        self._pinned = False

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(2)

        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        self.pin_button = QToolButton()
        self.pin_button.setObjectName("pinButton")
        self.pin_button.setCheckable(True)
        self.pin_button.setIcon(QIcon(str(icon_dir / "pin.svg")))
        self.pin_button.setIconSize(QSize(16, 16))
        self.pin_button.setFixedSize(28, 28)
        self.pin_button.setAccessibleName("Pin window")
        self.pin_button.setToolTip("Pin window")
        self.pin_button.clicked.connect(self._toggle_pinned)

        self.show_more_button = QToolButton()
        self.show_more_button.setObjectName("popOutActionButton")
        self.show_more_button.setIcon(QIcon(str(icon_dir / "chevrons-down.svg")))
        self.show_more_button.setIconSize(QSize(16, 16))
        self.show_more_button.setFixedSize(28, 28)
        self.show_more_button.setAccessibleName("Show more")
        self.show_more_button.setToolTip("Show more")
        self.show_more_button.clicked.connect(self._toggle_show_more)

        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(2)
        self.wave_labels: list[QLabel] = []
        self.wave_row_widgets: list[QWidget] = []
        for number in range(1, 16):
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)

            row = QLabel(f"{number}. ---")
            row.setObjectName("popOutWaveRow")
            row.setMinimumHeight(28)
            row_layout.addWidget(row, 1)

            if number == 1:
                row_layout.addWidget(self.pin_button)
                row_layout.addWidget(self.show_more_button)

            row_widget.setVisible(number <= 7)
            content.addWidget(row_widget)
            self.wave_labels.append(row)
            self.wave_row_widgets.append(row_widget)
        root.addLayout(content, 1)

    def set_recording(self, recording: Recording | None, map_name: str, output_format: str) -> None:
        """Refresh the pop-out from the active recording and selected format."""
        self._recording = recording
        self._map_name = map_name
        self._output_format = output_format.upper()
        self._render_recording()

    def set_output_format(self, output_format: str) -> None:
        self._output_format = output_format.upper()
        self._render_recording()

    def _render_recording(self) -> None:
        lines = (
            recording_wave_lines(self._recording, self._output_format)
            if self._recording is not None
            else tuple("---" for _ in range(15))
        )
        for index, label in enumerate(self.wave_labels):
            label.setText(lines[index])
            label.setToolTip(f"Wave {index + 1}: {lines[index]}")

    def _toggle_pinned(self) -> None:
        self._pinned = not self._pinned
        flags = self.windowFlags()
        if self._pinned:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.pin_button.setChecked(self._pinned)
        self.pin_button.setProperty("pinned", "yes" if self._pinned else "no")
        self.pin_button.style().unpolish(self.pin_button)
        self.pin_button.style().polish(self.pin_button)
        self.pin_button.setToolTip("Unpin window" if self._pinned else "Pin window")
        self.pin_button.setAccessibleName("Unpin window" if self._pinned else "Pin window")
        self.show()

    def _toggle_show_more(self) -> None:
        self._expanded = not self._expanded
        for index, label in enumerate(self.wave_labels):
            label.setVisible(self._expanded or index < 7)
        for index, row_widget in enumerate(self.wave_row_widgets):
            row_widget.setVisible(self._expanded or index < 7)
        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        icon_name = "chevrons-up.svg" if self._expanded else "chevrons-down.svg"
        self.show_more_button.setIcon(QIcon(str(icon_dir / icon_name)))
        text = "Show less" if self._expanded else "Show more"
        self.show_more_button.setToolTip(text)
        self.show_more_button.setAccessibleName(text)
        if self._expanded:
            self.resize(max(self.width(), 360), 580)
        else:
            self.resize(max(self.width(), 360), 300)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.closed.emit()
        super().closeEvent(event)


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
        recordings = QVBoxLayout(self.recordings_panel)
        recordings.setContentsMargins(Metrics.OUTER_PADDING, 0, 0, 0)
        recordings.setSpacing(Metrics.ROW_GAP)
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
        recordings.addWidget(scroll)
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
        layout = QHBoxLayout(card)
        layout.setContentsMargins(Metrics.ROW_GAP, 0, 0, Metrics.ROW_GAP)
        layout.setSpacing(2)

        number_label = QLabel(f"{number}.")
        number_label.setObjectName("recordingNumber")
        number_label.setFixedWidth(20)

        title = QLabel("---")
        title.setObjectName("recordingTitle")
        self.wave_detail_labels.append(title)

        line_content = QWidget()
        line_content.setObjectName("rowContent")
        line_layout = QHBoxLayout(line_content)
        line_layout.setContentsMargins(0, 0, 0, 0)
        line_layout.setSpacing(Metrics.ROW_GAP)
        line_layout.addWidget(number_label)
        line_layout.addWidget(title, 1)
        layout.addWidget(line_content, 1)

        if number in (1, 3):
            blur = QGraphicsBlurEffect(line_content)
            blur.setBlurRadius(0.7)
            line_content.setGraphicsEffect(blur)

        if with_actions:
            self.show_more_button = self._icon_button(icon_dir / "chevrons-down.svg", "Show more")
            self.show_more_button.clicked.connect(self._toggle_show_more)
            self.copy_button = self._icon_button(icon_dir / "copy.svg", "Copy")
            self.copy_button.clicked.connect(self._copy_visible_recording)
            self.copy_button.setEnabled(False)
            self.popout_button = self._icon_button(icon_dir / "external-link.svg", "Pop-out")
            self.popout_button.clicked.connect(self.popout_requested.emit)
            self.popout_button.setEnabled(False)
            for button in (self.show_more_button, self.copy_button, self.popout_button):
                button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                self._button_tooltip.watch(button, button.accessibleName())
            layout.addWidget(self.show_more_button, alignment=Qt.AlignmentFlag.AlignTop)
            layout.addWidget(self.copy_button, alignment=Qt.AlignmentFlag.AlignTop)
            layout.addWidget(self.popout_button, alignment=Qt.AlignmentFlag.AlignTop)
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
            .strftime("%d.%m.%y")
        )
        self.title_label.setText(map_name.upper())
        self._render_recording()
        if self.popout_button is not None:
            self.popout_button.setEnabled(True)
        if self.copy_button is not None:
            self.copy_button.setEnabled(True)

    def _render_recording(self) -> None:
        if self._current_recording is None:
            for index, label in enumerate(self.wave_detail_labels):
                label.setText("---")
                label.setToolTip(f"Wave {index + 1}: ---")
            return
        lines = recording_wave_lines(self._current_recording, self._output_format)
        for index, (label, line) in enumerate(zip(self.wave_detail_labels, lines, strict=True)):
            label.setText(line)
            label.setToolTip(f"Wave {index + 1}: {line}")

    def _set_output_format(self, output_format: str) -> None:
        self._output_format = output_format.upper()
        self._render_recording()
        self.format_changed.emit(self._output_format)

    def visible_copy_text(self) -> str:
        limit = 15 if self.expanded else 7
        return "\n".join(label.text() for label in self.wave_detail_labels[:limit])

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

        if self.show_more_button is not None:
            icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
            icon_name = "chevrons-up.svg" if show_all else "chevrons-down.svg"
            self.show_more_button.setIcon(QIcon(str(icon_dir / icon_name)))
            text = "Show less" if show_all else "Show more"
            self.show_more_button.setToolTip(text)
            self.show_more_button.setAccessibleName(text)
            self.show_more_button.setProperty("hoverTooltipText", text)

        third_row_content = self.recording_rows[2].findChild(QWidget, "rowContent")
        if third_row_content is not None and third_row_content.graphicsEffect() is not None:
            third_row_content.graphicsEffect().setEnabled(not show_all)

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
        wave_layout.setSpacing(2)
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
        for index in range(15):
            action = wave_menu.addAction(f"{index + 1:02d}")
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
        layout = QHBoxLayout(row)
        layout.setContentsMargins(16, 10, 10, 10)
        layout.setSpacing(0)

        number_label = QLabel(f"{number}.")
        number_label.setObjectName("entryNumber")
        number_label.setFixedWidth(20)
        layout.addWidget(number_label)

        icon_dir = Path(__file__).resolve().parents[1] / "assets" / "icons"
        reorder = QVBoxLayout()
        reorder.setContentsMargins(0, 0, 0, 0)
        reorder.setSpacing(0)
        up = QPushButton()
        up.setObjectName("entryArrow")
        up.setIcon(QIcon(str(icon_dir / "chevron-up.svg")))
        up.setIconSize(QSize(16, 16))
        up.setFixedSize(24, 12)
        up.setAccessibleName("Move entry up")
        down = QPushButton()
        down.setObjectName("entryArrow")
        down.setIcon(QIcon(str(icon_dir / "chevron-down.svg")))
        down.setIconSize(QSize(16, 16))
        down.setFixedSize(24, 12)
        down.setAccessibleName("Move entry down")
        reorder.addWidget(up)
        reorder.addWidget(down)
        layout.addLayout(reorder)

        details = QHBoxLayout()
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(0)
        details.addStretch(1)

        zone_label = QLabel("—")
        zone_label.setObjectName("entryZone")
        zone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        variant_label = QLabel("")
        variant_label.setObjectName("entryVariant")
        variant_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        details.addWidget(
            zone_label, 0, Qt.AlignmentFlag.AlignVCenter
        )
        details.addWidget(
            variant_label, 0, Qt.AlignmentFlag.AlignVCenter
        )

        details.addStretch(1)
        layout.addLayout(details, 1)

        remove = _HoverIconButton(
            icon_dir / "x.svg", icon_dir / "x-hover.svg"
        )
        remove.setObjectName("entryRemoveControl")
        remove.setIconSize(QSize(22, 22))
        remove.setFixedSize(24, 24)
        remove.setAccessibleName("Remove entry")
        up.clicked.connect(
            lambda checked=False, index=number - 1: self._move_entry(index, -1)
        )
        down.clicked.connect(
            lambda checked=False, index=number - 1: self._move_entry(index, 1)
        )
        remove.clicked.connect(
            lambda checked=False, index=number - 1: self._remove_entry(index)
        )
        row.zone_label = zone_label
        row.variant_label = variant_label
        row.up_button = up
        row.down_button = down
        row.remove_button = remove
        for control in (up, down, remove):
            row.add_hover_control(control)
        layout.addWidget(remove, 0, Qt.AlignmentFlag.AlignVCenter)
        self.entry_rows.append(row)
        return row

    def set_placeholder_map(self, map_name: str) -> None:
        """Load the selected map's zones from the JSON catalog."""
        catalog_path = Path(__file__).resolve().parents[2] / "data" / "maps.json"

        try:
            with catalog_path.open("r", encoding="utf-8-sig") as file:
                maps = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise RuntimeError(f"Could not load map catalog: {error}") from error

        selected_map = next(
            (map_data for map_data in maps if map_data["name"] == map_name),
            None,
        )

        if selected_map is None:
            raise ValueError(f"Map not found in catalog: {map_name}")

        self.zones_panel.setToolTip("")
        self._wave_entries.clear()
        self.wave_selector.setCurrentIndex(0)

        self._zone_catalog = {
            zone["id"]: zone
            for zone in selected_map["zones"]
        }

        self._available_zones = tuple(
            zone["name"].upper()
            for zone in selected_map["zones"]
        )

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
            row.zone_label.setText(
                entry[0] if entry is not None else "—"
            )

            variant_label = ""

            if entry is not None:
                zone_id = _catalog_identifier(entry[0])
                zone_data = self._zone_catalog.get(zone_id, {})

                if zone_data.get("spawn_variants"):
                    if entry[1]:
                        variant_name = re.sub(
                            rf"\b{re.escape(entry[0])}\b",
                            "",
                            entry[1],
                            flags=re.IGNORECASE,
                        )
                        variant_name = " ".join(variant_name.split()).upper()
                        variant_label = (
                            f" ({variant_name})" if variant_name else ""
                        )
                    else:
                        variant_label = " (??)"

            row.variant_label.setText(variant_label)
            row.set_has_entry(entry is not None)

            row.up_button.setEnabled(entry is not None and index > 0)
            row.down_button.setEnabled(
                entry is not None and index < len(entries) - 1
            )
            row.remove_button.setEnabled(entry is not None)

        has_empty_slot = any(entry is None for entry in entries)

        for button in self.zone_buttons:
            button.setEnabled(
                bool(self._available_zones) and has_empty_slot
            )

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
