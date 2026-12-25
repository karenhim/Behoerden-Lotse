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


def migration_numbers():
    return sorted(int(p.name[:3]) for p in db.MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))


def test_fresh_db_has_latest_schema_version(conn):
    assert migration_numbers() == [1, 2]
    assert conn.execute("PRAGMA user_version").fetchone()[0] == migration_numbers()[-1]
    assert {"letter", "corrections", "usage"} <= tables(conn)
    assert {"review_draft", "application", "confirmed_card", "card_task", "card_evidence",
            "learning_event"} <= tables(conn)


def test_migrate_twice_is_noop(tmp_path):
    first = db.connect(tmp_path / "x.db")
    before = first.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
    first.close()
    second = db.connect(tmp_path / "x.db")
    try:
        assert second.execute("PRAGMA user_version").fetchone()[0] == migration_numbers()[-1]
        after = second.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
        assert [tuple(r) for r in after] == [tuple(r) for r in before]
        assert len(after) == len(before)
    finally:
        second.close()


def test_failed_migration_rolls_back_including_user_version(conn, tmp_path):
    """The real sequence 001, 002 is applied; a broken follow-up 003 changes nothing."""
    folder = tmp_path / "migrations"
    folder.mkdir()
    for path in db.MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"):
        shutil.copy(path, folder / path.name)
    (folder / "003_broken.sql").write_text(
        "CREATE TABLE ok(x);\nINSERT INTO nope VALUES(1);\n", encoding="utf-8")
    latest = migration_numbers()[-1]
    before = tables(conn)
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(conn, migrations_dir=folder)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == latest
    assert "ok" not in tables(conn)
    assert tables(conn) == before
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


# --- Plan 02-04: Schema 002 über echtem Altbestand, Rückweg und Invarianten -----------------

from conftest import make_legacy_db, snapshot_rows  # noqa: E402


def open_raw(path):
    connection = sqlite3.connect(path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def test_migration_002_keeps_every_legacy_row_and_is_idempotent(legacy_db):
    raw = open_raw(legacy_db)
    before = snapshot_rows(raw)
    raw.close()
    assert before["user_version"] == 1 and len(before["letter"]) == 2
    assert len(before["corrections"]) == 2 and len(before["usage"]) == 1

    first = db.connect(legacy_db)  # applies 002
    try:
        after_first = snapshot_rows(first)
        schema_first = first.execute("SELECT type, name, sql FROM sqlite_master ORDER BY 2").fetchall()
        assert first.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert first.execute("PRAGMA foreign_key_check").fetchall() == []
    finally:
        first.close()
    assert after_first == {**before, "user_version": 2}

    second = db.connect(legacy_db)  # second run: nothing changes
    try:
        assert snapshot_rows(second) == after_first
        assert [tuple(r) for r in second.execute(
            "SELECT type, name, sql FROM sqlite_master ORDER BY 2")] == [tuple(r) for r in schema_first]
        for table in ("review_draft", "application", "confirmed_card", "card_task",
                      "card_evidence", "learning_event"):
            assert second.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0, table
    finally:
        second.close()


def test_migration_002_marks_nothing_as_confirmed(legacy_db):
    conn = db.connect(legacy_db)
    try:
        assert conn.execute("SELECT COUNT(*) FROM confirmed_card").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM review_draft").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM learning_event").fetchone()[0] == 0
    finally:
        conn.close()


def test_failing_002_leaves_legacy_data_and_version_untouched(legacy_db, tmp_path):
    folder = tmp_path / "faulty"
    folder.mkdir()
    shutil.copy(db.MIGRATIONS / "001_init.sql", folder / "001_init.sql")
    # the real 002 up to its last statement, then a defect: everything before must roll back
    real = (db.MIGRATIONS / "002_case_review.sql").read_text(encoding="utf-8")
    (folder / "002_case_review.sql").write_text(real + "\nINSERT INTO nope VALUES (1);\n",
                                                encoding="utf-8")
    raw = open_raw(legacy_db)
    before = snapshot_rows(raw)
    names_before = tables(raw)
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(raw, migrations_dir=folder)
    assert snapshot_rows(raw) == before
    assert tables(raw) == names_before and raw.in_transaction is False
    raw.close()


def test_backup_restore_roundtrip_with_wal(tmp_path):
    """Rückweg: Sicherung per SQLite-Backup-API (inkl. WAL) und Wiederherstellung auf Schema 001."""
    legacy = make_legacy_db(tmp_path)
    live = open_raw(legacy)
    live.execute("PRAGMA wal_autocheckpoint=0")  # keep new rows in the -wal file
    live.execute("INSERT INTO usage (ts, purpose, model, input_tokens, output_tokens, cost_eur)"
                 " VALUES ('2026-12-20T09:00:00', 'ocr', 'fake', 1, 1, 0.0)")
    wal = Path(str(legacy) + "-wal")
    assert wal.exists() and wal.stat().st_size > 0  # the row only lives in the WAL so far
    before = snapshot_rows(live)

    backup_path = tmp_path / "backup" / "lotse-vor-002.db"
    backup_path.parent.mkdir()
    target = sqlite3.connect(backup_path)
    live.backup(target)  # consistent copy including WAL content
    target.close()
    live.close()

    migrated = db.connect(legacy)  # first real migration, then new data
    try:
        migrated.execute("INSERT INTO usage (ts, purpose, model, input_tokens, output_tokens,"
                         " cost_eur) VALUES ('2026-12-21T09:00:00', 'ocr', 'fake', 2, 2, 0.0)")
        assert snapshot_rows(migrated)["user_version"] == 2
    finally:
        migrated.close()

    restored_path = tmp_path / "restored.db"  # restore = backup API from the backup file
    source = sqlite3.connect(backup_path)
    restored = sqlite3.connect(restored_path)
    source.backup(restored)
    source.close()
    restored.row_factory = sqlite3.Row
    try:
        assert snapshot_rows(restored) == before
        assert "confirmed_card" not in tables(restored)  # old app sees exactly schema 001
    finally:
        restored.close()

    again = db.connect(restored_path)  # and the restored copy can migrate forward again
    try:
        assert snapshot_rows(again) == {**before, "user_version": 2}
    finally:
        again.close()


