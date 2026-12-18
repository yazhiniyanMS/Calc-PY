"""Main window: wires the keypad, display and history panel to the session."""

from __future__ import annotations

from PySide6.QtGui import QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from ..editing import (
    balance_brackets,
    continues_previous,
    ends_with_digit,
    insert_snippet,
    normalize_typed,
    toggle_sign,
)
from ..engine import AngleMode, CalculatorError, format_number
from ..history import HistoryEntry
from ..session import CalculatorSession
from .display import Display, ExpressionEdit, ResultState
from .history_panel import HistoryPanel
from .keypad import Keypad
from .keys import Command, KeySpec
from .theme import Metrics


class MainWindow(QMainWindow):
    def __init__(self, session: CalculatorSession | None = None, show_history: bool = True) -> None:
        super().__init__()
        self.session = session or CalculatorSession()
        self.setWindowTitle("Scientific Calculator")

        #: True right after a result is shown: the next digit starts a new
        #: expression, the next operator continues from Ans.
        self._showing_result = False
        #: Position while stepping through history with Up/Down (-1 = draft).
        self._history_index = -1
        self._draft = ""

        root = QWidget(self)
        root.setObjectName("Root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        column = QWidget(root)
        column_layout = QVBoxLayout(column)
        m = Metrics.MARGIN
        column_layout.setContentsMargins(m, m, m, m)
        column_layout.setSpacing(14)
        self.display = Display(column)
        self.keypad = Keypad(column)
        column_layout.addWidget(self.display)
        column_layout.addWidget(self.keypad, 1)
        outer.addWidget(column, 1)

        self.history_panel = HistoryPanel(root)
        outer.addWidget(self.history_panel)
        self.setCentralWidget(root)

        self._connect()
        self.display.set_angle_mode(self.session.angle_mode)
        self.display.history_button.setChecked(show_history)
        self.history_panel.setVisible(show_history)
        self.setMinimumSize(400, 600)
        self.resize(1000 if show_history else 730, 600)
        self.editor.setFocus()

    @property
    def editor(self) -> ExpressionEdit:
        return self.display.expression

    # -- wiring ----------------------------------------------------------------
    def _connect(self) -> None:
        self.keypad.key_activated.connect(self.activate_key)
        ed = self.editor
        ed.evaluate_requested.connect(self.evaluate)
        ed.clear_requested.connect(self.clear_all)
        ed.text_typed.connect(self.type_text)
        ed.history_step.connect(self.step_history)
        ed.native_edit.connect(self._leave_result_state)
        ed.textChanged.connect(self._update_preview)
        self.display.angle_mode_selected.connect(self.set_angle_mode)
        self.display.history_toggled.connect(self.set_history_visible)
        self.history_panel.entry_selected.connect(self.load_history_entry)
        self.history_panel.clear_requested.connect(self.clear_history)

        shortcuts = {
            "Ctrl+D": self.toggle_angle_mode,
            "Ctrl+H": self.display.history_button.toggle,
            "F9": lambda: self.run_command(Command.TOGGLE_SIGN),
        }
        for sequence, slot in shortcuts.items():
            QShortcut(QKeySequence(sequence), self, slot)

    # -- input -----------------------------------------------------------------
    def activate_key(self, spec: KeySpec) -> None:
        if spec.command is not None:
            self.run_command(spec.command)
        elif spec.insert is not None:
            self.insert(spec.insert, spec.wrap)
        self.editor.setFocus()

    def type_text(self, text: str) -> None:
        """Handle printable text typed on the physical keyboard."""
        self.keypad.flash_for_text(text)
        self.insert(normalize_typed(text))

    def insert(self, snippet: str, wrap: str = "") -> None:
        self._begin_input(continues_previous(snippet))
        ed = self.editor
        if ed.hasSelectedText():
            start = ed.selectionStart()
            end = start + len(ed.selectedText())
        else:
            start = end = ed.cursorPosition()
        text, cursor = insert_snippet(ed.text(), start, end, snippet, wrap)
        self._set_text(text, cursor)

    def _begin_input(self, continues: bool) -> None:
        """Leave the result state: continue from Ans, or start afresh."""
        if not self._showing_result:
            return
        self._showing_result = False
        self._set_text("Ans" if continues else "")

    def _leave_result_state(self) -> None:
        self._showing_result = False
        self._history_index = -1

    def _set_text(self, text: str, cursor: int | None = None) -> None:
        self.editor.setText(text)
        self.editor.setCursorPosition(len(text) if cursor is None else cursor)

    def _char_before_cursor(self) -> str:
        pos = self.editor.cursorPosition()
        return self.editor.text()[pos - 1] if pos > 0 else ""

    # -- commands ----------------------------------------------------------------
    def run_command(self, command: Command) -> None:
        handlers = {
            Command.EVALUATE: self.evaluate,
            Command.CLEAR: self.clear_all,
            Command.BACKSPACE: self.backspace,
            Command.TOGGLE_SIGN: self.toggle_sign,
            Command.EXPONENT: self.insert_exponent,
            Command.CONSTANT_E: self.insert_e,
            Command.MEMORY_CLEAR: self.memory_clear,
            Command.MEMORY_RECALL: self.memory_recall,
            Command.MEMORY_ADD: lambda: self.memory_apply(add=True),
            Command.MEMORY_SUBTRACT: lambda: self.memory_apply(add=False),
            Command.TOGGLE_ANGLE: self.toggle_angle_mode,
        }
        handlers[command]()

    def evaluate(self) -> None:
        self.keypad.flash("equals")
        expression = self.editor.text().strip()
        if not expression:
            return
        balanced = balance_brackets(expression)
        try:
            result = self.session.calculate(balanced)
        except CalculatorError as error:
            self._show_error(error)
            return
        self._history_index = -1
        self._set_text(balanced)
        self._show_final(result.display)
        self._refresh_history()

    def clear_all(self) -> None:
        self.keypad.flash("clear")
        self._showing_result = False
        self._history_index = -1
        self.editor.clear()
        self.display.result.show_result("", ResultState.EMPTY)

    def backspace(self) -> None:
        self._leave_result_state()
        self.editor.backspace()

    def toggle_sign(self) -> None:
        if self._showing_result:
            self._showing_result = False
            self._set_text(format_number(self.session.ans))
        text, cursor = toggle_sign(self.editor.text(), self.editor.cursorPosition())
        self._set_text(text, cursor)

    def insert_exponent(self) -> None:
        self._begin_input(continues=False)
        before = self._char_before_cursor()
        self.insert("E" if ends_with_digit(before) or before == "." else "1E")

    def insert_e(self) -> None:
        self._begin_input(continues=False)
        # Directly after a digit an 'e' would read as an exponent (2e3 = 2000),
        # so make the multiplication explicit.
        self.insert("\u00d7e" if ends_with_digit(self._char_before_cursor()) else "e")

    def set_angle_mode(self, mode: AngleMode) -> None:
        self.session.angle_mode = mode
        self.display.set_angle_mode(mode)
        if not self._showing_result:
            self._update_preview()

    def toggle_angle_mode(self) -> None:
        self.set_angle_mode(AngleMode.RAD if self.session.angle_mode is AngleMode.DEG else AngleMode.DEG)

    # -- memory ------------------------------------------------------------------
    def memory_apply(self, add: bool) -> None:
        """M+ / M−: apply the current expression's value (or Ans) to memory."""
        expression = self.editor.text().strip()
        if expression and not self._showing_result:
            try:
                value = self.session.preview(balance_brackets(expression)).value
            except CalculatorError as error:
                self._show_error(error)
                return
        else:
            value = self.session.ans
        if add:
            self.session.memory_add(value)
        else:
            self.session.memory_subtract(value)
        self.display.set_memory_indicator(self.session.memory.is_set)
        self._show_final(format_number(value))

    def memory_recall(self) -> None:
        recalled = self.session.memory_recall()
        snippet = recalled.display
        if recalled.value < 0:
            snippet = f"({snippet})"
        self.insert(snippet)

    def memory_clear(self) -> None:
        self.session.memory_clear()
        self.display.set_memory_indicator(False)

    # -- history -----------------------------------------------------------------
    def step_history(self, step: int) -> None:
        entries = list(self.session.history)
        if not entries:
            return
        if self._history_index == -1:
            self._draft = self.editor.text()
        index = max(-1, min(len(entries) - 1, self._history_index + step))
        self._showing_result = False
        self._history_index = index
        self._set_text(self._draft if index == -1 else entries[index].expression)

    def load_history_entry(self, entry: HistoryEntry) -> None:
        self._showing_result = False
        self._history_index = -1
        self._set_text(entry.expression)
        self.editor.setFocus()

    def clear_history(self) -> None:
        self.session.history.clear()
        self._history_index = -1
        self._refresh_history()

    def set_history_visible(self, visible: bool) -> None:
        self.history_panel.setVisible(visible)
        self._update_layout_mode()
        self.editor.setFocus()

    def _refresh_history(self) -> None:
        self.history_panel.set_entries(list(self.session.history))

    # -- display -------------------------------------------------------------------
    def _show_final(self, text: str) -> None:
        self._showing_result = True
        self.display.result.show_result(text, ResultState.FINAL)

    def _show_error(self, error: CalculatorError) -> None:
        self._showing_result = False
        self.display.result.show_result(error.message, ResultState.ERROR)
        if error.position is not None:
            self.editor.setCursorPosition(min(error.position, len(self.editor.text())))

    def _update_preview(self) -> None:
        if self._showing_result:
            return
        expression = self.editor.text().strip()
        result = self.display.result
        if not expression:
            result.show_result("", ResultState.EMPTY)
            return
        try:
            preview = self.session.preview(balance_brackets(expression))
        except CalculatorError:
            result.show_result("", ResultState.EMPTY)
            return
        result.show_result(preview.display, ResultState.PREVIEW)

    # -- layout ----------------------------------------------------------------------
    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt API
        super().resizeEvent(event)
        self._update_layout_mode()

    def _update_layout_mode(self) -> None:
        width = self.width() - 2 * Metrics.MARGIN
        if self.history_panel.isVisible():
            width -= Metrics.HISTORY_WIDTH
        self.keypad.set_wide(width >= Metrics.WIDE_LAYOUT_MIN_WIDTH)
