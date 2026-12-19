"""The single SQLite file (data/lotse.db): connection, transactions, migrations.

Migrations are plain SQL files migrations/NNN_name.sql. PRAGMA user_version holds the
number of the last applied one. Each file runs in its own transaction together with
the version bump, so a failed migration leaves nothing half applied.

The connection is in autocommit mode (isolation_level=None); every write that must be
atomic goes through `tx`. core.py is the only module that opens write transactions.
"""
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from config import DATA_DIR

MIGRATIONS = Path(__file__).parent / "migrations"
DB_PATH = DATA_DIR / "lotse.db"

_MIGRATION_FILE = re.compile(r"^(\d{3})_.*\.sql$")


def connect(path=None):
    """Open (and migrate) the database. Without a path, DB_PATH is read at call time."""
    path = Path(DB_PATH if path is None else path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: tests serve the single-threaded HTTPServer from a background
    # thread; the app itself stays single-threaded.
    conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    migrate(conn)
    return conn


@contextmanager
def tx(conn):
    """One write transaction: commit on success, roll back on any exception."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def migrate(conn, migrations_dir=MIGRATIONS):
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    files = []
    for p in Path(migrations_dir).iterdir():
        m = _MIGRATION_FILE.match(p.name)
        if m and int(m.group(1)) > current:
            files.append((int(m.group(1)), p))
    for number, path in sorted(files):
        script = (f"BEGIN IMMEDIATE;\n{path.read_text(encoding='utf-8')}\n"
                  f"PRAGMA user_version = {number};\nCOMMIT;")
        try:
            conn.executescript(script)
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
