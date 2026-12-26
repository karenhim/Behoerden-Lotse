import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llm import Reply  # noqa: E402
from privacy import mask  # noqa: E402


class FakeLLM:
    """Stands in for llm.LLM: answers by purpose, no network.

    extraction: answers from `answers[letter id]`, found by the letter text. A
    deadline is only right if the prompt contains a rule mentioning 'bis zum'
    (or the letter has no 'bis zum'), which lets tests check the rule gate.
    """

    def __init__(self, gold, proposals=None):
        self.gold = gold
        self.proposals = proposals or []
        self.calls = []

    def _usage(self, purpose):
        return {"purpose": purpose, "model": "fake", "input_tokens": 100, "output_tokens": 20,
                "cost_eur": 0.0001}

    def __call__(self, *, model, messages, purpose="", **kw):
        self.calls.append(purpose)
        content = messages[0]["content"]
        if purpose == "extraction":
            entry = next(e for e in self.gold if mask(e["text"])[:40] in content)
            g = dict(entry["gold"])
            if "bis zum" in entry["text"] and "bis zum" not in content.split("## Letter")[0]:
                g["deadline"] = None  # the model misses the deadline without the rule
            data = {**g, "letter_type": entry["letter_type"],
                    "confidence": {"sender": 0.9, "deadline": 0.8, "action": 0.7}}
            return Reply(text="", data=data, usage=self._usage(purpose))
        if purpose == "judge":
            return Reply(text="", data={"same": True, "reason": "fake"}, usage=self._usage(purpose))
        if purpose == "reflection":
            return Reply(text="", data={"rules": self.proposals}, usage=self._usage(purpose))
        if purpose == "explainer":
            return Reply(text="One. Two. Three.", usage=self._usage(purpose))
        raise AssertionError(f"unexpected purpose {purpose}")

    def count_tokens(self, **kw):
        return 1000


@pytest.fixture
def fake_llm_cls():
    return FakeLLM


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    """Redirect every file the code writes into tmp_path."""
    import db, harness, reflection, sweep
    monkeypatch.setattr(harness, "HARNESS_DIR", tmp_path / "harnesses")
    monkeypatch.setattr(sweep, "RUNS_PATH", tmp_path / "runs" / "runs.jsonl")
    monkeypatch.setattr(reflection, "RULES_DIR", tmp_path / "rules")
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "lotse.db")
    return tmp_path


class WebClient:
    """Tiny HTTP client for the test server; headers come back lower-cased."""

    def __init__(self, port, lotse):
        self.port = port
        self.lotse = lotse

    def request(self, method, path, body=None, headers=None, lotse_header=True):
        import http.client
        sent = dict(headers or {})
        if lotse_header:
            sent["X-Lotse"] = "1"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.request(method, path, body=body, headers=sent)
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, {k.lower(): v for k, v in resp.getheaders()}, data
        finally:
            conn.close()


@pytest.fixture
def lotse(tmp_path):
    """core.Lotse on a throwaway lotse.db with the fake model (closed afterwards: Windows)."""
    import core
    from sweep import load_gold
    instance = core.Lotse.open(tmp_path / "lotse.db", FakeLLM(load_gold()))
    yield instance
    instance.close()


