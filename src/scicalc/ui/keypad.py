"""The two key groups (scientific and numeric) and their responsive layout."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QBoxLayout, QGridLayout, QWidget

from ..editing import MINUS
from .keys import Command, Key, KeySpec
from .theme import KeyRole, Metrics

R = KeyRole


def _fn(key_id: str, label: str, name: str, tooltip: str, sup: str = "") -> KeySpec:
    return KeySpec(key_id, label, R.FUNCTION, insert=f"{name}(", wrap=")", superscript=sup, tooltip=tooltip)


# Scientific group, 6 x 5. Families share columns: sin/cos/tan sit above their
# inverses and hyperbolic forms; roots and powers share a column pair.
SCIENTIFIC_ROWS: list[list[KeySpec]] = [
    [
        KeySpec("mc", "MC", R.MEMORY, command=Command.MEMORY_CLEAR, tooltip="Memory clear"),
        KeySpec("mr", "MR", R.MEMORY, command=Command.MEMORY_RECALL, tooltip="Memory recall"),
        KeySpec("mplus", "M+", R.MEMORY, command=Command.MEMORY_ADD, tooltip="Add to memory"),
        KeySpec("mminus", "M\u2212", R.MEMORY, command=Command.MEMORY_SUBTRACT, tooltip="Subtract from memory"),
        KeySpec("lparen", "(", R.FUNCTION, insert="(", keyboard=("(",)),
        KeySpec("rparen", ")", R.FUNCTION, insert=")", keyboard=(")",)),
    ],
    [
        _fn("sin", "sin", "sin", "Sine"),
        _fn("cos", "cos", "cos", "Cosine"),
        _fn("tan", "tan", "tan", "Tangent"),
        _fn("ln", "ln", "ln", "Natural logarithm"),
        _fn("log", "log", "log", "Base-10 logarithm  (log(x, b) for base b)"),
        KeySpec("mod", "mod", R.FUNCTION, insert=" mod ", tooltip="Modulo  (%)", keyboard=("%",)),
    ],
    [
        _fn("asin", "sin", "asin", "Inverse sine", sup="\u22121"),
        _fn("acos", "cos", "acos", "Inverse cosine", sup="\u22121"),
        _fn("atan", "tan", "atan", "Inverse tangent", sup="\u22121"),
        KeySpec("sqrt", "\u221ax", R.FUNCTION, insert="\u221a(", wrap=")", tooltip="Square root"),
        KeySpec(
            "root",
            "\u221ax",
            R.FUNCTION,
            insert="root(",
            wrap=",",
            superscript="y",
            superscript_before=True,
            tooltip="n-th root:  root(x, n)",
        ),
        KeySpec("comma", ",", R.FUNCTION, insert=",", tooltip="Argument separator", keyboard=(",",)),
    ],
    [
        _fn("sinh", "sinh", "sinh", "Hyperbolic sine"),
        _fn("cosh", "cosh", "cosh", "Hyperbolic cosine"),
        _fn("tanh", "tanh", "tanh", "Hyperbolic tangent"),
        KeySpec("square", "x", R.FUNCTION, insert="\u00b2", superscript="2", tooltip="Square"),
        KeySpec("power", "x", R.FUNCTION, insert="^", superscript="y", tooltip="Power  (^)", keyboard=("^",)),
        KeySpec("recip", "x", R.FUNCTION, insert="^(\u22121)", superscript="\u22121", tooltip="Reciprocal"),
    ],
    [
        KeySpec("pi", "\u03c0", R.FUNCTION, insert="\u03c0", tooltip="Pi"),
        KeySpec("e", "e", R.FUNCTION, command=Command.CONSTANT_E, tooltip="Euler's number"),
        KeySpec("fact", "n!", R.FUNCTION, insert="!", tooltip="Factorial  (!)", keyboard=("!",)),
        _fn("abs", "|x|", "abs", "Absolute value"),
        KeySpec("ans", "Ans", R.FUNCTION, insert="Ans", tooltip="Previous answer"),
        KeySpec("drg", "DRG", R.MEMORY, command=Command.TOGGLE_ANGLE, tooltip="Switch degrees / radians  (Ctrl+D)"),
    ],
]

# Numeric group, 4 x 5, with the operators in the right-hand column.
NUMERIC_ROWS: list[list[KeySpec]] = [
    [
        KeySpec("clear", "AC", R.CLEAR, command=Command.CLEAR, tooltip="All clear  (Esc)"),
        KeySpec("backspace", "DEL", R.EDIT, command=Command.BACKSPACE, tooltip="Delete  (Backspace)"),
        KeySpec("negate", "\u00b1", R.EDIT, command=Command.TOGGLE_SIGN, tooltip="Change sign  (F9)"),
        KeySpec("divide", "\u00f7", R.OPERATOR, insert="\u00f7", tooltip="Divide  (/)", keyboard=("/", "\u00f7")),
    ],
    [
        KeySpec("7", "7", R.DIGIT, insert="7", keyboard=("7",)),
        KeySpec("8", "8", R.DIGIT, insert="8", keyboard=("8",)),
        KeySpec("9", "9", R.DIGIT, insert="9", keyboard=("9",)),
        KeySpec("multiply", "\u00d7", R.OPERATOR, insert="\u00d7", tooltip="Multiply  (*)", keyboard=("*", "\u00d7")),
    ],
    [
        KeySpec("4", "4", R.DIGIT, insert="4", keyboard=("4",)),
        KeySpec("5", "5", R.DIGIT, insert="5", keyboard=("5",)),
        KeySpec("6", "6", R.DIGIT, insert="6", keyboard=("6",)),
        KeySpec("subtract", MINUS, R.OPERATOR, insert=MINUS, tooltip="Subtract  (-)", keyboard=("-", MINUS)),
    ],
    [
        KeySpec("1", "1", R.DIGIT, insert="1", keyboard=("1",)),
        KeySpec("2", "2", R.DIGIT, insert="2", keyboard=("2",)),
        KeySpec("3", "3", R.DIGIT, insert="3", keyboard=("3",)),
        KeySpec("add", "+", R.OPERATOR, insert="+", tooltip="Add", keyboard=("+",)),
    ],
    [
        KeySpec("0", "0", R.DIGIT, insert="0", keyboard=("0",)),
        KeySpec("point", ".", R.DIGIT, insert=".", keyboard=(".",)),
        KeySpec("exp", "EXP", R.EDIT, command=Command.EXPONENT, tooltip="Scientific notation, \u00d710\u207f  (E)"),
        KeySpec("equals", "=", R.EQUALS, command=Command.EVALUATE, tooltip="Evaluate  (Enter)", keyboard=("=",)),
    ],
]


class Keypad(QWidget):
    """Scientific and numeric key groups.

    Both groups are 5 rows tall. In a narrow window they are stacked
    (scientific on top); once the
    available width reaches :attr:`Metrics.WIDE_LAYOUT_MIN_WIDTH` they sit
    side by side.
    """

    key_activated = Signal(object)  # KeySpec

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.keys: dict[str, Key] = {}
        self._keyboard_map: dict[str, Key] = {}

        self._layout = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(Metrics.GROUP_GAP)
        self.scientific = self._build_group(SCIENTIFIC_ROWS, "ScientificKeys")
        self.numeric = self._build_group(NUMERIC_ROWS, "NumericKeys")
        self._layout.addWidget(self.scientific, 1)
        self._layout.addWidget(self.numeric, 1)
        self._wide = False

    def _build_group(self, rows: list[list[KeySpec]], name: str) -> QWidget:
        group = QWidget(self)
        group.setObjectName(name)
        grid = QGridLayout(group)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(Metrics.KEY_GAP)
        for r, row in enumerate(rows):
            grid.setRowStretch(r, 1)
            for c, spec in enumerate(row):
                key = Key(spec, group)
                key.clicked.connect(lambda _checked=False, s=spec: self.key_activated.emit(s))
                grid.addWidget(key, r, c)
                self.keys[spec.key_id] = key
                for text in spec.keyboard:
                    self._keyboard_map[text] = key
        for c in range(len(rows[0])):
            grid.setColumnStretch(c, 1)
        return group

    @property
    def is_wide(self) -> bool:
        return self._wide

    def set_wide(self, wide: bool) -> None:
        if wide == self._wide:
            return
        self._wide = wide
        direction = QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom
        self._layout.setDirection(direction)
        # Both groups have five rows. Side by side they share a height and take
        # widths in proportion to their column counts (6 : 4), so every key is
        # the same width and the rows line up across the two groups.
        self._layout.setStretch(0, 6 if wide else 1)
        self._layout.setStretch(1, 4 if wide else 1)

    def flash_for_text(self, text: str) -> None:
        key = self._keyboard_map.get(text)
        if key is not None:
            key.flash()

    def flash(self, key_id: str) -> None:
        key = self.keys.get(key_id)
        if key is not None:
            key.flash()
