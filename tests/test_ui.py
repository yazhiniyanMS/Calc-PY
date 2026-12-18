"""Interface tests: keypad clicks, keyboard input, memory, history, layout.

These drive the real widgets with pytest-qt on the offscreen platform.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")
pytest.importorskip("pytestqt")

from PySide6.QtCore import Qt  # noqa: E402

from scicalc.engine import AngleMode  # noqa: E402
from scicalc.ui.app import create_application  # noqa: E402
from scicalc.ui.display import ResultState  # noqa: E402
from scicalc.ui.keypad import NUMERIC_ROWS, SCIENTIFIC_ROWS  # noqa: E402
from scicalc.ui.main_window import MainWindow  # noqa: E402


@pytest.fixture
def window(qtbot):  # type: ignore[no-untyped-def]
    create_application([])
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    qtbot.waitExposed(win)
    return win


def press(qtbot, window: MainWindow, *key_ids: str) -> None:  # type: ignore[no-untyped-def]
    for key_id in key_ids:
        qtbot.mouseClick(window.keypad.keys[key_id], Qt.MouseButton.LeftButton)


def result_text(window: MainWindow) -> str:
    return window.display.result.text()


def test_every_key_is_unique_and_wired(window: MainWindow) -> None:
    ids = [spec.key_id for row in SCIENTIFIC_ROWS + NUMERIC_ROWS for spec in row]
    assert len(ids) == len(set(ids))
    assert set(window.keypad.keys) == set(ids)
    for row in SCIENTIFIC_ROWS + NUMERIC_ROWS:
        for spec in row:
            assert (spec.insert is None) != (spec.command is None), spec.key_id


def test_groups_have_aligned_rows() -> None:
    assert len(SCIENTIFIC_ROWS) == len(NUMERIC_ROWS) == 5
    assert all(len(row) == 6 for row in SCIENTIFIC_ROWS)
    assert all(len(row) == 4 for row in NUMERIC_ROWS)


def test_keypad_arithmetic(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    press(qtbot, window, "1", "2", "add", "3", "multiply", "4", "equals")
    assert result_text(window) == "24"
    assert window.display.result.state is ResultState.FINAL


def test_keypad_scientific_function(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    window.set_angle_mode(AngleMode.DEG)
    press(qtbot, window, "sin", "3", "0", "equals")  # closing bracket is added
    assert window.editor.text() == "sin(30)"
    assert result_text(window) == "0.5"


def test_keyboard_entry_and_enter(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "2*(3+4)")
    assert window.editor.text() == "2\u00d7(3+4)"
    qtbot.keyClick(window.editor, Qt.Key.Key_Return)
    assert result_text(window) == "14"


def test_equals_key_on_keyboard(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "9/4=")
    assert result_text(window) == "2.25"


def test_live_preview(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "sqrt(81")
    assert result_text(window) == "9"
    assert window.display.result.state is ResultState.PREVIEW
    assert len(window.session.history) == 0


def test_error_display(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "1/0")
    qtbot.keyClick(window.editor, Qt.Key.Key_Return)
    assert result_text(window) == "Division by zero"
    assert window.display.result.state is ResultState.ERROR
    assert len(window.session.history) == 0


def test_syntax_error_moves_cursor(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "2+3)+1")
    qtbot.keyClick(window.editor, Qt.Key.Key_Return)
    assert window.display.result.state is ResultState.ERROR
    assert window.editor.cursorPosition() == 3


def test_backspace_and_clear(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "123")
    press(qtbot, window, "backspace")
    assert window.editor.text() == "12"
    qtbot.keyClick(window.editor, Qt.Key.Key_Backspace)
    assert window.editor.text() == "1"
    press(qtbot, window, "clear")
    assert window.editor.text() == ""
    qtbot.keyClicks(window.editor, "55")
    qtbot.keyClick(window.editor, Qt.Key.Key_Escape)
    assert window.editor.text() == ""


def test_editing_in_the_middle(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "2+4")
    qtbot.keyClick(window.editor, Qt.Key.Key_Left)
    qtbot.keyClick(window.editor, Qt.Key.Key_Left)
    press(qtbot, window, "3")
    assert window.editor.text() == "23+4"
    qtbot.keyClick(window.editor, Qt.Key.Key_Return)
    assert result_text(window) == "27"


def test_function_wraps_selection(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "16")
    window.editor.selectAll()
    press(qtbot, window, "sqrt")
    assert window.editor.text() == "\u221a(16)"


def test_operator_after_result_continues_from_ans(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "5*5=")
    press(qtbot, window, "add", "1", "equals")
    assert window.editor.text() == "Ans+1"
    assert result_text(window) == "26"


def test_digit_after_result_starts_fresh(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "5*5=")
    press(qtbot, window, "7")
    assert window.editor.text() == "7"


def test_toggle_sign_key(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    press(qtbot, window, "8", "negate")
    assert window.editor.text() == "\u22128"
    press(qtbot, window, "negate")
    assert window.editor.text() == "8"


def test_exponent_and_e_keys(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    press(qtbot, window, "2", "exp", "3", "equals")
    assert window.editor.text() == "2E3"
    assert result_text(window) == "2000"
    press(qtbot, window, "2", "e", "equals")
    assert window.editor.text() == "2\u00d7e"


def test_angle_mode_controls(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    window.set_angle_mode(AngleMode.DEG)
    press(qtbot, window, "drg")
    assert window.session.angle_mode is AngleMode.RAD
    assert window.display.mode_buttons[AngleMode.RAD].isChecked()
    qtbot.mouseClick(window.display.mode_buttons[AngleMode.DEG], Qt.MouseButton.LeftButton)
    assert window.session.angle_mode is AngleMode.DEG
    qtbot.keyClick(window.editor, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)
    assert window.session.angle_mode is AngleMode.RAD


def test_angle_mode_changes_result(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    window.set_angle_mode(AngleMode.DEG)
    qtbot.keyClicks(window.editor, "cos(180)=")
    assert result_text(window) == "\u22121"
    window.set_angle_mode(AngleMode.RAD)
    qtbot.keyClicks(window.editor, "cos(pi)=")
    assert result_text(window) == "\u22121"


def test_memory_keys(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    assert window.display.memory_indicator.property("active") is False
    qtbot.keyClicks(window.editor, "6*7")
    press(qtbot, window, "mplus")
    assert window.session.memory.recall() == 42
    assert window.display.memory_indicator.property("active") is True
    qtbot.keyClicks(window.editor, "2")
    press(qtbot, window, "mminus")
    assert window.session.memory.recall() == 40
    press(qtbot, window, "clear", "mr", "add", "2", "equals")
    assert result_text(window) == "42"
    press(qtbot, window, "mc")
    assert not window.session.memory.is_set
    assert window.display.memory_indicator.property("active") is False


def test_memory_plus_uses_last_result(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "10/4=")
    press(qtbot, window, "mplus")
    assert window.session.memory.recall() == 2.5


def test_negative_memory_recall_is_bracketed(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    window.session.memory.store(-5)
    press(qtbot, window, "2", "mr")
    assert window.editor.text() == "2(\u22125)"


def test_memory_add_with_invalid_expression(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "1/0")
    press(qtbot, window, "mplus")
    assert window.display.result.state is ResultState.ERROR
    assert not window.session.memory.is_set


def test_history_panel_and_recall(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    qtbot.keyClicks(window.editor, "1+1=")
    qtbot.keyClicks(window.editor, "2+2=")
    assert window.history_panel.model.rowCount() == 2
    assert window.history_panel.model.item(0).text() == "2+2 = 4"

    press(qtbot, window, "clear")
    qtbot.keyClick(window.editor, Qt.Key.Key_Up)
    assert window.editor.text() == "2+2"
    qtbot.keyClick(window.editor, Qt.Key.Key_Up)
    assert window.editor.text() == "1+1"
    qtbot.keyClick(window.editor, Qt.Key.Key_Down)
    qtbot.keyClick(window.editor, Qt.Key.Key_Down)
    assert window.editor.text() == ""

    index = window.history_panel.model.index(1, 0)
    window.history_panel.list.clicked.emit(index)
    assert window.editor.text() == "1+1"

    window.history_panel.clear_button.click()
    assert window.history_panel.model.rowCount() == 0
    assert len(window.session.history) == 0


def test_history_toggle(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    assert window.history_panel.isVisible()
    qtbot.keyClick(window.editor, Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier)
    assert not window.history_panel.isVisible()
    window.display.history_button.click()
    assert window.history_panel.isVisible()


def test_responsive_layout(qtbot, window: MainWindow) -> None:  # type: ignore[no-untyped-def]
    window.display.history_button.setChecked(False)
    window.resize(1000, 620)
    qtbot.wait(20)
    assert window.keypad.is_wide
    window.resize(420, 720)
    qtbot.wait(20)
    assert not window.keypad.is_wide
