"""Tests for memory, history, the session object, formatting and editing rules."""

from __future__ import annotations

import pytest

from scicalc.editing import (
    balance_brackets,
    continues_previous,
    insert_snippet,
    normalize_typed,
    toggle_sign,
)
from scicalc.engine import AngleMode, DivisionByZeroError, evaluate, format_number
from scicalc.history import History, HistoryEntry
from scicalc.memory import Memory
from scicalc.session import CalculatorSession

# --- memory -----------------------------------------------------------------


def test_memory_starts_empty() -> None:
    memory = Memory()
    assert not memory.is_set
    assert memory.recall() == 0


def test_memory_add_and_subtract() -> None:
    memory = Memory()
    assert memory.add(5) == 5
    assert memory.add(2.5) == 7.5
    assert memory.subtract(10) == -2.5
    assert memory.recall() == -2.5
    assert memory.is_set


def test_memory_subtract_from_empty() -> None:
    memory = Memory()
    memory.subtract(4)
    assert memory.recall() == -4


def test_memory_clear() -> None:
    memory = Memory()
    memory.add(3)
    memory.clear()
    assert not memory.is_set
    assert memory.recall() == 0


def test_memory_store_replaces() -> None:
    memory = Memory()
    memory.add(3)
    memory.store(9)
    assert memory.recall() == 9


def test_memory_rejects_non_finite() -> None:
    memory = Memory()
    with pytest.raises(ValueError):
        memory.add(float("inf"))
    assert not memory.is_set


def test_memory_value_set_to_zero_is_still_set() -> None:
    memory = Memory()
    memory.add(2)
    memory.subtract(2)
    assert memory.is_set
    assert memory.recall() == 0


# --- history ------------------------------------------------------------------


def _entry(expression: str, value: float) -> HistoryEntry:
    return HistoryEntry(expression, value, format_number(value), AngleMode.DEG)


def test_history_newest_first() -> None:
    history = History()
    history.add(_entry("1+1", 2))
    history.add(_entry("2+2", 4))
    assert len(history) == 2
    assert history[0].expression == "2+2"
    assert history.latest is not None and history.latest.value == 4
    assert [e.value for e in history] == [4, 2]


def test_history_capacity_drops_oldest() -> None:
    history = History(capacity=3)
    for i in range(5):
        history.add(_entry(str(i), i))
    assert len(history) == 3
    assert [e.value for e in history] == [4, 3, 2]


def test_history_clear() -> None:
    history = History()
    history.add(_entry("1", 1))
    history.clear()
    assert len(history) == 0
    assert history.latest is None


def test_history_rejects_bad_capacity() -> None:
    with pytest.raises(ValueError):
        History(capacity=0)


# --- session ---------------------------------------------------------------------


def test_session_records_successful_calculations() -> None:
    session = CalculatorSession()
    result = session.calculate("2+3")
    assert result.value == 5 and result.display == "5"
    assert session.ans == 5
    entry = session.history[0]
    assert (entry.expression, entry.display, entry.angle_mode) == ("2+3", "5", AngleMode.DEG)


def test_session_does_not_record_failures() -> None:
    session = CalculatorSession()
    session.calculate("7")
    with pytest.raises(DivisionByZeroError):
        session.calculate("1/0")
    assert len(session.history) == 1
    assert session.ans == 7


def test_session_preview_has_no_side_effects() -> None:
    session = CalculatorSession()
    assert session.preview("6*7").value == 42
    assert len(session.history) == 0
    assert session.ans == 0


def test_session_ans_chains() -> None:
    session = CalculatorSession()
    session.calculate("10")
    session.calculate("Ans*3")
    assert session.calculate("Ans+Ans").value == 60


