"""Application entry point."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from PySide6.QtWidgets import QApplication

from .fonts import load_bundled_fonts
from .main_window import MainWindow
from .theme import stylesheet


def create_application(argv: Sequence[str] | None = None) -> QApplication:
    """Return the QApplication, creating and styling it if needed."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        app = QApplication(list(argv) if argv is not None else sys.argv)
    app.setApplicationName("Scientific Calculator")
    app.setOrganizationName("scicalc")
    app.setStyle("Fusion")
    load_bundled_fonts()
    app.setStyleSheet(stylesheet())
    return app


def main(argv: Sequence[str] | None = None) -> int:
    app = create_application(argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
