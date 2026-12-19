"""The shared core: every feature lives here; web app and later front ends only call it.

core.py is the only module that opens write transactions (db.tx). The model call
(pipeline.analyze) always happens before a transaction is opened, never inside one.
"""
import json
import sqlite3
import time
import uuid
from pathlib import Path

import db
import privacy
from extractor import FIELDS
from grader import normalize_date
from harness import load_harness
from ics import make_ics
from memory import Memory
import pipeline

SEND_REQUIRED_MESSAGE = "Ohne Senden kann der Lotse den Brief nicht lesen."
LEARN_REQUIRED_MESSAGE = ("Für diesen Brief liegt keine Einwilligung zum Lernen vor. "
                          "Es wurde nichts gespeichert.")


class CoreError(Exception):
    """Base class for errors the web layer may show to the user."""

    def __init__(self, message=""):
        super().__init__(message)
        self.message = message


class ConsentError(CoreError):
    def __init__(self, which, message):
        super().__init__(message)
        self.which = which


class NotFound(CoreError):
    pass


def normalize_consent(send=False, store=False, learn=False):
    """Missing consent counts as refused (D-01); learning needs storing (D-23)."""
    if not send:
        raise ConsentError("send", SEND_REQUIRED_MESSAGE)
    return {"send": True, "store": bool(store), "learn": bool(store) and bool(learn)}


def _insert_usage(conn, record):
    conn.execute(
        "INSERT INTO usage (ts, purpose, model, input_tokens, output_tokens, cost_eur)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (record["ts"], record["purpose"], record["model"], record["input_tokens"],
         record["output_tokens"], record["cost_eur"]))


def record_usage(record, path=None):
    """One cost row in its own short transaction, for callers without a Lotse (D-24)."""
    conn = db.connect(path or db.DB_PATH)  # resolved at call time, tests redirect DB_PATH
    try:
        with db.tx(conn):
            _insert_usage(conn, record)
    finally:
        conn.close()


