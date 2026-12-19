"""Kostenprotokoll in der Tabelle usage (D-24): eine Zeile je Modellanfrage, kein JSONL."""
import ast
import hashlib
import json
import sqlite3
import types
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import analysis
import core
import db
import llm

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "gold" / "samples" / "finanzamt_01.txt"
GOLD = ROOT / "gold" / "letters.jsonl"

# Dokumentierte Ausnahme von FUND-02 nach D-25: Gold-Set-Läufe des Evaluationswerkzeugs
# (Baseline v0) schreiben traces/*.jsonl und runs/runs.jsonl. Das ist ein Entwicklerwerkzeug,
# kein Schreibpfad der App; Brief- und Nutzerdaten entstehen nie als JSONL.
EVALUATION_TOOL = {"sweep.py", "reflection.py", "viewer.py"}

EXTRACTION_JSON = {
    "sender": "Finanzamt Berlin-Mitte", "deadline": "2027-01-15", "action": "Belege senden",
    "letter_type": "finanzamt",
    "confidence": {"sender": 0.9, "deadline": 0.8, "action": 0.7},
}


class FakeAnthropicClient:
    """Stands in for anthropic.Anthropic: antwortet in der Form, die llm.LLM liest."""

    def __init__(self):
        self.messages = self

    def create(self, **kwargs):
        structured = "format" in (kwargs.get("output_config") or {})
        text = json.dumps(EXTRACTION_JSON) if structured else "Eins. Zwei. Drei."
        return types.SimpleNamespace(
            model=kwargs["model"], stop_reason="end_turn", stop_details=None,
            usage=types.SimpleNamespace(input_tokens=100, output_tokens=20),
            content=[types.SimpleNamespace(type="text", text=text)])

    def count_tokens(self, **kwargs):
        return types.SimpleNamespace(input_tokens=1000)


@pytest.fixture(autouse=True)
def _isolate(monkeypatch, tmp_path):
    # Schon vor der Umstellung darf der rote Lauf nichts in das echte data/ schreiben.
    monkeypatch.setattr(llm, "USAGE_PATH", tmp_path / "usage.jsonl", raising=False)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "lotse.db")


@pytest.fixture
def kern(tmp_path):
    instance = core.Lotse.open(tmp_path / "lotse.db", llm.LLM(client=FakeAnthropicClient()))
    yield instance
    instance.close()


def usage_rows(lotse):
    return lotse.conn.execute("SELECT * FROM usage ORDER BY id").fetchall()


def jsonl_snapshot(*roots):
    seen = {}
    for root in roots:
        for path in root.rglob("*.jsonl"):
            parts = set(path.relative_to(root).parts)
            if parts & {".venv", ".git", "__pycache__"}:
                continue
            stat = path.stat()
            seen[str(path)] = (stat.st_size, stat.st_mtime_ns)
    return seen


def test_usage_row_per_model_call(kern):
    kern.start_letter(SAMPLE, send=True, store=True)
    rows = usage_rows(kern)
    assert [r["purpose"] for r in rows] == ["extraction", "explainer"]
    for row in rows:
        assert row["model"] and row["ts"]
        assert row["input_tokens"] == 100 and row["output_tokens"] == 20
        assert row["cost_eur"] >= 0
    columns = [c["name"] for c in kern.conn.execute("PRAGMA table_info(usage)")]
    assert columns == ["id", "ts", "purpose", "model", "input_tokens", "output_tokens",
                       "cost_eur"]


def test_letter_run_writes_no_jsonl(kern, tmp_path):
    before = jsonl_snapshot(ROOT, tmp_path)
    gold_hash = hashlib.sha256(GOLD.read_bytes()).hexdigest()
    kern.start_letter(SAMPLE, send=True, store=True)
    kern.start_letter(SAMPLE, send=True, store=False)
    with pytest.raises(core.ConsentError):
        kern.start_letter(SAMPLE, send=False)
    assert jsonl_snapshot(ROOT, tmp_path) == before
    assert hashlib.sha256(GOLD.read_bytes()).hexdigest() == gold_hash
    assert len(usage_rows(kern)) == 4


def test_default_sink_goes_through_core(tmp_path):
    client = llm.LLM(client=FakeAnthropicClient())
    client(model="claude-haiku-5-5", messages=[{"role": "user", "content": "x"}],
           purpose="judge")
    check = db.connect(tmp_path / "lotse.db")
    try:
        rows = check.execute("SELECT purpose FROM usage").fetchall()
    finally:
        check.close()
    assert [r["purpose"] for r in rows] == ["judge"]


def test_usage_file_path_removed():
    tree = ast.parse((ROOT / "llm.py").read_text(encoding="utf-8"))
    assigned = [t.id for node in ast.walk(tree) if isinstance(node, ast.Assign)
                for t in node.targets if isinstance(t, ast.Name)]
    assert "USAGE_PATH" not in assigned
    for name in ("llm.py", "analysis.py", "tests/conftest.py"):
        assert "usage.jsonl" not in (ROOT / name).read_text(encoding="utf-8"), name


def test_weekly_cost_from_db(kern):
    now = datetime.now()
    stamp = lambda moment: moment.strftime("%Y-%m-%dT%H:%M:%S")  # noqa: E731
    base = {"purpose": "extraction", "model": "m", "input_tokens": 1, "output_tokens": 1}
    kern.record_usage({**base, "ts": stamp(now - timedelta(days=1)), "cost_eur": 0.5})
    kern.record_usage({**base, "ts": stamp(now - timedelta(days=8)), "cost_eur": 9.0})
    assert analysis.weekly_cost(kern.conn, now=now) == 0.5
    assert "0.5" in analysis.budget_warning(kern.conn)


def test_failed_letter_save_is_rolled_back_usage_remains(kern):
    # D-28: Die Kostenzeilen bleiben stehen, weil die Kosten angefallen sind.
    kern.conn.execute("CREATE TEMP TRIGGER boom_letter AFTER INSERT ON letter"
                      " BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.Error):
        kern.start_letter(SAMPLE, send=True, store=True, learn=True)
    assert kern.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0
    assert kern.conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0
    assert kern.conn.in_transaction is False
    assert [r["purpose"] for r in usage_rows(kern)] == ["extraction", "explainer"]


def jsonl_constants(source, name):
    tree = ast.parse(source)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                docstrings.add(id(first.value))
    return [f"{name}:{node.lineno}" for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docstrings and ".jsonl" in node.value]


def test_no_jsonl_path_outside_evaluation_tool():
    assert jsonl_constants('"""doc .jsonl"""\nx = f"a/{b}.jsonl"\n', "s.py") == ["s.py:2"]
    modules = [p for p in sorted(ROOT.glob("*.py")) if p.name not in EVALUATION_TOOL]
    assert modules, "keine Wurzelmodule gefunden: der Wächter liefe leer"
    found = []
    for path in modules:
        found += jsonl_constants(path.read_text(encoding="utf-8"), path.name)
    assert found == []
