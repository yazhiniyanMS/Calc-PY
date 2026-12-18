"""PySide6 desktop interface. Importing this package requires PySide6."""

from .app import create_application, main
from .main_window import MainWindow

__all__ = ["MainWindow", "create_application", "main"]