class Lotse:
    def __init__(self, conn, llm, harness_version="v0"):
        self.conn = conn
        self.llm = llm
        if hasattr(llm, "on_usage"):  # a real llm.LLM: costs go into the same file as the letters
            llm.on_usage = self.record_usage
        self.harness_version = harness_version
        self.memory = Memory(conn)

    @classmethod
    def open(cls, path=None, llm=None, harness_version="v0"):
        return cls(db.connect(path or db.DB_PATH), llm, harness_version)

    def start_letter(self, path, *, send=False, store=False, learn=False, lang="de",
                     use_memory=True):
        consent = normalize_consent(send, store, learn)
        harness = load_harness(self.harness_version)
        harness.use_memory = use_memory
        result = pipeline.analyze(path, harness, self.llm, self.memory, lang)  # no open tx here

        keep = consent["store"]  # without storing, the row carries no content (D-26)
        with db.tx(self.conn):
            self.conn.execute(
                "INSERT INTO letter (id, created_at, harness_version, consent_send,"
                " consent_store, consent_learn, consent_at, letter_type, masked_text, pred_json,"
                " conf_json, explanation_text, explanation_label, examples_json, over_token_cap,"
                " tokens, cost_eur, seconds)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (result["id"], result["created_at"], result["harness_version"],
                 1, int(consent["store"]), int(consent["learn"]),
                 time.strftime("%Y-%m-%dT%H:%M:%S"),
                 result["letter_type"] if keep else None,
                 result["masked_text"] if keep else None,
                 _dumps(result["prediction"]) if keep else None,
                 _dumps(result["confidence"]) if keep else None,
                 result["explanation"]["text"] if keep else None,
                 result["explanation"]["label"],
                 _dumps(result["examples_used"]) if keep else None,
                 int(bool(result["over_token_cap"])), result["tokens"], result["cost_eur"],
                 result["seconds"]))
        result["consent"] = consent
        result["saved"] = consent["store"]
        result["memory_size"] = self.memory.count()
        return result

    def correct_letter(self, letter_id, field, value):
        """Store one corrected field in the memory; only with the letter's learning consent."""
        if field not in FIELDS:
            raise CoreError("Feld muss sender, deadline oder action sein.")
        row = self.conn.execute(
            "SELECT id, letter_type, masked_text, pred_json, consent_learn FROM letter"
            " WHERE id = ?", (letter_id,)).fetchone()
        if row is None:
            raise NotFound("Unbekannter Brief.")
        if row["consent_learn"] != 1:  # before any write (D-04)
            raise ConsentError("learn", LEARN_REQUIRED_MESSAGE)
        right = normalize_date(value) if field == "deadline" else str(value).strip()
        if right is not None:
            right = privacy.mask(right)  # typed corrections are stored masked too (DATA-03)
        wrong = json.loads(row["pred_json"])[field]
        with db.tx(self.conn):
            self.memory.add(source_id=f"user-{letter_id}", letter_type=row["letter_type"],
                            masked_text=row["masked_text"], field=field, wrong=wrong,
                            right=right, letter_id=letter_id)
            self.conn.execute("UPDATE letter SET corrected_at = ? WHERE id = ?",
                              (time.strftime("%Y-%m-%dT%H:%M:%S"), letter_id))
        return {"letter_id": letter_id, "field": field, "wrong": wrong, "right": right,
                "saved": True, "memory_size": self.memory.count()}

    def ics_for(self, letter_id):
        """Calendar file from the stored values; None without stored deadline (A11)."""
        row = self.conn.execute(
            "SELECT consent_store, pred_json, explanation_text FROM letter WHERE id = ?",
            (letter_id,)).fetchone()
        if row is None:
            raise NotFound("Unbekannter Brief.")
        if not row["consent_store"] or not row["pred_json"]:
            return None
        pred = json.loads(row["pred_json"])
        if not pred.get("deadline"):
            return None
        return make_ics(pred["deadline"], f"Frist: {pred['action']}",
                        f"{pred['sender']}\n{row['explanation_text']}")

    def overview(self):
        """Stored letters, newest first: what the authority overview shows (D-06, D-26).

        Legacy corrections live only in `corrections` and never appear here (D-10).
        """
        rows = self.conn.execute(
            "SELECT id, created_at, letter_type, pred_json, corrected_at FROM letter"
            " WHERE consent_store = 1 ORDER BY created_at DESC, rowid DESC").fetchall()
        letters = []
        for row in rows:
            pred = json.loads(row["pred_json"])
            letters.append({"id": row["id"], "created_at": row["created_at"],
                            "letter_type": row["letter_type"], "sender": pred.get("sender"),
                            "deadline": pred.get("deadline"), "action": pred.get("action"),
                            "corrected": row["corrected_at"] is not None})
        return letters

    def dashboard(self):
        """Numbers for the learning dashboard: consents, user corrections, legacy count (D-06).

        Legacy corrections (origin='legacy') are only counted, never listed with the user's own
        corrections (D-10). core.py never imports analysis (pilot_stats lives here, FUND-07).
        """
        one = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731 (fixed queries)
        corrections = self.conn.execute(
            "SELECT field, wrong, right, created_at, letter_id FROM corrections"
            " WHERE origin = 'user' ORDER BY created_at DESC, id DESC").fetchall()
        return {
            "letters": one("SELECT COUNT(*) FROM letter"),
            "consent": {
                "nur_senden": one("SELECT COUNT(*) FROM letter WHERE consent_store = 0"),
                "speichern": one("SELECT COUNT(*) FROM letter"
                                 " WHERE consent_store = 1 AND consent_learn = 0"),
                "speichern_lernen": one("SELECT COUNT(*) FROM letter WHERE consent_learn = 1"),
            },
            "user_corrections": [dict(row) for row in corrections],
            "legacy_corrections": one("SELECT COUNT(*) FROM corrections WHERE origin = 'legacy'"),
            "stats": self.pilot_stats(),
        }

    def pilot_stats(self):
        """Correction rate over letters with learning consent, plus cost and time averages."""
        one = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731 (fixed queries)
        results = one("SELECT COUNT(*) FROM letter")
        learn_consented = one("SELECT COUNT(*) FROM letter WHERE consent_learn = 1")
        corrected = one("SELECT COUNT(*) FROM letter WHERE corrected_at IS NOT NULL")
        cost = one("SELECT AVG(cost_eur) FROM letter")
        seconds = one("SELECT AVG(seconds) FROM letter")
        return {
            "results": results,
            "learn_consented": learn_consented,
            "corrected": corrected,
            "correction_rate": round(corrected / learn_consented, 3) if learn_consented else None,
            "eur_per_letter": round(cost, 6) if cost is not None else None,
            "seconds_per_letter": round(seconds, 1) if seconds is not None else None,
        }

    def import_legacy(self, source_path, dry_run=False):
        """Take the old data/memory.db corrections over as origin='legacy' (D-10, D-17).

        The source is opened read-only. One transaction inserts everything or nothing;
        rows whose (source_id, field) already exist are skipped, so a second run changes
        nothing. created_at stays as it was, so the old rows never count as new user input.
        """
        src = Path(source_path)
        if not src.is_file():
            raise NotFound(f"Keine Datei {src}: nichts zu importieren.")
        source = sqlite3.connect(src.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            rows = source.execute(
                "SELECT source_id, letter_type, masked_text, field, wrong, right, created_at"
                " FROM corrections ORDER BY id").fetchall()
        except sqlite3.OperationalError as exc:
            raise CoreError(f"{src} hat keine lesbare Tabelle corrections: {exc}") from exc
        finally:
            source.close()

        if dry_run:  # count what would be inserted; write nothing
            known = {(r["source_id"], r["field"]) for r in
                     self.conn.execute("SELECT source_id, field FROM corrections")}
            fresh, seen = 0, set()
            for row in rows:
                key = (row[0], row[3])
                if row[0] is None or (key not in known and key not in seen):
                    fresh += 1
                seen.add(key)
            return {"read": len(rows), "inserted": fresh, "skipped": len(rows) - fresh,
                    "dry_run": True}

        before = self.memory.count()
        with db.tx(self.conn):
            self.conn.executemany(
                "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong,"
                " right, created_at, origin) VALUES (?, ?, ?, ?, ?, ?, ?, 'legacy')"
                " ON CONFLICT(source_id, field) DO NOTHING", [tuple(r) for r in rows])
            inserted = self.memory.count() - before
        return {"read": len(rows), "inserted": inserted, "skipped": len(rows) - inserted,
                "dry_run": False}

    def record_usage(self, record):
        """Cost row after a model reply, in its own short transaction (D-24, D-28)."""
        with db.tx(self.conn):
            _insert_usage(self.conn, record)

    def close(self):
        self.conn.close()


def _dumps(value):
    return json.dumps(value, ensure_ascii=False)
