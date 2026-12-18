"""Registers the bundled IBM Plex fonts (SIL Open Font License, see OFL.txt)."""

from __future__ import annotations

from importlib import resources

from PySide6.QtGui import QFontDatabase

_FONT_FILES = (
    "IBMPlexSans-Regular.ttf",
    "IBMPlexSans-Medium.ttf",
    "IBMPlexMono-Regular.ttf",
    "IBMPlexMono-Medium.ttf",
)


def load_bundled_fonts() -> list[str]:
    """Register the bundled fonts with Qt and return the loaded family names.

    Missing or unreadable files are skipped; the stylesheet falls back to
    system fonts in that case.
    """
    families: list[str] = []
    font_dir = resources.files(__package__).joinpath("fonts")
    for name in _FONT_FILES:
        data = font_dir.joinpath(name).read_bytes() if font_dir.joinpath(name).is_file() else b""
        if not data:
            continue
        font_id = QFontDatabase.addApplicationFontFromData(data)
        if font_id != -1:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))
    return sorted(set(families))
