"""Text-editing rules for the expression line, independent of Qt.

The UI's line edit handles ordinary cursor movement and deletion itself; the
functions here implement the calculator-specific edits so they can be tested
directly.
"""

from __future__ import annotations

from .engine.lexer import MINUS_SIGNS

MINUS = "\u2212"

#: Keyboard characters normalised to the symbols shown on the keypad.
KEYBOARD_SUBSTITUTIONS: dict[str, str] = {
    "*": "\u00d7",
    "/": "\u00f7",
    "-": MINUS,
}

#: Snippets that operate on a preceding value. Typed straight after a result,
#: they continue the calculation from ``Ans``.
_CONTINUATION_PREFIXES = ("+", MINUS, "-", "\u00d7", "*", "\u00f7", "/", "^", "!", "\u00b2", " mod", "%")

_OPERATOR_CHARS = set("+\u00d7*\u00f7/^(,%") | set(MINUS_SIGNS)


def ends_with_digit(text: str) -> bool:
    """True if *text* ends in an ASCII digit (not ``²``)."""
    return bool(text) and "0" <= text[-1] <= "9"


def normalize_typed(text: str) -> str:
    """Map keyboard characters to their display symbols (``*`` → ``×``)."""
    return "".join(KEYBOARD_SUBSTITUTIONS.get(ch, ch) for ch in text)


def continues_previous(snippet: str) -> bool:
    """True if *snippet* needs a left operand (e.g. ``+`` or ``²``)."""
    return snippet.startswith(_CONTINUATION_PREFIXES)


def insert_snippet(text: str, sel_start: int, sel_end: int, before: str, after: str = "") -> tuple[str, int]:
    """Insert *before* at the cursor, replacing any selection.

    When *after* is given and text is selected, the selection is wrapped
    instead: selecting ``30`` and pressing *sin* yields ``sin(30)``. Returns the new text and the
    new cursor position.
    """
    start, end = sorted((sel_start, sel_end))
    selected = text[start:end]
    if selected and after:
        replacement = before + selected + after
    else:
        replacement = before
    new_text = text[:start] + replacement + text[end:]
    return new_text, start + len(replacement)


def balance_brackets(text: str) -> str:
    """Append the closing brackets the user left out (``sin(30`` → ``sin(30)``)."""
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(depth - 1, 0)
    return text + ")" * depth


def toggle_sign(text: str, cursor: int) -> tuple[str, int]:
    """Negate the number at (or just left of) the cursor.

    If that number already has a unary minus, it is removed; otherwise a minus
    sign is inserted before it. With no number at the cursor a minus sign is
    inserted at the cursor. Returns the new text and cursor position.
    """
    start, end = _number_bounds(text, cursor)
    if start == end:
        return text[:cursor] + MINUS + text[cursor:], cursor + 1

    sign_index = start - 1
    while sign_index >= 0 and text[sign_index] == " ":
        sign_index -= 1
    if sign_index >= 0 and text[sign_index] in MINUS_SIGNS and _is_unary_position(text, sign_index):
        return text[:sign_index] + text[sign_index + 1 :], cursor - 1
    return text[:start] + MINUS + text[start:], cursor + 1


def _is_ascii_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def _is_number_char(ch: str) -> bool:
    return _is_ascii_digit(ch) or ch in ".E"


def _number_bounds(text: str, cursor: int) -> tuple[int, int]:
    """Bounds of the numeric literal touching the cursor, or (cursor, cursor)."""
    cursor = max(0, min(cursor, len(text)))
    start = cursor
    while start > 0 and _is_number_char(text[start - 1]):
        start -= 1
    end = cursor
    while end < len(text) and _is_number_char(text[end]):
        end += 1
    if start == end or not any(_is_ascii_digit(ch) for ch in text[start:end]):
        return cursor, cursor
    return start, end


def _is_unary_position(text: str, index: int) -> bool:
    """True if the minus sign at *index* is a sign rather than subtraction."""
    j = index - 1
    while j >= 0 and text[j] == " ":
        j -= 1
    return j < 0 or text[j] in _OPERATOR_CHARS or text[j - 2 : j + 1] == "mod"