def seed_card(conn, letter_id="a", learn=1):
    """Synthetic rows for the schema invariants: letter, draft, application, card."""
    conn.execute(LETTER_SQL, (letter_id, 1, learn))
    conn.execute("INSERT INTO review_draft (id, letter_id, original_json, created_at, updated_at)"
                 " VALUES (?, ?, '{}', 'now', 'now')", (f"d-{letter_id}", letter_id))
    conn.execute("INSERT INTO application (id, authority, authority_key, name, name_key, goal,"
                 " created_at) VALUES (?, ?, ?, 'BAföG-Antrag', 'bafög-antrag', 'Ziel', 'now')",
                 (f"app-{letter_id}", f"Amt {letter_id}", f"amt {letter_id}"))
    conn.execute("INSERT INTO confirmed_card (id, draft_id, letter_id, application_id, authority,"
                 " sender, goal, confirmed_version, end_values_json, confirmed_at)"
                 " VALUES (?, ?, ?, ?, 'Amt', 'Amt', 'Ziel', 1, '{}', 'now')",
                 (f"c-{letter_id}", f"d-{letter_id}", letter_id, f"app-{letter_id}"))


def test_schema_002_invariants(conn):
    seed_card(conn, "a")
    # one card per draft and per letter
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO confirmed_card (id, draft_id, letter_id, application_id,"
                     " authority, sender, goal, confirmed_version, end_values_json, confirmed_at)"
                     " VALUES ('c2', 'd-a', 'a', 'app-a', 'Amt', 'Amt', 'Ziel', 1, '{}', 'now')")
    # application names are unique per authority after normalisation
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO application (id, authority, authority_key, name, name_key,"
                     " goal, created_at) VALUES ('app-2', 'AMT A', 'amt a', 'bafög-antrag ',"
                     " 'bafög-antrag', 'Ziel', 'now')")
    conn.execute("INSERT INTO application (id, authority, authority_key, name, name_key, goal,"
                 " created_at) VALUES ('app-3', 'Anderes Amt', 'anderes amt', 'BAföG-Antrag',"
                 " 'bafög-antrag', 'Ziel', 'now')")
    # evidence: a non-empty span with a role from the fixed list
    insert_ev = ("INSERT INTO card_evidence (card_id, role, source_letter_id, span_start,"
                 " span_stop, quote) VALUES ('c-a', ?, 'a', ?, ?, 'x')")
    conn.execute(insert_ev, ("deadline", 1, 2))
    for role, start, stop in (("mood", 1, 2), ("deadline", 5, 5)):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(insert_ev, (role, start, stop))
    # no draft or confirmed card without the letter's storing consent
    conn.execute(LETTER_SQL, ("b", 0, 0))
    with pytest.raises(sqlite3.IntegrityError, match="storing consent missing"):
        conn.execute("INSERT INTO review_draft (id, letter_id, original_json, created_at,"
                     " updated_at) VALUES ('d-b', 'b', '{}', 'now', 'now')")
    # the original analysis of a draft never changes
    with pytest.raises(sqlite3.IntegrityError, match="original analysis is immutable"):
        conn.execute("UPDATE review_draft SET original_json = '{\"x\": 1}' WHERE id = 'd-a'")


def test_learning_event_invariants_on_synthetic_rows(conn):
    seed_card(conn, "a", learn=1)
    seed_card(conn, "n", learn=0)
    insert = ("INSERT INTO learning_event (letter_id, card_id, checkpoint, event_type,"
              " original_masked, final_masked, created_at)"
              " VALUES (?, ?, ?, ?, 'alt', 'neu', 'now')")
    conn.execute(insert, ("a", "c-a", "summary", "corrected"))
    conn.execute(insert, ("a", "c-a", "authority", "confirmed_unchanged"))
    conn.execute(insert, ("a", "c-a", "goal", "confirmed_after_edit"))
    with pytest.raises(sqlite3.IntegrityError):  # once per card and checkpoint
        conn.execute(insert, ("a", "c-a", "summary", "corrected"))
    with pytest.raises(sqlite3.IntegrityError):  # fixed checkpoints and event types
        conn.execute(insert, ("a", "c-a", "milestone", "corrected"))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(insert, ("a", "c-a", "goal", "guessed"))
    with pytest.raises(sqlite3.IntegrityError, match="learning consent missing"):
        conn.execute(insert, ("n", "c-n", "summary", "corrected"))
    with pytest.raises(sqlite3.IntegrityError, match="card does not belong to letter"):
        conn.execute(insert, ("a", "c-n", "summary", "corrected"))
    assert conn.execute("SELECT COUNT(*) FROM learning_event").fetchone()[0] == 3
