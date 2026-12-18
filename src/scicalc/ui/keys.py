"""Keypad key definitions and the painted key widget.

Keys are drawn by hand rather than styled QPushButtons so labels can carry
real superscripts (sin⁻¹, xʸ, ʸ√x) in fonts that lack the Unicode
superscript glyphs, and so each key role can scale its type with the key.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPaintEvent
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

from .theme import KEY_STYLES, Fonts, KeyRole, Metrics


class Command(Enum):
    EVALUATE = "evaluate"
    CLEAR = "clear"
    BACKSPACE = "backspace"
    TOGGLE_SIGN = "toggle_sign"
    EXPONENT = "exponent"
    MEMORY_CLEAR = "memory_clear"
    MEMORY_RECALL = "memory_recall"
    MEMORY_ADD = "memory_add"
    MEMORY_SUBTRACT = "memory_subtract"
    CONSTANT_E = "constant_e"
    TOGGLE_ANGLE = "toggle_angle"


@dataclass(frozen=True, slots=True)
class KeySpec:
    """What a key shows and does.

    Exactly one of ``insert`` or ``command`` is set. ``wrap`` is appended
    after a selection when inserting a function around selected text.
    """

    key_id: str
    label: str
    role: KeyRole
    insert: str | None = None
    command: Command | None = None
    wrap: str = ""
    superscript: str = ""
    superscript_before: bool = False
    tooltip: str = ""
    #: Keyboard text that should flash this key when typed.
    keyboard: tuple[str, ...] = field(default=())


class Key(QAbstractButton):
    """A flat, painted calculator key."""

    FLASH_MS = 90

    def __init__(self, spec: KeySpec, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._style = KEY_STYLES[spec.role]
        self._flashing = False
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._end_flash)
        self.setObjectName(f"key_{spec.key_id}")
        self.setText(spec.label + spec.superscript)
        self.setAccessibleName(spec.tooltip or spec.label)
        if spec.tooltip:
            self.setToolTip(spec.tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(44, 34)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt API
        return QSize(64, 52)

    def flash(self) -> None:
        """Show the pressed state briefly, for keyboard-driven input."""
        self._flashing = True
        self.update()
        self._flash_timer.start(self.FLASH_MS)

    def _end_flash(self) -> None:
        self._flashing = False
        self.update()

    # -- painting ------------------------------------------------------------
    def _background(self) -> QColor:
        if self.isDown() or self._flashing:
            return QColor(self._style.pressed)
        if self.underMouse():
            return QColor(self._style.hover)
        return QColor(self._style.background)

    def _label_font(self, scale: float = 1.0) -> QFont:
        px = self.height() * self._style.scale * scale
        px = max(self._style.min_px * scale, min(self._style.max_px * scale, px))
        font = QFont(Fonts.SANS)
        font.setFamilies([Fonts.SANS, *Fonts.SANS_FALLBACKS])
        font.setPixelSize(max(8, round(px)))
        font.setWeight(QFont.Weight.Medium if self._style.medium else QFont.Weight.Normal)
        return font

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt API
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, Metrics.KEY_RADIUS, Metrics.KEY_RADIUS)
        painter.fillPath(path, self._background())

        color = QColor(self._style.text)
        if not self.isEnabled():
            color.setAlphaF(0.35)
        painter.setPen(color)

        main_font = self._label_font()
        main_metrics = QFontMetricsF(main_font)
        main_width = main_metrics.horizontalAdvance(self.spec.label)

        sup = self.spec.superscript
        sup_font = self._label_font(0.64)
        sup_metrics = QFontMetricsF(sup_font)
        sup_width = sup_metrics.horizontalAdvance(sup) if sup else 0.0
        gap = 1.0 if sup else 0.0

        total = main_width + gap + sup_width
        x = rect.center().x() - total / 2
        baseline = rect.center().y() + (main_metrics.ascent() - main_metrics.descent()) / 2
        sup_baseline = baseline - main_metrics.ascent() * 0.42

        if sup and self.spec.superscript_before:
            painter.setFont(sup_font)
            painter.drawText(QPointF(x, sup_baseline), sup)
            x += sup_width + gap
            painter.setFont(main_font)
            painter.drawText(QPointF(x, baseline), self.spec.label)
        else:
            painter.setFont(main_font)
            painter.drawText(QPointF(x, baseline), self.spec.label)
            if sup:
                x += main_width + gap
                painter.setFont(sup_font)
                painter.drawText(QPointF(x, sup_baseline), sup)
        painter.end()
