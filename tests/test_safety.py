"""Guards for the no-eval requirement: the source must never call eval/exec."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src" / "scicalc"
FORBIDDEN = {"eval", "exec", "compile", "__import__"}


def _python_files() -> list[Path]:
    return sorted(SOURCE_ROOT.rglob("*.py"))


def test_source_tree_found() -> None:
    assert len(_python_files()) > 10


@pytest.mark.parametrize("path", _python_files(), ids=lambda p: str(p.relative_to(SOURCE_ROOT)))
def test_no_dynamic_code_execution(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in FORBIDDEN, f"{path.name}:{node.lineno} calls {node.func.id}()"