@pytest.fixture
def web(lotse):
    """The real HTTP handler on 127.0.0.1:<free port>, served from a background thread."""
    import threading
    from http.server import HTTPServer

    import app
    old_lotse = app.STATE["lotse"]
    app.STATE["lotse"] = lotse
    server = HTTPServer(("127.0.0.1", 0), app.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield WebClient(server.server_address[1], lotse)
    server.shutdown()
    server.server_close()
    app.STATE["lotse"] = old_lotse


@pytest.fixture
def net_guard():
    """Blocks every connection except loopback for the test, in every thread of this process."""
    from netguard import NetGuard
    guard = NetGuard().install()
    yield guard
    guard.uninstall()


class OfflineApp:
    """The product start path `app.configure(offline=True)` behind a real HTTP server.

    `restart()` closes the server and the core and opens the same database file again, as a
    new program start would."""

    def __init__(self, db_path, responses=None):
        self.db_path = db_path
        self.responses = responses
        self.client = None
        self._server = None
        self.start()

    def start(self):
        import threading
        from http.server import HTTPServer

        import app
        lotse = app.configure(offline=True, db=self.db_path, responses=self.responses)
        self._server = HTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.client = WebClient(self._server.server_address[1], lotse)

    def stop(self):
        import app
        self._server.shutdown()
        self._server.server_close()
        self.client.lotse.close()
        app.STATE.update(lotse=None, offline=False)

    def restart(self):
        self.stop()
        self.start()
        return self.client


@pytest.fixture
def offline_app(tmp_path, net_guard, monkeypatch):
    """Offline app on an empty temporary database, without any credentials, network blocked."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    import app
    saved = dict(app.STATE)
    instance = OfflineApp(tmp_path / "lotse.db")
    yield instance
    instance.stop()
    app.STATE.update(saved)


@pytest.fixture
def letter_file(tmp_path, lotse):
    """Factory: writes a letter into tmp_path and teaches the fake model its gold answer.

    The fake model finds a letter by the first 40 characters of the masked text, so every
    letter needs a unique first line (Pitfall 12).
    """
    counter = [0]

    def make(text, gold, letter_type="finanzamt", name="brief.txt"):
        counter[0] += 1
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        lotse.llm.gold.append({"id": f"custom-{counter[0]}", "letter_type": letter_type,
                               "text": text, "gold": gold})
        return path

    return make


LEGACY_PRED = {"sender": "Finanzamt Altbestand", "deadline": "2027-01-15",
               "action": "Unterlagen senden"}


def make_legacy_db(folder):
    """A real schema-001 database (only 001 applied, user_version 1) with old rows in it.

    Holds a stored letter with a learning correction, an unsaved letter without content,
    a legacy correction without letter and one cost row. Returns the path.
    """
    import json
    import shutil
    import sqlite3

    import db

    only_001 = Path(folder) / "only-001"
    only_001.mkdir(parents=True)
    shutil.copy(db.MIGRATIONS / "001_init.sql", only_001 / "001_init.sql")
    path = Path(folder) / "legacy" / "lotse.db"
    path.parent.mkdir()
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    db.migrate(conn, migrations_dir=only_001)
    now = "2026-12-19T10:00:00"
    conn.execute(
        "INSERT INTO letter (id, created_at, harness_version, consent_send, consent_store,"
        " consent_learn, consent_at, letter_type, masked_text, pred_json, conf_json,"
        " explanation_text, explanation_label, examples_json, over_token_cap, tokens, cost_eur,"
        " seconds, corrected_at) VALUES ('aaaaaaaaaa', ?, 'v0', 1, 1, 1, ?, 'finanzamt',"
        " 'Finanzamt Altbestand bittet um Unterlagen. Frist: 15.01.2027', ?, '{}', 'Kurz.',"
        " 'KI-generiert', '[]', 0, 10, 0.001, 1.5, ?)",
        (now, now, json.dumps(LEGACY_PRED), now))
    conn.execute(
        "INSERT INTO letter (id, created_at, harness_version, consent_send, consent_store,"
        " consent_learn, consent_at, explanation_label, over_token_cap, tokens, cost_eur, seconds)"
        " VALUES ('bbbbbbbbbb', ?, 'v0', 1, 0, 0, ?, 'KI-generiert', 0, 5, 0.0005, 0.5)",
        (now, now))
    conn.execute(
        "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
        " created_at, origin, letter_id) VALUES ('user-aaaaaaaaaa', 'finanzamt', 'Text', 'deadline',"
        " '2027-01-15', '2027-01-20', ?, 'user', 'aaaaaaaaaa')", (now,))
    conn.execute(
        "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
        " created_at, origin) VALUES ('old-1', 'finanzamt', 'Alt', 'sender', 'x', 'y', ?, 'legacy')",
        (now,))
    conn.execute(
        "INSERT INTO usage (ts, purpose, model, input_tokens, output_tokens, cost_eur)"
        " VALUES (?, 'extraction', 'fake', 100, 20, 0.0001)", (now,))
    conn.close()
    return path


def snapshot_rows(conn):
    """Every row of the schema-001 tables plus user_version, comparable before and after."""
    result = {"user_version": conn.execute("PRAGMA user_version").fetchone()[0]}
    for table in ("letter", "corrections", "usage"):
        rows = conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
        result[table] = [tuple(r) for r in rows]
    return result


@pytest.fixture
def legacy_db(tmp_path):
    return make_legacy_db(tmp_path)
