# Calc-PY: Scientific Calculator

A desktop scientific calculator written in Python with PySide6 (Qt 6). Expressions are evaluated by a
hand-written tokenizer and recursive-descent parser, never by `eval()` or `exec()`, and the
calculation engine is fully independent of the interface.

![Scientific calculator, wide layout with history](docs/screenshot-wide.png)

<img src="docs/screenshot-compact.png" alt="Compact layout in radian mode" width="300">

*Screenshots are rendered by the application itself (Qt offscreen platform) from the code in this repository.*

## Features

**Arithmetic.** `+ − × ÷`, modulo (`mod` or `%`), powers (`^`), parentheses with standard operator
precedence, negative numbers, decimals and implicit multiplication (`2π`, `3(4+1)`, `2sin(30)`).

**Scientific functions.** `sin cos tan`, `asin acos atan`, `sinh cosh tanh`, `log` (base 10, or
`log(x, b)` for base b), `ln`, `√` / `sqrt`, `cbrt`, n-th root `root(x, n)`, factorial `n!`, `abs`,
square `x²`, reciprocal `x⁻¹`, the constants `π` and `e`, and scientific notation (`6.022E23`,
`1.5e-7`, or the `EXP` key).

**Calculator behaviour.**

- DEG / RAD angle modes for trigonometric input and inverse-trigonometric output.
- Memory register with `MC`, `MR`, `M+`, `M−` and an `M` annunciator when a value is stored.
- `Ans` holds the last result. Pressing an operator straight after a result continues from it.
- History panel: click an entry to reuse it, or step through it with the ↑ / ↓ keys.
- A live preview of the result while typing; `=` commits it.
- Missing closing brackets are added on evaluation (`sin(30` → `sin(30)`).
- Precise error messages: division by zero, domain errors (`ln(−1)`, `tan(90°)`, `asin(2)`),
  overflow (`171!`, `10^400`) and syntax errors, with the cursor placed at the problem.
- Responsive layout: the scientific and numeric key groups stack in a narrow window and sit side by
  side in a wide one.

## Requirements

- Python 3.10 or newer
- PySide6 6.6 or newer (the only runtime dependency)

## Installation

```bash
git clone https://github.com/yazhiniyanMS/Calc-PY.git
cd Calc-PY
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .                   # or: pip install -r requirements.txt
```

On a minimal Linux install Qt may need system libraries such as `libegl1` and `libxkbcommon-x11-0`.

## Running

```bash
scicalc                 # installed entry point
python -m scicalc       # equivalent
```

Without installing, run `PYTHONPATH=src python -m scicalc` from the repository root.

## Keyboard

| Key | Action |
| --- | --- |
| digits, `.`, `+ - * / ^ ! ( ) ,` and `%` | Enter the expression (`*` shows as `×`, `/` as `÷`) |
| letters | Function names, `pi`, `e`, `Ans` (for example `sin(`, `sqrt(`) |
| `Enter` or `=` | Evaluate |
| `Backspace` / `Delete` | Delete before / after the cursor |
| `←` `→` `Home` `End`, mouse selection | Edit anywhere in the expression |
| `Esc` | Clear the expression |
| `↑` / `↓` | Previous / next history entry |
| `F9` | Change the sign of the number at the cursor |
| `Ctrl+D` | Switch DEG / RAD |
| `Ctrl+H` | Show or hide history |

Selecting part of the expression and pressing a function key wraps the selection, so selecting `30`
and pressing `sin` gives `sin(30)`.

## Conventions

These choices follow common scientific-calculator practice and are covered by tests:

- `-2^2 = −4`: unary minus binds less tightly than `^`. `2^-1 = 0.5` works as written.
- `^` is right associative: `2^3^2 = 2^9 = 512`.
- Implicit multiplication has the same precedence as `×`, so `1/2π = (1/2)·π`.
- `mod` is floored modulo, whose result takes the sign of the divisor: `−7 mod 3 = 2`.
- An `e` followed by digits is an exponent (`2e3 = 2000`). Anywhere else, `e` is Euler's number
  (`2e = 2·e`). The `e` key inserts `×e` after a digit to avoid ambiguity.