def test_session_angle_mode_toggle() -> None:
    session = CalculatorSession(angle_mode=AngleMode.DEG)
    assert session.calculate("sin(90)").value == pytest.approx(1)
    assert session.toggle_angle_mode() is AngleMode.RAD
    assert session.calculate("sin(pi/2)").value == pytest.approx(1)
    assert session.history[0].angle_mode is AngleMode.RAD
    assert session.toggle_angle_mode() is AngleMode.DEG


def test_session_memory_operations() -> None:
    session = CalculatorSession()
    session.memory_add(session.calculate("2^5").value)
    session.memory_subtract(2)
    assert session.memory_recall().value == 30
    assert session.memory_recall().display == "30"
    session.memory_clear()
    assert not session.memory.is_set


# --- formatting --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, "0"),
        (-0.0, "0"),
        (5.0, "5"),
        (-5.0, "\u22125"),
        (0.1 + 0.2, "0.3"),
        (1 / 3, "0.333333333333"),
        (2 / 3, "0.666666666667"),
        (123456789012.0, "123456789012"),
        (1e12, "1E12"),
        (6.02214076e23, "6.02214076E23"),
        (1.5e-7, "1.5E\u22127"),
        (0.0001, "0.0001"),
        (0.00001, "1E\u22125"),
        (3.14159265358979, "3.14159265359"),
    ],
)
def test_format_number(value: float, expected: str) -> None:
    assert format_number(value) == expected


@pytest.mark.parametrize("value", [1 / 7, -2.5e-9, 6.02214076e23, 123.456, -1e15])
def test_formatted_numbers_can_be_parsed_back(value: float) -> None:
    text = format_number(value)
    assert evaluate(text) == pytest.approx(value, rel=1e-11)


def test_format_rejects_non_finite() -> None:
    with pytest.raises(ValueError):
        format_number(float("nan"))


# --- editing rules ------------------------------------------------------------------------


def test_normalize_typed() -> None:
    assert normalize_typed("2*3/4-1") == "2\u00d73\u00f74\u22121"


@pytest.mark.parametrize("snippet", ["+", "\u2212", "\u00d7", "\u00f7", "^", "!", "\u00b2", " mod ", "^(\u22121)"])
def test_continuation_snippets(snippet: str) -> None:
    assert continues_previous(snippet)


@pytest.mark.parametrize("snippet", ["7", "sin(", "(", "\u03c0", "Ans", "."])
def test_non_continuation_snippets(snippet: str) -> None:
    assert not continues_previous(snippet)


def test_insert_snippet_at_cursor() -> None:
    assert insert_snippet("2+3", 1, 1, "0") == ("20+3", 2)


def test_insert_snippet_wraps_selection() -> None:
    assert insert_snippet("30+1", 0, 2, "sin(", ")") == ("sin(30)+1", 7)


def test_insert_snippet_replaces_selection_without_wrap() -> None:
    assert insert_snippet("123", 0, 3, "4") == ("4", 1)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("sin(30", "sin(30)"), ("((1+2", "((1+2))"), ("2+3", "2+3"), ("2)+(3", "2)+(3)")],
)
def test_balance_brackets(text: str, expected: str) -> None:
    assert balance_brackets(text) == expected


@pytest.mark.parametrize(
    ("text", "cursor", "expected_text", "expected_cursor"),
    [
        ("5", 1, "\u22125", 2),
        ("\u22125", 2, "5", 1),
        ("2+35", 4, "2+\u221235", 5),
        ("2+\u221235", 5, "2+35", 4),
        ("2\u22123", 3, "2\u2212\u22123", 4),  # binary minus stays, sign is added
        ("2\u00d7\u22123", 3, "2\u00d73", 2),
        ("", 0, "\u2212", 1),
        ("1.5E3", 5, "\u22121.5E3", 6),
        ("sin(", 4, "sin(\u2212", 5),
    ],
)
def test_toggle_sign(text: str, cursor: int, expected_text: str, expected_cursor: int) -> None:
    assert toggle_sign(text, cursor) == (expected_text, expected_cursor)
