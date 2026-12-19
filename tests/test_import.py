"""Import des Altbestands (data/memory.db) als Kernfunktion: idempotent, atomar, nur lesend."""
import ast
import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

import core
import import_memory
import seed_memory
from memory import Memory

ROOT = Path(__file__).resolve().parent.parent

# Altes Schema von data/memory.db (früheres memory.SCHEMA), Journalmodus delete.
LEGACY_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS corrections (id INTEGER PRIMARY KEY AUTOINCREMENT,"
    " source_id TEXT, letter_type TEXT, masked_text TEXT NOT NULL, field TEXT NOT NULL,"
    " wrong TEXT, right TEXT, created_at TEXT NOT NULL)")
LEGACY_ROWS = [
    ("finanzamt_01", "finanzamt", "Finanzamt Belege", "deadline", None, "2027-01-15",
     "2026-12-08T11:12:47"),
    ("finanzamt_01", "finanzamt", "Finanzamt Belege", "action", "alt", "Belege senden",
     "2026-12-08T11:13:02"),
    ("jobcenter_02", "jobcenter", "Jobcenter Termin", "sender", "Amt", "Jobcenter Mitte",
     "2026-12-08T11:23:04"),
]


@pytest.fixture
def legacy_db(tmp_path):
    folder = tmp_path / "alt"
    folder.mkdir()
    path = folder / "memory.db"
    conn = sqlite3.connect(path)
    conn.execute(LEGACY_SCHEMA)
    conn.executemany(
        "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", LEGACY_ROWS)
    conn.commit()
    conn.close()
    return path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def count(lotse):
    return lotse.conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]


def test_import_copies_rows_as_legacy(lotse, legacy_db):
    result = lotse.import_legacy(legacy_db)
    assert result == {"read": 3, "inserted": 3, "skipped": 0, "dry_run": False}
    rows = lotse.conn.execute(
        "SELECT source_id, field, origin, letter_id, created_at FROM corrections ORDER BY id"
    ).fetchall()
    assert [(r["origin"], r["letter_id"]) for r in rows] == [("legacy", None)] * 3
    assert [r["created_at"] for r in rows] == [row[6] for row in LEGACY_ROWS]


def test_second_import_changes_nothing(lotse, legacy_db):
    lotse.import_legacy(legacy_db)
    again = lotse.import_legacy(legacy_db)
    assert again["inserted"] == 0
    assert again["skipped"] == 3
    assert count(lotse) == 3


def test_import_does_not_modify_source(lotse, legacy_db):
    before = sha256(legacy_db)
    lotse.import_legacy(legacy_db)
    lotse.import_legacy(legacy_db, dry_run=True)
    assert sha256(legacy_db) == before
    names = sorted(p.name for p in legacy_db.parent.iterdir())
    assert names == ["memory.db"], names  # keine -wal, -shm oder -journal


def test_import_is_atomic(lotse, legacy_db):
    lotse.conn.execute(
        "CREATE TEMP TRIGGER boom BEFORE INSERT ON corrections"
        " WHEN (SELECT COUNT(*) FROM corrections) >= 1 BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.Error):
        lotse.import_legacy(legacy_db)
    assert count(lotse) == 0
    assert lotse.conn.in_transaction is False


def test_missing_source_fails_clearly(lotse, tmp_path):
    missing = tmp_path / "gibt-es-nicht" / "memory.db"
    with pytest.raises(core.NotFound, match="nichts zu importieren"):
        lotse.import_legacy(missing)
    assert not missing.exists() and not missing.parent.exists()
    with pytest.raises(SystemExit, match="nichts zu importieren"):
        import_memory.main(["--source", str(missing), "--target", str(tmp_path / "ziel.db")])
    assert not missing.exists()


def test_cli_dry_run_counts_without_writing(tmp_path, legacy_db, capsys):
    target = tmp_path / "ziel.db"
    import_memory.main(["--source", str(legacy_db), "--target", str(target), "--dry-run"])
    out = json.loads(capsys.readouterr().out)
    assert (out["read"], out["inserted"], out["dry_run"]) == (3, 3, True)
    check = core.Lotse.open(target)
    try:
        assert count(check) == 0
    finally:
        check.close()

    import_memory.main(["--source", str(legacy_db), "--target", str(target)])
    real = json.loads(capsys.readouterr().out)
    assert (real["read"], real["inserted"], real["dry_run"]) == (3, 3, False)

    import_memory.main(["--source", str(legacy_db), "--target", str(target), "--dry-run"])
    after = json.loads(capsys.readouterr().out)
    assert (after["inserted"], after["dry_run"]) == (0, True)


def test_seed_memory_marks_corrections_as_legacy(tmp_path, monkeypatch):
    gold = tmp_path / "mini.jsonl"
    gold.write_text(json.dumps({"id": "mini_01", "letter_type": "finanzamt",
                                "text": "Finanzamt Berlin, bitte Belege bis zum 15.01.2027.",
                                "gold": {"sender": "Finanzamt", "deadline": "2027-01-15",
                                         "action": "Belege senden"}}) + "\n", encoding="utf-8")
    monkeypatch.setattr(seed_memory, "load_traces", lambda tag: [])
    monkeypatch.setattr(seed_memory, "mistakes", lambda traces: [
        {"id": "mini_01", "letter_type": "finanzamt", "field": "deadline", "predicted": None,
         "gold": "2027-01-15", "reason": "fehlt"}])
    memory = Memory(tmp_path / "lotse.db")
    try:
        assert seed_memory.seed("v0", memory, gold_path=gold) == 1
        origins = [r["origin"] for r in memory.all()]
    finally:
        memory.close()
    assert origins == ["legacy"]


def test_cli_only_calls_core():
    text = (ROOT / "import_memory.py").read_text(encoding="utf-8")
    imported, called = set(), set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            called.add(node.func.attr)
    assert imported & {"sqlite3", "db"} == set()
    assert called & {"executescript", "execute", "commit"} == set()
    assert "import_legacy" in text
