"""Datenbankschicht: Migrationen idempotent und atomar, Pragmas, Transaktionen, Trigger."""
import shutil
import sqlite3
from pathlib import Path

import pytest

import config
import db
import memory

LETTER_SQL = (
    "INSERT INTO letter (id, created_at, harness_version, consent_send, consent_store,"
    " consent_learn, consent_at) VALUES (?, '2026-12-19T10:00:00', 'v0', 1, ?, ?,"
    " '2026-12-19T10:00:00')")


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(tmp_path / "x.db")
    yield connection
    connection.close()  # Windows hält die Datei sonst offen


def tables(connection):
    return {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def test_fresh_db_has_schema_version_1(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    assert {"letter", "corrections", "usage"} <= tables(conn)


def test_migrate_twice_is_noop(tmp_path):
    first = db.connect(tmp_path / "x.db")
    before = first.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
    first.close()
    second = db.connect(tmp_path / "x.db")
    try:
        assert second.execute("PRAGMA user_version").fetchone()[0] == 1
        after = second.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        assert [tuple(r) for r in after] == [tuple(r) for r in before]
        assert len(after) == len(before)
    finally:
        second.close()


def test_failed_migration_rolls_back_including_user_version(conn, tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    shutil.copy(db.MIGRATIONS / "001_init.sql", folder / "001_init.sql")
    (folder / "002_broken.sql").write_text(
        "CREATE TABLE ok(x);\nINSERT INTO nope VALUES(1);\n", encoding="utf-8")
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(conn, migrations_dir=folder)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    assert "ok" not in tables(conn)
    assert conn.in_transaction is False


def test_pragmas_on_fresh_connection(conn):
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000


def test_tx_rolls_back_on_error(conn):
    with pytest.raises(RuntimeError):
        with db.tx(conn):
            conn.execute(LETTER_SQL, ("a", 0, 0))
            raise RuntimeError("boom")
    assert conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0
    assert conn.in_transaction is False


def test_tx_commits_visible_to_second_connection(conn, tmp_path):
    with db.tx(conn):
        conn.execute(LETTER_SQL, ("a", 0, 0))
    other = db.connect(tmp_path / "x.db")
    try:
        assert other.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 1
    finally:
        other.close()


def test_corrections_reference_letter_with_cascade(conn):
    keys = conn.execute("PRAGMA foreign_key_list(corrections)").fetchall()
    assert [(k["table"], k["on_delete"]) for k in keys] == [("letter", "CASCADE")]


def test_trigger_blocks_correction_without_learning_consent(conn):
    with db.tx(conn):
        conn.execute(LETTER_SQL, ("a", 1, 0))
    with pytest.raises(sqlite3.IntegrityError, match="learning consent missing"):
        conn.execute(
            "INSERT INTO corrections (source_id, masked_text, field, created_at, letter_id)"
            " VALUES ('user-a', 'text', 'sender', '2026-12-19T10:00:00', 'a')")
    assert conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0


def test_default_path_resolved_at_call_time(tmp_path, monkeypatch):
    target = tmp_path / "iso.db"
    monkeypatch.setattr(db, "DB_PATH", target)
    data_dir = Path(config.DATA_DIR)
    before = {p for p in data_dir.rglob("*")} if data_dir.exists() else set()
    direct = db.connect()
    mem = memory.Memory()
    try:
        for connection in (direct, mem.db):
            file = connection.execute("PRAGMA database_list").fetchone()["file"]
            assert Path(file).resolve() == target.resolve()
        assert target.exists()
    finally:
        direct.close()
        mem.close()
    after = {p for p in data_dir.rglob("*")} if data_dir.exists() else set()
    assert after == before, f"neue Dateien unter DATA_DIR: {sorted(after - before)}"
