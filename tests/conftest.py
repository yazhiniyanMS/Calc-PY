"""Test configuration. UI tests run with Qt's offscreen platform (no display)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
