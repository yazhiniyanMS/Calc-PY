"""Colours, type and spacing for the interface.

One accent colour (amber) marks the operators and the equals key. Everything
else is a step on a neutral charcoal scale, so hierarchy comes from tone and
type size rather than decoration.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Palette:
    WINDOW = "#18191b"
    SURFACE = "#1e1f22"  # history panel, toolbar
    DISPLAY = "#0f1011"
    DISPLAY_BORDER = "#26282b"
    RULE = "#2a2c30"

    TEXT = "#eceae6"
    TEXT_STRONG = "#f6f4f0"
    TEXT_MUTED = "#8c939a"
    TEXT_FAINT = "#5b6168"

    ACCENT = "#e0a44e"  # amber
    ACCENT_HOVER = "#eab162"
    ACCENT_PRESSED = "#c98f3c"
    ON_ACCENT = "#17181a"

    ERROR = "#e2735c"


@dataclass(frozen=True, slots=True)
class KeyStyle:
    background: str
    hover: str
    pressed: str
    text: str
    #: Label size as a fraction of key height, and its clamp in pixels.
    scale: float
    min_px: int
    max_px: int
    medium: bool = True


class KeyRole(Enum):
    DIGIT = "digit"
    OPERATOR = "operator"
    FUNCTION = "function"
    MEMORY = "memory"
    CLEAR = "clear"
    EDIT = "edit"
    EQUALS = "equals"


_NUMERIC_BG = ("#2b2d31", "#33363a", "#232528")
_SCI_BG = ("#212326", "#292b2f", "#1b1c1f")

KEY_STYLES: dict[KeyRole, KeyStyle] = {
    KeyRole.DIGIT: KeyStyle(*_NUMERIC_BG, Palette.TEXT, 0.36, 15, 22),
    KeyRole.OPERATOR: KeyStyle(*_NUMERIC_BG, Palette.ACCENT, 0.40, 16, 24),
    KeyRole.EDIT: KeyStyle(*_NUMERIC_BG, "#c3c7cc", 0.28, 13, 16),
    KeyRole.CLEAR: KeyStyle(*_NUMERIC_BG, Palette.ERROR, 0.28, 13, 16),
    KeyRole.EQUALS: KeyStyle(
        Palette.ACCENT, Palette.ACCENT_HOVER, Palette.ACCENT_PRESSED, Palette.ON_ACCENT, 0.42, 17, 26
    ),
    KeyRole.FUNCTION: KeyStyle(*_SCI_BG, "#c9ccd0", 0.29, 12, 16, medium=False),
    KeyRole.MEMORY: KeyStyle(*_SCI_BG, Palette.TEXT_MUTED, 0.25, 11, 14),
}


class Metrics:
    KEY_RADIUS = 4
    KEY_GAP = 6
    GROUP_GAP = 16
    MARGIN = 16
    DISPLAY_RADIUS = 4
    HISTORY_WIDTH = 270
    #: Width of the calculator column above which the scientific and numeric
    #: key groups sit side by side instead of stacked.
    WIDE_LAYOUT_MIN_WIDTH = 640


class Fonts:
    SANS = "IBM Plex Sans"
    MONO = "IBM Plex Mono"
    SANS_FALLBACKS = ["Inter", "Segoe UI", "Helvetica Neue", "Arial", "sans-serif"]
    MONO_FALLBACKS = ["SF Mono", "Menlo", "Consolas", "DejaVu Sans Mono", "monospace"]


def stylesheet() -> str:
    """Application-wide Qt stylesheet for the standard widgets in use."""
    p = Palette
    return f"""
    QMainWindow, QWidget#Root {{ background: {p.WINDOW}; }}
    QWidget {{ color: {p.TEXT}; }}
    QToolTip {{
        background: {p.SURFACE}; color: {p.TEXT}; border: 1px solid {p.RULE};
        padding: 4px 6px;
    }}
    QFrame#Display {{
        background: {p.DISPLAY};
        border: 1px solid {p.DISPLAY_BORDER};
        border-radius: {Metrics.DISPLAY_RADIUS}px;
    }}
    QLineEdit#Expression {{
        background: transparent; border: none; color: {p.TEXT};
        selection-background-color: #3a3d42; selection-color: {p.TEXT_STRONG};
        padding: 0px;
    }}
    QLabel#Annunciator {{ color: {p.TEXT_FAINT}; }}
    QLabel#Annunciator[active="true"] {{ color: {p.TEXT}; }}
    QPushButton#ModeButton, QPushButton#TextButton {{
        background: transparent; border: none; color: {p.TEXT_FAINT};
        padding: 2px 6px;
    }}
    QPushButton#ModeButton:hover, QPushButton#TextButton:hover {{ color: {p.TEXT_MUTED}; }}
    QPushButton#ModeButton:checked {{ color: {p.TEXT}; }}
    QPushButton#TextButton:checked {{ color: {p.TEXT}; }}
    QWidget#HistoryPanel {{
        background: {p.SURFACE};
        border-left: 1px solid {p.RULE};
    }}
    QListView#HistoryList {{
        background: transparent; border: none; outline: none;
    }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: #34373b; border-radius: 4px; min-height: 24px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """
