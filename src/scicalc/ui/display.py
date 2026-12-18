"""The display: annunciator row, editable expression line and result line."""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics, QKeyEvent, QMouseEvent, QResizeEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..engine import AngleMode
from .theme import Fonts, Palette


def _font(family: str, fallbacks: list[str], px: int, weight: QFont.Weight) -> QFont:
    font = QFont(family)
    font.setFamilies([family, *fallbacks])
    font.setPixelSize(px)
    font.setWeight(weight)
    return font


def mono_font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    return _font(Fonts.MONO, Fonts.MONO_FALLBACKS, px, weight)


def sans_font(px: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    return _font(Fonts.SANS, Fonts.SANS_FALLBACKS, px, weight)


class ExpressionEdit(QLineEdit):
    """Line edit that hands calculator keys to the window instead of editing.

    Plain cursor movement, selection, deletion, copy and paste keep their
    native behaviour.
    """

    evaluate_requested = Signal()
    clear_requested = Signal()
    history_step = Signal(int)  # +1 older, -1 newer
    text_typed = Signal(str)
    #: Emitted when the user edits or moves the cursor with native line-edit
    #: behaviour (arrows, backspace, mouse), so the window can leave the
    #: "result just shown" state.
    native_edit = Signal()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt API
        self.native_edit.emit()
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt API
        key = event.key()
        mods = event.modifiers()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.evaluate_requested.emit()
            return
        if key == Qt.Key.Key_Escape:
            self.clear_requested.emit()
            return
        if key == Qt.Key.Key_Up:
            self.history_step.emit(1)
            return
        if key == Qt.Key.Key_Down:
            self.history_step.emit(-1)
            return
        text = event.text()
        has_command_modifier = bool(mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier))
        if text and text.isprintable() and not has_command_modifier:
            if text == "=":
                self.evaluate_requested.emit()
            else:
                self.text_typed.emit(text)
            return
        self.native_edit.emit()
        super().keyPressEvent(event)


class ResultState(Enum):
    EMPTY = "empty"
    PREVIEW = "preview"
    FINAL = "final"
    ERROR = "error"


class ResultLabel(QLabel):
    """Right-aligned result line that shrinks its type to fit long numbers."""

    MAX_PX = 44
    MIN_PX = 22
    ERROR_PX = 17

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Result")
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self.MAX_PX + 14)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.state = ResultState.EMPTY
        self._raw = ""

    def show_result(self, text: str, state: ResultState) -> None:
        self.state = state
        self._raw = text
        color = {
            ResultState.EMPTY: Palette.TEXT_FAINT,
            ResultState.PREVIEW: Palette.TEXT_FAINT,
            ResultState.FINAL: Palette.TEXT_STRONG,
            ResultState.ERROR: Palette.ERROR,
        }[state]
        self.setStyleSheet(f"color: {color}; background: transparent;")
        self.setText(text)
        self._fit()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt API
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        if self.state is ResultState.ERROR:
            self.setFont(sans_font(self.ERROR_PX, QFont.Weight.Medium))
            return
        weight = QFont.Weight.Medium if self.state is ResultState.FINAL else QFont.Weight.Normal
        available = max(10, self.width() - 4)
        px = self.MAX_PX if self.state is ResultState.FINAL else 30
        while px > self.MIN_PX:
            if QFontMetrics(mono_font(px, weight)).horizontalAdvance(self._raw) <= available:
                break
            px -= 1
        self.setFont(mono_font(px, weight))


class Display(QFrame):
    angle_mode_selected = Signal(object)  # AngleMode
    history_toggled = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Display")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 10)
        layout.setSpacing(2)

        # Annunciator row -------------------------------------------------
        row = QHBoxLayout()
        row.setSpacing(2)
        small = sans_font(11, QFont.Weight.Medium)
        small.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.8)

        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self.mode_buttons: dict[AngleMode, QPushButton] = {}
        for mode in (AngleMode.DEG, AngleMode.RAD):
            button = QPushButton(mode.value, self)
            button.setObjectName("ModeButton")
            button.setCheckable(True)
            button.setFont(small)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setToolTip("Angle unit  (Ctrl+D)")
            button.clicked.connect(lambda _c=False, m=mode: self.angle_mode_selected.emit(m))
            self._mode_group.addButton(button)
            self.mode_buttons[mode] = button
            row.addWidget(button)

        row.addSpacing(10)
        self.memory_indicator = QLabel("M", self)
        self.memory_indicator.setObjectName("Annunciator")
        self.memory_indicator.setFont(small)
        self.memory_indicator.setToolTip("A value is stored in memory")
        row.addWidget(self.memory_indicator)
        row.addStretch(1)

        self.history_button = QPushButton("HISTORY", self)
        self.history_button.setObjectName("TextButton")
        self.history_button.setCheckable(True)
        self.history_button.setFont(small)
        self.history_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.history_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.history_button.setToolTip("Show or hide history  (Ctrl+H)")
        self.history_button.toggled.connect(self.history_toggled.emit)
        row.addWidget(self.history_button)
        layout.addLayout(row)

        # Expression and result ---------------------------------------------
        layout.addSpacing(6)
        self.expression = ExpressionEdit(self)
        self.expression.setObjectName("Expression")
        self.expression.setFont(mono_font(24))
        self.expression.setPlaceholderText("0")
        self.expression.setAccessibleName("Expression")
        self.expression.setFrame(False)
        self.expression.setMinimumHeight(38)
        layout.addWidget(self.expression)

        self.result = ResultLabel(self)
        self.result.setAccessibleName("Result")
        layout.addWidget(self.result)

        self.set_memory_indicator(False)

    def set_angle_mode(self, mode: AngleMode) -> None:
        self.mode_buttons[mode].setChecked(True)

    def set_memory_indicator(self, active: bool) -> None:
        self.memory_indicator.setProperty("active", active)
        # Re-polish so the [active="true"] selector is re-evaluated.
        self.memory_indicator.style().unpolish(self.memory_indicator)
        self.memory_indicator.style().polish(self.memory_indicator)
