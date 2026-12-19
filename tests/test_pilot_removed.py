"""FUND-01: the residence pilot is gone from main but preserved on pilot/residence."""

import ast
import importlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT_FILES = ["services.py", "mcp_server.py", "requirements-mcp.txt"]
PILOT_MODULES = {"services", "mcp", "mcp_server", "fastmcp"}


def test_pilot_files_absent():
    present = [name for name in PILOT_FILES if (ROOT / name).exists()]
    assert present == []


def _imported_roots(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


def test_no_python_module_imports_pilot():
    sources = sorted(ROOT.glob("*.py")) + sorted((ROOT / "tests").glob("*.py"))
    offenders = [f"{p.name}: {mod}" for p in sources
                 for mod in _imported_roots(p) if mod in PILOT_MODULES]
    assert offenders == []
    app_text = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "residence_route" not in app_text
    assert "residence-route" not in app_text


def test_pilot_branch_preserved():
    for name in PILOT_FILES:
        result = subprocess.run(["git", "cat-file", "-e", f"pilot/residence:{name}"],
                                cwd=ROOT, capture_output=True)
        assert result.returncode == 0, f"pilot/residence:{name} missing"


def test_rename_kept():
    assert "PRODID:-//Behoerden-Lotse//EN" in (ROOT / "ics.py").read_text(encoding="utf-8")
    assert "Behörden-Lotse" in (ROOT / "viewer.py").read_text(encoding="utf-8")


def test_app_starts():
    module = importlib.import_module("app")
    assert hasattr(module, "main")


def test_mcp_notes_exist():
    notes = ROOT / ".planning" / "research" / "MCP.md"
    assert notes.exists()
    text = notes.read_text(encoding="utf-8")
    assert "pilot/residence" in text
    assert "MCP" in text
