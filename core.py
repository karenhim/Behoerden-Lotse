"""The shared core: every feature lives here; web app and later front ends only call it.

core.py is the only module that opens write transactions (db.tx). The model call
(pipeline.analyze) always happens before a transaction is opened, never inside one.
"""
import json
import re
import sqlite3
import time
import unicodedata
import uuid
from datetime import date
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
NOT_STORED_MESSAGE = ("Dieser Brief wurde nicht gespeichert. Ohne Speichern gibt es nichts zu "
                      "bestätigen.")
KI_LABEL = "KI-generiert – bitte Original prüfen"

AREAS = ("summary", "authority", "goal")  # the three review areas of the final view (D-11)
MAX_TEXT, MAX_ACTION, MAX_TASKS = 300, 500, 20
_ID = re.compile(r"^[0-9a-f]{10}$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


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


class ConflictError(CoreError):
    """A concurrent or different confirmation; `state` is the current review state."""

    def __init__(self, message, state=None):
        super().__init__(message)
        self.state = state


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


# --- Review helpers: proposal, validation of end values (plan 02-04) ---------------------------

def _norm_key(text):
    """Comparison key for names: Unicode NFKC, case-folded, single spaces."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def _masked(text):
    return privacy.mask(str(text).strip()) if text is not None else None


def _proposal_from_prediction(pred):
    """The AI proposal for the three review areas, from the stored (masked) prediction.

    Without evidence (old rows, models that returned no card) the single sender/action/deadline
    triple becomes the only task and the goal stays empty for the student to fill in.
    The authority and the application name are plain defaults here; plan 02-05 adds the
    authority list and the semester-based suggestion.
    """
    card = pred.get("evidence")
    if card:
        sender = (card["sender"] or {}).get("value") or pred.get("sender")
        goal = (card["goal"] or {}).get("value")
        letter_date = (card["letter_date"] or {}).get("value")
        tasks = [{"ref": i, "action": _masked(task["action"]["value"]),
                  "deadline": (task.get("deadline") or {}).get("value")}
                 for i, task in enumerate(card["tasks"])]
    else:
        sender, goal, letter_date = pred.get("sender"), None, None
        tasks = ([{"ref": 0, "action": _masked(pred["action"]), "deadline": pred.get("deadline")}]
                 if pred.get("action") else [])
    sender = _masked(sender) or ""
    return {"summary": {"sender": sender, "goal": _masked(goal) or "", "tasks": tasks},
            "authority": {"name": sender},
            "goal": {"mode": "new", "name": "BAföG-Antrag"},
            "letter_date": letter_date}


def _object(value, keys, what):
    if not isinstance(value, dict):
        raise CoreError(f"{what}: ungültige Angabe.")
    unknown = set(value) - set(keys)
    if unknown:
        raise CoreError(f"{what}: unbekannte Felder ({', '.join(sorted(map(str, unknown)))}).")
    missing = set(keys) - set(value)
    if missing:
        raise CoreError(f"{what}: es fehlt {', '.join(sorted(missing))}.")
    return value


def _text(value, what, limit):
    if not isinstance(value, str):
        raise CoreError(f"{what}: bitte Text eingeben.")
    value = privacy.mask(" ".join(value.split()))  # typed texts are stored masked (DATA-03)
    if not value:
        raise CoreError(f"{what}: darf nicht leer sein.")
    if len(value) > limit:
        raise CoreError(f"{what}: höchstens {limit} Zeichen.")
    return value


def _clean_area(area, value, proposal):
    """Validate one area of end values and return it in canonical, masked form."""
    if area == "summary":
        _object(value, ("sender", "goal", "tasks"), "Zusammenfassung")
        tasks = value["tasks"]
        if not isinstance(tasks, list) or len(tasks) > MAX_TASKS:
            raise CoreError("Zusammenfassung: Aufgaben müssen eine Liste sein.")
        known = len(proposal["summary"]["tasks"])
        cleaned, seen = [], set()
        for task in tasks:
            _object(task, ("ref", "action", "deadline"), "Aufgabe")
            ref = task["ref"]
            if isinstance(ref, bool) or not isinstance(ref, int) or not 0 <= ref < known:
                raise CoreError("Aufgabe: unbekannte Aufgabe.")
            if ref in seen:
                raise CoreError("Aufgabe: jede Aufgabe nur einmal.")
            seen.add(ref)
            deadline = task["deadline"]
            if deadline is not None:
                if not isinstance(deadline, str) or not _ISO_DATE.match(deadline):
                    raise CoreError("Frist: bitte ein Datum im Format JJJJ-MM-TT angeben.")
                try:
                    date.fromisoformat(deadline)
                except ValueError:
                    raise CoreError("Frist: das Datum gibt es nicht.") from None
            cleaned.append({"ref": ref, "action": _text(task["action"], "Aufgabe", MAX_ACTION),
                            "deadline": deadline})
        return {"sender": _text(value["sender"], "Absender", MAX_TEXT),
                "goal": _text(value["goal"], "Ziel", MAX_TEXT),
                "tasks": sorted(cleaned, key=lambda task: task["ref"])}
    if area == "authority":
        _object(value, ("name",), "Behörde")
        return {"name": _text(value["name"], "Behörde", MAX_TEXT)}
    if area == "goal":
        if not isinstance(value, dict) or value.get("mode") not in ("new", "existing"):
            raise CoreError("Antrag: bitte einen Antrag wählen oder neu anlegen.")
        if value["mode"] == "new":
            _object(value, ("mode", "name"), "Antrag")
            return {"mode": "new", "name": _text(value["name"], "Antragsname", MAX_TEXT)}
        _object(value, ("mode", "application_id"), "Antrag")
        if not isinstance(value["application_id"], str) or not _ID.match(value["application_id"]):
            raise CoreError("Antrag: unbekannter Antrag.")
        return {"mode": "existing", "application_id": value["application_id"]}
    raise CoreError(f"Unbekannter Bereich: {area}.")


def _clean_values(end_values, proposal, *, partial=False):
    if not isinstance(end_values, dict):
        raise CoreError("Ungültige Anfrage.")
    unknown = set(end_values) - set(AREAS)
    if unknown:
        raise CoreError(f"Unbekannte Bereiche: {', '.join(sorted(map(str, unknown)))}.")
    if not partial:
        missing = [a for a in AREAS if a not in end_values]
        if missing:
            raise CoreError(f"Es fehlen Angaben zu: {', '.join(missing)}.")
    elif not end_values:
        raise CoreError("Keine Änderung übermittelt.")
    return {area: _clean_area(area, end_values[area], proposal) for area in AREAS
            if area in end_values}


def _check_version(expected_version):
    if isinstance(expected_version, bool) or not isinstance(expected_version, int):
        raise CoreError("Ungültige Versionskennung.")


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
            if keep:  # an open review draft, never a card: confirming is a separate, deliberate step
                self._insert_draft(result["id"], result["prediction"], "upload")
        result["consent"] = consent
        result["saved"] = consent["store"]
        result["memory_size"] = self.memory.count()
        result["review"] = self.review_state(result["id"]) if keep else None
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

        Each row carries its review status: `legacy_unreviewed` (old row, no confirmation yet),
        `draft` (analysed, not confirmed) or `confirmed`. Legacy corrections live only in
        `corrections` and never appear here (D-10).
        """
        rows = self.conn.execute(
            "SELECT l.id, l.created_at, l.letter_type, l.pred_json, l.corrected_at,"
            " d.status AS draft_status, d.origin AS draft_origin, c.authority AS authority,"
            " a.name AS application FROM letter l"
            " LEFT JOIN review_draft d ON d.letter_id = l.id"
            " LEFT JOIN confirmed_card c ON c.letter_id = l.id"
            " LEFT JOIN application a ON a.id = c.application_id"
            " WHERE l.consent_store = 1 ORDER BY l.created_at DESC, l.rowid DESC").fetchall()
        letters = []
        for row in rows:
            pred = json.loads(row["pred_json"])
            letters.append({"id": row["id"], "created_at": row["created_at"],
                            "letter_type": row["letter_type"], "sender": pred.get("sender"),
                            "deadline": pred.get("deadline"), "action": pred.get("action"),
                            "corrected": row["corrected_at"] is not None,
                            "status": _review_status(row["draft_status"], row["draft_origin"]),
                            "authority": row["authority"], "application": row["application"]})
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

    # --- Review and confirmation (plan 02-04) --------------------------------------------------

    def _insert_draft(self, letter_id, pred, origin):
        """The open draft with the immutable original analysis; call inside a transaction."""
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        original = {"prediction": pred, "proposal": _proposal_from_prediction(pred)}
        draft_id = uuid.uuid4().hex[:10]
        self.conn.execute(
            "INSERT INTO review_draft (id, letter_id, origin, original_json, created_at,"
            " updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (draft_id, letter_id, origin, _dumps(original), now, now))
        return draft_id

    def _locked_draft(self, letter_id, draft_id):
        """Letter row and draft row inside the caller's transaction (creates a legacy draft)."""
        letter = self.conn.execute(
            "SELECT id, consent_store, consent_learn, masked_text, pred_json FROM letter"
            " WHERE id = ?", (letter_id,)).fetchone()
        if letter is None:
            raise NotFound("Unbekannter Brief.")
        if letter["consent_store"] != 1:  # before any write (D-26)
            raise ConsentError("store", NOT_STORED_MESSAGE)
        draft = self.conn.execute("SELECT * FROM review_draft WHERE letter_id = ?",
                                  (letter_id,)).fetchone()
        if draft is None:  # an old stored letter: the review starts from its masked content
            self._insert_draft(letter_id, json.loads(letter["pred_json"]), "legacy")
            draft = self.conn.execute("SELECT * FROM review_draft WHERE letter_id = ?",
                                      (letter_id,)).fetchone()
        if draft_id is not None and draft_id != draft["id"]:
            raise CoreError("Diese Prüfung gehört nicht zu diesem Brief.")
        return letter, draft

    def has_review_draft(self, letter_id):
        return self.conn.execute("SELECT 1 FROM review_draft WHERE letter_id = ?",
                                 (letter_id,)).fetchone() is not None

    def review_state(self, letter_id):
        """Current review state of a stored letter; None for a letter that was not stored.

        `proposal` is the unchanged AI proposal, `current` what the form shows (acknowledged edits
        over the proposal) and is directly usable as end values. A stored letter without draft is
        old stock: status `legacy_unreviewed`, nothing confirmed.
        """
        letter = self.conn.execute(
            "SELECT id, consent_store, consent_learn, pred_json FROM letter WHERE id = ?",
            (letter_id,)).fetchone()
        if letter is None:
            raise NotFound("Unbekannter Brief.")
        if letter["consent_store"] != 1:
            return None
        draft = self.conn.execute("SELECT * FROM review_draft WHERE letter_id = ?",
                                  (letter_id,)).fetchone()
        if draft is None:
            proposal, edits = _proposal_from_prediction(json.loads(letter["pred_json"])), {}
        else:
            proposal, edits = json.loads(draft["original_json"])["proposal"], \
                json.loads(draft["edits_json"])
        card = None
        if draft is not None and draft["status"] == "confirmed":
            card = self._card_for_letter(letter_id)
        return {
            "letter_id": letter_id,
            "draft_id": draft["id"] if draft else None,
            "version": draft["version"] if draft else 1,
            "status": _review_status(draft["status"] if draft else None,
                                     draft["origin"] if draft else None),
            "proposal": {area: proposal[area] for area in AREAS},
            "letter_date": proposal["letter_date"],
            "current": {area: edits[area]["value"] if area in edits else proposal[area]
                        for area in AREAS},
            "touched": {area: bool(edits.get(area, {}).get("touched")) for area in AREAS},
            "card": card,
            "learn": letter["consent_learn"] == 1,
            "ki_label": KI_LABEL,
        }

    def open_review(self, letter_id, draft_id=None):
        """Offer the review for an old stored letter: creates its open draft (idempotent)."""
        with db.tx(self.conn):
            self._locked_draft(letter_id, draft_id)
        return self.review_state(letter_id)

    def review_letter(self, letter_id, end_values, expected_version, draft_id=None):
        """Take over an edited partial draft: only masked end values and observed changes.

        The original always comes from the stored analysis, never from the caller. An area counts
        as edited once its value differed from the original, even after a return to it.
        """
        _check_version(expected_version)
        with db.tx(self.conn):
            letter, draft = self._locked_draft(letter_id, draft_id)
            if draft["status"] == "confirmed":
                raise ConflictError("Dieser Brief ist schon bestätigt.", self.review_state(letter_id))
            if draft["version"] != expected_version:
                raise ConflictError("Die Prüfung wurde inzwischen geändert.",
                                    self.review_state(letter_id))
            proposal = json.loads(draft["original_json"])["proposal"]
            cleaned = _clean_values(end_values, proposal, partial=True)
            old = json.loads(draft["edits_json"])
            edits = dict(old)
            for area, value in cleaned.items():
                touched = bool(old.get(area, {}).get("touched")) or value != proposal[area]
                edits[area] = {"value": value, "touched": touched}
            if edits != old:
                self.conn.execute(
                    "UPDATE review_draft SET edits_json = ?, version = version + 1,"
                    " updated_at = ? WHERE id = ?",
                    (_dumps(edits), time.strftime("%Y-%m-%dT%H:%M:%S"), draft["id"]))
        return self.review_state(letter_id)

    def confirm_letter(self, letter_id, end_values, expected_version, draft_id=None):
        """Confirm all shown values together: exactly one card, or nothing at all.

        Original, consents and version are reloaded here; the caller only supplies end values.
        An identical repeat answers with the card already confirmed, a different second
        confirmation or a stale version is a ConflictError carrying the current state. One
        transaction covers application, card, tasks and evidence (T-02-06).
        """
        _check_version(expected_version)
        with db.tx(self.conn):
            letter, draft = self._locked_draft(letter_id, draft_id)
            original = json.loads(draft["original_json"])
            proposal = original["proposal"]
            cleaned = _clean_values(end_values, proposal)
            canonical = _dumps(cleaned)
            if draft["status"] == "confirmed":
                stored = self.conn.execute(
                    "SELECT end_values_json FROM confirmed_card WHERE letter_id = ?",
                    (letter_id,)).fetchone()
                if stored["end_values_json"] == canonical:
                    return {**self._card_for_letter(letter_id), "already_confirmed": True}
                raise ConflictError("Dieser Brief wurde schon mit anderen Werten bestätigt.",
                                    self.review_state(letter_id))
            if draft["version"] != expected_version:
                raise ConflictError("Die Prüfung wurde inzwischen geändert. Bitte noch einmal "
                                    "prüfen.", self.review_state(letter_id))
            application_id = self._resolve_application(cleaned, letter_id)
            card_id = self._write_card(letter, draft, original, cleaned, application_id, canonical)
            self.conn.execute("UPDATE review_draft SET status = 'confirmed', updated_at = ?"
                              " WHERE id = ?", (time.strftime("%Y-%m-%dT%H:%M:%S"), draft["id"]))
        return {**self._card_for_letter(letter_id), "already_confirmed": False}

    def _resolve_application(self, cleaned, letter_id):
        authority = cleaned["authority"]["name"]
        key = _norm_key(authority)
        choice = cleaned["goal"]
        if choice["mode"] == "existing":
            row = self.conn.execute("SELECT id, authority_key FROM application WHERE id = ?",
                                    (choice["application_id"],)).fetchone()
            if row is None:
                raise CoreError("Antrag: unbekannter Antrag.")
            if row["authority_key"] != key:
                raise CoreError("Dieser Antrag gehört zu einer anderen Behörde.")
            return row["id"]
        name_key = _norm_key(choice["name"])
        clash = self.conn.execute(
            "SELECT name FROM application WHERE authority_key = ? AND name_key = ?",
            (key, name_key)).fetchone()
        if clash is not None:
            raise ConflictError(
                f"Diese Behörde hat schon einen Antrag „{clash['name']}“. Wähle ihn aus oder "
                "vergib einen anderen Namen.", self.review_state(letter_id))
        application_id = uuid.uuid4().hex[:10]
        try:
            self.conn.execute(
                "INSERT INTO application (id, authority, authority_key, name, name_key, goal,"
                " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (application_id, authority, key, choice["name"], name_key,
                 cleaned["summary"]["goal"], time.strftime("%Y-%m-%dT%H:%M:%S")))
        except sqlite3.IntegrityError:  # the unique index is the final word on duplicates
            raise ConflictError("Diese Behörde hat schon einen Antrag mit diesem Namen.",
                                self.review_state(letter_id)) from None
        return application_id

    def _write_card(self, letter, draft, original, cleaned, application_id, canonical):
        prediction, proposal = original["prediction"], original["proposal"]
        evidence = prediction.get("evidence")
        masked_text = letter["masked_text"]
        letter_id, card_id = letter["id"], uuid.uuid4().hex[:10]
        summary = cleaned["summary"]
        self.conn.execute(
            "INSERT INTO confirmed_card (id, draft_id, letter_id, application_id, authority,"
            " sender, goal, letter_date, confirmed_version, end_values_json, confirmed_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (card_id, draft["id"], letter_id, application_id, cleaned["authority"]["name"],
             summary["sender"], summary["goal"], proposal["letter_date"], draft["version"],
             canonical, time.strftime("%Y-%m-%dT%H:%M:%S")))

        def add_evidence(role, entry, matches, task_id=None):
            if not entry:
                return
            span = (entry["start"], entry["stop"])
            if masked_text[span[0]:span[1]] != entry["quote"]:
                raise CoreError("Die Belegstelle passt nicht zum gespeicherten Brieftext.")
            self.conn.execute(
                "INSERT INTO card_evidence (card_id, task_id, role, source_letter_id,"
                " letter_date, span_start, span_stop, quote, value_matches)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (card_id, task_id, role, letter_id, proposal["letter_date"], span[0], span[1],
                 entry["quote"], int(matches)))

        if evidence:
            add_evidence("sender", evidence["sender"],
                         bool(evidence["sender"]) and evidence["sender"]["value"] == summary["sender"])
            add_evidence("goal", evidence["goal"],
                         bool(evidence["goal"]) and evidence["goal"]["value"] == summary["goal"])
            add_evidence("letter_date", evidence["letter_date"], True)
        for position, task in enumerate(summary["tasks"]):
            source = evidence["tasks"][task["ref"]] if evidence else None
            due = (source or {}).get("deadline")
            basis = ("none" if task["deadline"] is None else
                     "evidence" if due and due["value"] == task["deadline"] else "unevidenced")
            task_id = uuid.uuid4().hex[:10]
            self.conn.execute(
                "INSERT INTO card_task (id, card_id, position, action, deadline, deadline_basis)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, card_id, position, task["action"], task["deadline"], basis))
            if source:
                add_evidence("action", source["action"],
                             source["action"]["value"] == task["action"], task_id)
                add_evidence("deadline", due, bool(due) and due["value"] == task["deadline"],
                             task_id)
        return card_id

    def _card_for_letter(self, letter_id):
        """The confirmed card of a letter with application, tasks and their evidence."""
        card = self.conn.execute(
            "SELECT c.*, a.name AS application_name FROM confirmed_card c"
            " JOIN application a ON a.id = c.application_id WHERE c.letter_id = ?",
            (letter_id,)).fetchone()
        if card is None:
            return None
        evidence = [dict(r) for r in self.conn.execute(
            "SELECT task_id, role, source_letter_id, letter_date, span_start, span_stop, quote,"
            " value_matches FROM card_evidence WHERE card_id = ? ORDER BY id", (card["id"],))]
        tasks = []
        for row in self.conn.execute(
                "SELECT id, position, action, deadline, deadline_basis, receipt_status"
                " FROM card_task WHERE card_id = ? ORDER BY position", (card["id"],)):
            task = dict(row)
            task["evidence"] = [e for e in evidence if e["task_id"] == row["id"]]
            tasks.append(task)
        return {"id": card["id"], "letter_id": letter_id, "draft_id": card["draft_id"],
                "application": {"id": card["application_id"], "name": card["application_name"]},
                "authority": card["authority"], "sender": card["sender"], "goal": card["goal"],
                "letter_date": card["letter_date"], "confirmed_at": card["confirmed_at"],
                "tasks": tasks, "evidence": [e for e in evidence if e["task_id"] is None]}

    def record_usage(self, record):
        """Cost row after a model reply, in its own short transaction (D-24, D-28)."""
        with db.tx(self.conn):
            _insert_usage(self.conn, record)

    def close(self):
        self.conn.close()


def _review_status(draft_status, origin):
    """`confirmed`, an open `draft`, or `legacy_unreviewed` (old row or draft opened from one)."""
    if draft_status == "confirmed":
        return "confirmed"
    return "draft" if draft_status == "open" and origin == "upload" else "legacy_unreviewed"


def _dumps(value):
    return json.dumps(value, ensure_ascii=False)