- `root(x, n)` returns real roots, including odd roots of negative numbers: `root(−8, 3) = −2`.
  `(−8)^(1/3)` is reported as a domain error, because a negative base needs a whole-number exponent.
- Results are shown to 12 significant digits. Values of 10¹² and above, or below 10⁻⁴, switch to
  scientific notation. Trigonometric results remove floating-point noise, so `sin(180°)` is exactly `0`.
- Factorial is defined for whole numbers from 0 to 170. Above that, the result exceeds the range of a
  double-precision float.

## Architecture

```
src/scicalc/
├── engine/              Pure Python, no Qt
│   ├── lexer.py         Text → tokens (ASCII and keypad symbols, scientific notation)
│   ├── parser.py        Tokens → AST (recursive descent, precedence climbing by level)
│   ├── ast_nodes.py     Immutable AST node types
│   ├── evaluator.py     AST → float, with finite-result checks
│   ├── functions.py     Function and constant table, domain checks, angle conversion
│   ├── formatting.py    Float → display text that can be parsed back
│   └── errors.py        CalculatorError → ParseError / DivisionByZeroError / DomainError / ...
├── memory.py            M register
├── history.py           Bounded, newest-first history
├── session.py           Angle mode + memory + history + Ans: the object the UI drives
├── editing.py           Calculator-specific text edits (sign toggle, wrap selection, brackets)
└── ui/                  PySide6
    ├── app.py           QApplication setup and entry point
    ├── main_window.py   Wires keypad, display and history to the session
    ├── display.py       Annunciators, expression editor, auto-fitting result line
    ├── keypad.py        Key layout as data (two groups, responsive arrangement)
    ├── keys.py          Key specs and the painted key widget
    ├── history_panel.py History list
    ├── theme.py         Palette, key roles, metrics, stylesheet
    └── fonts/           IBM Plex Sans and Mono (SIL Open Font License)
```

The engine can be used without the interface:

```python
from scicalc.engine import evaluate, AngleMode

evaluate("2sin(30) + 3!", AngleMode.DEG)   # 7.0
```

To add a function, add a `FunctionSpec` to `FUNCTIONS` in `engine/functions.py`. The parser and
evaluator pick it up by name. To expose it on the keypad, add a `KeySpec` in `ui/keypad.py`.

### Grammar

```
expression     := additive EOF
additive       := multiplicative (("+" | "−") multiplicative)*
multiplicative := unary (("×" | "÷" | "mod") unary | implicit unary)*
unary          := ("+" | "−") unary | power
power          := postfix ("^" unary)?
postfix        := primary ("!" | "²" | "⁻¹")*
primary        := NUMBER | NAME | FUNCTION "(" args ")" | "√" postfix | "(" additive ")"
```

## Design

The interface takes its cues from hardware scientific calculators. A dark charcoal body holds a
recessed display with small annunciators (DEG, RAD, M). The scientific keys are smaller and darker,
and the numeric keys are larger and lighter. A single amber accent marks the operators and the `=`
key, and AC is set apart in a muted red. Related functions share columns: each trigonometric
function sits above its inverse and its hyperbolic form. Keys give feedback on hover and press, and
a key also briefly shows as pressed when you type its character on the keyboard. The bundled IBM
Plex fonts keep the type consistent across platforms. The display uses Plex Mono, so digits line
up.

## Development

```bash
pip install -e ".[dev]"      # or: pip install -r requirements-dev.txt
pytest                       # engine, state, editing, safety and UI tests
ruff check src tests
mypy                         # strict mode
```

UI tests use `pytest-qt` and run headless: `tests/conftest.py` selects Qt's `offscreen` platform.
`tests/test_safety.py` parses every source file and fails if `eval`, `exec`, `compile` or
`__import__` is called anywhere in the package.

## Credits

IBM Plex fonts © IBM Corp., licensed under the SIL Open Font License 1.1
(`src/scicalc/ui/fonts/OFL.txt`).
