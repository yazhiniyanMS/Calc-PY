"""Side panel listing previous calculations."""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QStackedLayout,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from ..history import HistoryEntry
from .display import mono_font, sans_font
from .theme import Metrics, Palette

_ENTRY_ROLE = Qt.ItemDataRole.UserRole + 1

Index = QModelIndex | QPersistentModelIndex


class _EntryDelegate(QStyledItemDelegate):
    """Draws an entry as a dim expression line above a bright result."""

    PAD_X = 16
    PAD_Y = 10

    def sizeHint(self, option: QStyleOptionViewItem, index: Index) -> QSize:  # noqa: N802
        expr = QFontMetrics(mono_font(13)).height()
        result = QFontMetrics(mono_font(18)).height()
        return QSize(option.rect.width(), self.PAD_Y * 2 + expr + result + 2)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Index) -> None:
        entry: HistoryEntry = index.data(_ENTRY_ROLE)
        painter.save()
        rect: QRect = option.rect
        if option.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(rect, QColor("#25272a"))
        painter.setPen(QColor(Palette.RULE))
        painter.drawLine(rect.left() + self.PAD_X, rect.bottom(), rect.right() - self.PAD_X, rect.bottom())

        inner = rect.adjusted(self.PAD_X, self.PAD_Y, -self.PAD_X, -self.PAD_Y)
        expr_font = mono_font(13)
        expr_metrics = QFontMetrics(expr_font)
        expr_text = expr_metrics.elidedText(f"{entry.expression} =", Qt.TextElideMode.ElideLeft, inner.width())
        painter.setFont(expr_font)
        painter.setPen(QColor(Palette.TEXT_MUTED))
        expr_rect = QRect(inner.left(), inner.top(), inner.width(), expr_metrics.height())
        painter.drawText(expr_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, expr_text)

        result_font = mono_font(18)
        result_metrics = QFontMetrics(result_font)
        painter.setFont(result_font)
        painter.setPen(QColor(Palette.TEXT))
        result_rect = QRect(inner.left(), expr_rect.bottom() + 2, inner.width(), result_metrics.height())
        result_text = result_metrics.elidedText(entry.display, Qt.TextElideMode.ElideRight, inner.width())
        painter.drawText(result_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, result_text)
        painter.restore()


class HistoryPanel(QWidget):
    entry_selected = Signal(object)  # HistoryEntry
    clear_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("HistoryPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(Metrics.HISTORY_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, Metrics.MARGIN, 0, Metrics.MARGIN)
        layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(16, 0, 10, 0)
        title = QLabel("History", self)
        title.setFont(sans_font(13, QFont.Weight.Medium))
        title.setStyleSheet(f"color: {Palette.TEXT_MUTED};")
        header.addWidget(title)
        header.addStretch(1)
        self.clear_button = QPushButton("Clear", self)
        self.clear_button.setObjectName("TextButton")
        self.clear_button.setFont(sans_font(12))
        self.clear_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.clear_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_button.clicked.connect(self.clear_requested.emit)
        header.addWidget(self.clear_button)
        layout.addLayout(header)

        self._stack = QStackedLayout()
        self.model = QStandardItemModel(self)
        self.list = QListView(self)
        self.list.setObjectName("HistoryList")
        self.list.setModel(self.model)
        self.list.setItemDelegate(_EntryDelegate(self.list))
        self.list.setMouseTracking(True)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        self.list.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.list.clicked.connect(self._on_clicked)

        self.empty_label = QLabel("No calculations yet", self)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.empty_label.setContentsMargins(16, 24, 16, 0)
        self.empty_label.setFont(sans_font(12))
        self.empty_label.setStyleSheet(f"color: {Palette.TEXT_FAINT};")

        self._stack.addWidget(self.empty_label)
        self._stack.addWidget(self.list)
        layout.addLayout(self._stack, 1)
        self._update_empty_state()

    def set_entries(self, entries: list[HistoryEntry]) -> None:
        self.model.clear()
        for entry in entries:
            item = QStandardItem(f"{entry.expression} = {entry.display}")
            item.setData(entry, _ENTRY_ROLE)
            item.setToolTip("Click to reuse this expression")
            self.model.appendRow(item)
        self._update_empty_state()

    def _update_empty_state(self) -> None:
        empty = self.model.rowCount() == 0
        self._stack.setCurrentWidget(self.empty_label if empty else self.list)
        self.clear_button.setEnabled(not empty)

    def _on_clicked(self, index: QModelIndex) -> None:
        entry = index.data(_ENTRY_ROLE)
        if entry is not None:
            self.entry_selected.emit(entry)
