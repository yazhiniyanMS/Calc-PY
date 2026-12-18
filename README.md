# Calc-PY

A scientific calculator for the desktop, written in Python with PySide6. Expressions are parsed by
a small hand-written parser instead of `eval()`.

![Wide layout with history](docs/screenshot-wide.png)

<img src="docs/screenshot-compact.png" alt="Compact layout" width="300">

## What it does

- `+ − × ÷`, `mod` (or `%`), `^`, brackets, negative and decimal numbers
- `sin cos tan`, `asin acos atan`, `sinh cosh tanh`, `log`, `ln`, `√`, `root(x, n)`, `n!`, `abs`,
  `x²`, `x⁻¹`, `π`, `e`, scientific notation (`6.022E23`, or the EXP key)
- DEG/RAD modes
- Memory (MC, MR, M+, M−), `Ans`, and a history panel
- Keyboard input and normal cursor editing
- Error messages for division by zero, domain errors (`ln(−1)`, `tan(90°)`), overflow and syntax errors

## Install and run

Needs Python 3.10+.

```bash
git clone https://github.com/yazhiniyanMS/Calc-PY.git
cd Calc-PY
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
scicalc                          # or: python -m scicalc
```

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| `Enter` or `=` | Evaluate |
| `Esc` | Clear |
| `↑` / `↓` | Step through history |
| `F9` | Change sign |
| `Ctrl+D` | Switch DEG/RAD |
| `Ctrl+H` | Show or hide history |

You can type function names directly (`sin(`, `sqrt(`, `pi`, `Ans`). If you select text and press a
function key, the function wraps the selection.

## A few rules worth knowing

- `-2^2` is `−4`, and `2^3^2` is `512`.
- Implicit multiplication has the same precedence as `×`, so `1/2π` is `(1/2)·π`.
- `mod` takes the sign of the divisor: `−7 mod 3 = 2`.
- `2e3` is 2000, but `2e` is 2 times e.
- `root(−8, 3)` is `−2`. `(−8)^(1/3)` is an error.
- Missing closing brackets are added when you press `=`.

## Code layout

- `src/scicalc/engine/`: lexer, parser, evaluator, functions and number formatting (no Qt)
- `src/scicalc/session.py`, `memory.py`, `history.py`, `editing.py`: calculator state and editing rules
- `src/scicalc/ui/`: the PySide6 interface
- `tests/`: pytest suite, including UI tests with pytest-qt

The engine works on its own:

```python
from scicalc.engine import evaluate, AngleMode
evaluate("2sin(30) + 3!", AngleMode.DEG)  # 7.0
```

## Tests

```bash
pip install -e ".[dev]"
pytest
```

## Fonts

The bundled IBM Plex fonts are © IBM Corp., licensed under the SIL Open Font License 1.1 (`src/scicalc/ui/fonts/OFL.txt`).
