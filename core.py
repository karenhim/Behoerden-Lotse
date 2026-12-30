"""The shared core: every feature lives here; web app and later front ends only call it.

core.py is the only module that opens write transactions (db.tx). The model call
(pipeline.analyze) always happens before a transaction is opened, never inside one.
"""
import hashlib
import json
import re
import sqlite3
import time
import unicodedata
import uuid
from contextlib import contextmanager
from datetime import date
from functools import lru_cache
from pathlib import Path

import bafoeg_holdout
import db
import privacy
import evidence
import extractor
from extractor import FIELDS
from grader import normalize_date
from harness import load_harness
from ics import make_ics
from memory import Memory
import pipeline

SEND_REQUIRED_MESSAGE = "Ohne Senden kann der Lotse den Brief nicht lesen."
LEARN_REQUIRED_MESSAGE = ("Für diesen Brief liegt keine Einwilligung zum Lernen vor. "
                          "Es wurde nichts gespeichert.")
RESERVED_MESSAGE = ("Dieser Brief gehört zum geschützten Testteil und wird nicht zum Lernen "
                    "verwendet. Es wurde nichts gespeichert.")
NOT_STORED_MESSAGE = ("Dieser Brief wurde nicht gespeichert. Ohne Speichern gibt es nichts zu "
                      "bestätigen.")
KI_LABEL = "KI-generiert – bitte Original prüfen"
NOT_LISTED_ID = "nicht-in-der-liste"
DEFAULT_APPLICATION = "BAföG-Antrag"
BAFOEG_DIR = Path(__file__).parent / "resources" / "bafoeg"
AUTHORITIES_PATH = BAFOEG_DIR / "authorities.json"
BERLIN_BAFOEG_ID = "stw-berlin-bafoeg"
NEXT_STEP_ID = "M3"  # Nachweise nachreichen: der Schritt zu einer offenen Aufgabe

AREAS = ("summary", "authority", "goal")  # the three review areas of the final view (D-11)
MAX_TEXT, MAX_ACTION, MAX_TASKS = 300, 500, 20
_ID = re.compile(r"^[0-9a-f]{10}$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CoreError(Exception):
    """Base class for errors the web layer may show to the user.

    `area` names the review area (summary, authority, goal) the message is about, so the
    form can put the focus there and keep the neighbouring values.
    """

    def __init__(self, message="", area=None):
        super().__init__(message)
        self.message = message
        self.area = area


class ConsentError(CoreError):
    def __init__(self, which, message):
        super().__init__(message)
        self.which = which


class NotFound(CoreError):
    pass


class ConflictError(CoreError):
    """A concurrent or different confirmation; `state` is the current review state."""

    def __init__(self, message, state=None, area=None):
        super().__init__(message, area)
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


@lru_cache(maxsize=1)
def authority_catalog():
    """The fixed authority list (ZUORD-01): stable IDs, canonical names, aliases, responsibility."""
    data = json.loads(AUTHORITIES_PATH.read_text(encoding="utf-8"))
    return tuple(data["authorities"])


def bafoeg_steps(folder=None):
    """The eight Berlin BAföG steps with source, but only in the second-checked version.

    A step counts as released when review.json is approved for it and its SHA-256 over step
    and source equals the stored one (T-02-13). Anything changed after the approval, or not
    approved, is returned as an unreleased placeholder without text, quote or portal link.
    """
    folder = Path(folder) if folder else BAFOEG_DIR
    try:
        steps = json.loads((folder / "milestones.json").read_text(encoding="utf-8"))
        sources = json.loads((folder / "source_excerpts.json").read_text(encoding="utf-8"))
        review = json.loads((folder / "review.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"approved": False, "steps": []}
    rows = {row["id"]: row for row in review.get("steps", [])}
    approved = review.get("status") == "approved"
    out = []
    for step in steps:
        source = sources.get(step.get("source_id"))
        row = rows.get(step["id"])
        released = False
        if approved and source and row and row.get("result") == "approved" \
                and not row.get("question"):
            encoded = json.dumps([step, source], sort_keys=True, ensure_ascii=False).encode("utf-8")
            released = hashlib.sha256(encoded).hexdigest() == row.get("sha256")
        if not released:
            out.append({"id": step["id"], "verified": False,
                        "title": f"Schritt {step['id']} (noch nicht freigegeben)"})
            continue
        item = {"id": step["id"], "verified": True, "title": step["title"],
                "description": step["description"], "quote": step["quote"],
                "url": source["url"], "section": source["section"],
                "retrieved_on": source["retrieved_on"]}
        if step.get("portal_url"):
            item["portal_url"] = step["portal_url"]
        out.append(item)
    return {"approved": approved and all(item["verified"] for item in out), "steps": out}


def _catalog_entry(authority_id):
    return next((e for e in authority_catalog() if e["id"] == authority_id), None)


def _fixed_name_keys():
    return {_norm_key(e["name"]) for e in authority_catalog() if e["fixed_name"]}


def _tokens(text):
    """Words only: punctuation and case do not matter for alias matching."""
    return " ".join(re.sub(r"[^\w]+", " ", _norm_key(text or "")).split())


def _suggest_authority(sender):
    """(catalog entry, matched alias): the first entry with an alias that is a whole word
    sequence of the sender, else the explicit 'Nicht in der Liste' entry."""
    haystack = f" {_tokens(sender)} "
    for entry in authority_catalog():
        for alias in entry["aliases"]:
            if f" {_tokens(alias)} " in haystack:
                return entry, alias
    return _catalog_entry(NOT_LISTED_ID), None


def _authority_value(sender):
    """The authority value for a sender: canonical name for fixed entries, else the sender."""
    entry, _ = _suggest_authority(sender)
    return {"id": entry["id"], "name": entry["name"] if entry["fixed_name"] else sender}


_SEMESTER = re.compile(r"\b(Sommer|Winter)semester\s+(\d{4})(?:\s*/\s*(\d{4}|\d{2}))?(?!\d)", re.I)


def _semesters(text):
    """Semesters the text states unambiguously: [{'label', 'quote'}], first mention each.

    A winter semester spans two years; a stated end year that does not follow the start
    year is not a semester and is skipped rather than guessed.
    """
    found = {}
    for match in _SEMESTER.finditer(text or ""):
        year, tail = int(match.group(2)), match.group(3)
        if match.group(1).casefold() == "sommer":
            if tail:
                continue
            label = f"Sommersemester {year}"
        else:
            end = f"{(year + 1) % 100:02d}"
            if tail and (tail[-2:] != end or (len(tail) == 4 and int(tail) != year + 1)):
                continue
            label = f"Wintersemester {year}/{end}"
        found.setdefault(label, match.group(0))
    return [{"label": label, "quote": quote} for label, quote in found.items()]


def _application_name_for(semesters):
    return f"BAföG · {semesters[0]['label']}" if len(semesters) == 1 else DEFAULT_APPLICATION


def _proposal_from_prediction(pred, masked_text=None):
    """The AI proposal for the three review areas, from the stored (masked) prediction.

    Without evidence (old rows, models that returned no card) the single sender/action/deadline
    triple becomes the only task and the goal stays empty for the student to fill in. The
    authority comes from the fixed list (never a silent assignment: the student confirms it);
    the application name carries the semester only when the letter states exactly one (D-07).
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
            "authority": _authority_value(sender),
            "goal": {"mode": "new", "name": _application_name_for(_semesters(masked_text))},
            "letter_date": letter_date}


def _upgrade_proposal(proposal):
    """Drafts of plan 02-04 stored the authority as a bare name: give it a list entry."""
    if "id" in proposal["authority"]:
        return proposal
    return {**proposal, "authority": _authority_value(proposal["authority"]["name"])}


def _upgrade_edits(edits):
    edits = dict(edits)
    if "authority" in edits and "id" not in edits["authority"]["value"]:
        edits["authority"] = {**edits["authority"],
                              "value": _authority_value(edits["authority"]["value"]["name"])}
    return edits


def _object(value, keys, what, optional=()):
    if not isinstance(value, dict):
        raise CoreError(f"{what}: ungültige Angabe.")
    unknown = set(value) - set(keys) - set(optional)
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
    try:
        return _clean_area_value(area, value, proposal)
    except CoreError as exc:
        if exc.area is None:
            exc.area = area
        raise


def _clean_area_value(area, value, proposal):
    if area == "summary":
        _object(value, ("sender", "goal", "tasks"), "Zusammenfassung")
        tasks = value["tasks"]
        if not isinstance(tasks, list) or len(tasks) > MAX_TASKS:
            raise CoreError("Zusammenfassung: Aufgaben müssen eine Liste sein.")
        known = len(proposal["summary"]["tasks"])
        cleaned, seen = [], set()
        for task in tasks:
            _object(task, ("ref", "action", "deadline"), "Aufgabe", ("deadline_quote",))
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
            item = {"ref": ref, "action": _text(task["action"], "Aufgabe", MAX_ACTION),
                    "deadline": deadline}
            quote = task.get("deadline_quote")
            if quote is not None:  # a quote of the student's own, checked against the letter later
                if not isinstance(quote, str):
                    raise CoreError("Belegstelle: bitte Text eingeben.")
                quote = quote.strip()
                if len(quote) > MAX_ACTION:
                    raise CoreError(f"Belegstelle: höchstens {MAX_ACTION} Zeichen.")
                if quote:
                    item["deadline_quote"] = quote
            cleaned.append(item)
        return {"sender": _text(value["sender"], "Absender", MAX_TEXT),
                "goal": _text(value["goal"], "Ziel", MAX_TEXT),
                "tasks": sorted(cleaned, key=lambda task: task["ref"])}
    if area == "authority":
        _object(value, ("id", "name"), "Behörde")
        entry = _catalog_entry(value["id"]) if isinstance(value["id"], str) else None
        if entry is None:
            raise CoreError("Behörde: unbekannter Eintrag der Liste.")
        name = _text(value["name"], "Behörde", MAX_TEXT)
        if entry["fixed_name"]:
            if name != entry["name"]:
                raise CoreError(f"Behörde: der Name dieses Eintrags ist „{entry['name']}“.")
        elif _norm_key(name) in _fixed_name_keys():
            raise CoreError("Behörde: dieser Name gehört zu einem Eintrag der Liste. "
                            "Bitte wähle ihn dort aus.")
        return {"id": entry["id"], "name": name}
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

    def application_brief(self, application_id):
        """{'id', 'name'} of an existing application, else None (checked, never trusted)."""
        if not isinstance(application_id, str) or not _ID.match(application_id):
            return None
        row = self.conn.execute("SELECT id, name FROM application WHERE id = ?",
                                (application_id,)).fetchone()
        return {"id": row["id"], "name": row["name"]} if row else None

    def _checked_context(self, context):
        """Upload context from the targeted 'add letter' action: an existing application and
        optionally the date of the letter asked for. Refused before any model call."""
        if not context:
            return None
        if self.application_brief(context.get("application_id")) is None:
            raise CoreError("Unbekannter Antrag: der Brief kann nicht zugeordnet werden.")
        expected = context.get("expected_date")
        if expected is not None:
            if not isinstance(expected, str) or not _ISO_DATE.match(expected):
                raise CoreError("Ungültiges Datum für den gesuchten Brief.")
            try:
                date.fromisoformat(expected)
            except ValueError:
                raise CoreError("Ungültiges Datum für den gesuchten Brief.") from None
        return {"application_id": context["application_id"], "expected_date": expected}

    def start_letter(self, path, *, send=False, store=False, learn=False, lang="de",
                     use_memory=True, context=None):
        consent = normalize_consent(send, store, learn)
        context = self._checked_context(context)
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
                self._insert_draft(result["id"], result["prediction"], "upload",
                                   result["masked_text"], context)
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
        if bafoeg_holdout.is_holdout(row["masked_text"]):  # reserved test letter: no learning (T-02-15)
            return {"letter_id": letter_id, "field": field, "wrong": wrong, "right": right,
                    "saved": False, "message": RESERVED_MESSAGE,
                    "memory_size": self.memory.count()}
        with db.tx(self.conn):
            self.memory.add(source_id=f"user-{letter_id}", letter_type=row["letter_type"],
                            masked_text=row["masked_text"], field=field, wrong=wrong,
                            right=right, letter_id=letter_id)
            self.conn.execute("UPDATE letter SET corrected_at = ? WHERE id = ?",
                              (time.strftime("%Y-%m-%dT%H:%M:%S"), letter_id))
        return {"letter_id": letter_id, "field": field, "wrong": wrong, "right": right,
                "saved": True, "memory_size": self.memory.count()}

    def ics_for(self, letter_id, deadline_id=None):
        """Calendar file of one confirmed, evidenced deadline of a letter's card (D-18, T-02-12).

        Date and summary come from the confirmed end values, never from the AI proposal. A draft,
        old stock, an unstored letter, a deadline without evidence or an ID of another letter
        gives None. Without `deadline_id` (the old link) the file exists only when the card has
        exactly one such deadline. An unknown letter is NotFound.
        """
        row = self.conn.execute("SELECT consent_store FROM letter WHERE id = ?",
                                (letter_id,)).fetchone()
        if row is None:
            raise NotFound("Unbekannter Brief.")
        if not row["consent_store"]:
            return None
        card = self._card_for_letter(letter_id)
        if card is None:
            return None
        due = [t for t in card["tasks"] if t["deadline"] and t["deadline_basis"] == "evidence"]
        if deadline_id is None:
            task = due[0] if len(due) == 1 else None
        else:
            task = next((t for t in due if t["id"] == deadline_id), None)
        if task is None:
            return None
        quote = next((e["quote"] for e in task["evidence"] if e["role"] == "deadline"), None)
        lines = [f"{card['authority']} · {card['application']['name']}"]
        if quote:
            lines.append(f"Beleg im Brief vom {card['letter_date'] or 'unbekanntem Datum'}: {quote}")
        return make_ics(task["deadline"], f"Frist: {task['action']}", "\n".join(lines))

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

        # Rows of the frozen BAföG test part are never taken over (T-02-15); they count as skipped.
        reserved = [bafoeg_holdout.is_holdout(row[2]) for row in rows]
        rows = [tuple(row) for row in rows]

        if dry_run:  # count what would be inserted; write nothing
            known = {(r["source_id"], r["field"]) for r in
                     self.conn.execute("SELECT source_id, field FROM corrections")}
            fresh, seen = 0, set()
            for row, blocked in zip(rows, reserved):
                key = (row[0], row[3])
                if blocked:
                    continue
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
                " ON CONFLICT(source_id, field) DO NOTHING",
                [row for row, blocked in zip(rows, reserved) if not blocked])
            inserted = self.memory.count() - before
        return {"read": len(rows), "inserted": inserted, "skipped": len(rows) - inserted,
                "dry_run": False}

    # --- Review and confirmation (plan 02-04) --------------------------------------------------

    def _insert_draft(self, letter_id, pred, origin, masked_text, context=None):
        """The open draft with the immutable original analysis; call inside a transaction.

        `context` (application and expected date of a targeted upload) is part of the original:
        what the student asked for when adding the letter cannot be edited afterwards."""
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        original = {"prediction": pred, "proposal": _proposal_from_prediction(pred, masked_text)}
        if context:
            original["context"] = context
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
            self._insert_draft(letter_id, json.loads(letter["pred_json"]), "legacy",
                               letter["masked_text"])
            draft = self.conn.execute("SELECT * FROM review_draft WHERE letter_id = ?",
                                      (letter_id,)).fetchone()
        if draft_id is not None and draft_id != draft["id"]:
            raise CoreError("Diese Prüfung gehört nicht zu diesem Brief.")
        return letter, draft

    def has_review_draft(self, letter_id):
        return self.conn.execute("SELECT 1 FROM review_draft WHERE letter_id = ?",
                                 (letter_id,)).fetchone() is not None

    @contextmanager
    def _review_tx(self, letter_id):
        """The write transaction of /review and /confirm.

        The draft of an old letter only exists once this commits. A refused confirmation rolls it
        back, so the state sent with the ConflictError must not name that draft: the next request
        from the returned form would be refused as belonging to another letter.
        """
        had_draft = self.has_review_draft(letter_id)
        try:
            with db.tx(self.conn):
                yield
        except ConflictError as exc:
            if exc.state and not had_draft:
                exc.state["draft_id"] = None
            raise

    def review_state(self, letter_id, override=None):
        """Current review state of a stored letter; None for a letter that was not stored.

        `proposal` is the unchanged AI proposal, `current` what the form shows (acknowledged edits
        over the proposal) and is directly usable as end values, except a goal of mode `choose`:
        a tie between equally good applications must be decided by the student. A stored letter
        without draft is old stock: status `legacy_unreviewed`, nothing confirmed. `override`
        (cleaned end values) replaces the stored edits for display, so a refused confirmation
        can show what was typed.
        """
        letter = self.conn.execute(
            "SELECT id, consent_store, consent_learn, masked_text, pred_json FROM letter"
            " WHERE id = ?", (letter_id,)).fetchone()
        if letter is None:
            raise NotFound("Unbekannter Brief.")
        if letter["consent_store"] != 1:
            return None
        draft = self.conn.execute("SELECT * FROM review_draft WHERE letter_id = ?",
                                  (letter_id,)).fetchone()
        pred = json.loads(letter["pred_json"])
        context = None
        if draft is None:
            proposal, edits = _proposal_from_prediction(pred, letter["masked_text"]), {}
        else:
            original = json.loads(draft["original_json"])
            proposal, edits = original["proposal"], json.loads(draft["edits_json"])
            context = original.get("context")
        proposal, edits = _upgrade_proposal(proposal), _upgrade_edits(edits)
        if override:
            edits = {**edits, **{area: {"value": value,
                                        "touched": bool(edits.get(area, {}).get("touched"))}
                                 for area, value in override.items()}}
        authority = edits["authority"]["value"] if "authority" in edits else proposal["authority"]
        goal = self._goal_view(letter["masked_text"], proposal,
                               edits.get("goal", {}).get("value"), authority,
                               (context or {}).get("application_id"))
        card = None
        if draft is not None and draft["status"] == "confirmed":
            card = self._card_for_letter(letter_id)
        summary = edits["summary"]["value"] if "summary" in edits else proposal["summary"]
        stored_proof = pred.get("evidence")
        changed = {"summary": _summary_changed(summary, proposal["summary"]),
                   "authority": authority != proposal["authority"],
                   "goal": goal["current"] not in (proposal["goal"], goal["suggestion"]["goal"])}
        return {
            "letter_id": letter_id,
            "draft_id": draft["id"] if draft else None,
            "version": draft["version"] if draft else 1,
            "status": _review_status(draft["status"] if draft else None,
                                     draft["origin"] if draft else None),
            "proposal": {area: proposal[area] for area in AREAS},
            "letter_date": proposal["letter_date"],
            "current": {"summary": summary, "authority": authority, "goal": goal["current"]},
            "touched": {area: bool(edits.get(area, {}).get("touched")) for area in AREAS},
            "changed": changed,
            "evidence": _evidence_view(stored_proof),
            "original_tasks": {t["ref"]: {"action": t["action"], "deadline": t["deadline"]}
                               for t in proposal["summary"]["tasks"]},
            "authorities": [{k: e[k] for k in ("id", "name", "kind", "fixed_name",
                                               "responsibility")}
                            for e in authority_catalog()],
            "authority_suggestion": _authority_suggestion(pred, proposal),
            "applications": goal["applications"],
            "goal_suggestion": goal["suggestion"],
            "goal_notice": goal["notice"],
            "context": self._context_view(context, proposal["letter_date"]),
            "relations": {"receipts": [{"quote": r["quote"]} for r in
                                       evidence.find_receipts(letter["masked_text"] or "")],
                          "references": [{"quote": r["quote"], "label": r["label"]} for r in
                                         evidence.find_references(letter["masked_text"] or "")]},
            "name_clash": goal["name_clash"],
            "semesters": [s["label"] for s in _semesters(letter["masked_text"])],
            "card": card,
            "learn": letter["consent_learn"] == 1,
            "ki_label": KI_LABEL,
        }

    def _applications_for(self, authority_name):
        """Applications of one authority (same normalised name), newest letter first, each with
        the latest evidenced letter date (None when no confirmed letter has one) and the
        semesters its name or its confirmed letters state."""
        if not authority_name:
            return []
        rows = self.conn.execute(
            "SELECT a.id, a.name, a.name_key, (SELECT MAX(c.letter_date) FROM confirmed_card c"
            " WHERE c.application_id = a.id) AS last_letter_date FROM application a"
            " WHERE a.authority_key = ? ORDER BY last_letter_date IS NULL,"
            " last_letter_date DESC, a.created_at, a.rowid", (_norm_key(authority_name),))
        found = []
        for row in rows:
            texts = [row["name"]] + [r[0] for r in self.conn.execute(
                "SELECT l.masked_text FROM confirmed_card c JOIN letter l ON l.id = c.letter_id"
                " WHERE c.application_id = ?", (row["id"],))]
            found.append({"id": row["id"], "name": row["name"], "name_key": row["name_key"],
                          "last_letter_date": row["last_letter_date"],
                          "semesters": {s["label"] for t in texts for s in _semesters(t)}})
        return found

    def _context_view(self, context, letter_date):
        """What the student asked for when adding the letter, with a warning if it does not fit."""
        brief = self.application_brief((context or {}).get("application_id"))
        if brief is None:
            return None
        expected = context.get("expected_date")
        return {"application": brief, "expected_date": expected,
                "date_mismatch": bool(expected) and letter_date != expected}

    def _goal_view(self, masked_text, proposal, stored_goal, authority, context_application=None):
        """The application choice for the authority currently chosen (D-05 to D-08).

        A semester stated once in the letter explains the suggestion: one application with that
        semester is suggested, several make a tie without any preselection, none leads to a new
        application named after the semester. The student's own earlier choice wins; a choice
        that does not belong to the chosen authority is dropped and has to be made again (D-12).
        """
        semesters = _semesters(masked_text)
        unique = semesters[0] if len(semesters) == 1 else None
        apps = self._applications_for(authority.get("name"))
        matches = [a for a in apps if unique and unique["label"] in a["semesters"]]
        suggestion = {"semester": unique["label"] if unique else None,
                      "quote": unique["quote"] if unique else None, "tie": False,
                      "application_id": None, "goal": proposal["goal"]}
        chosen = next((a for a in apps if a["id"] == context_application), None)
        if chosen is not None:  # the student added this letter to that application on purpose
            suggestion.update(
                application_id=chosen["id"],
                goal={"mode": "existing", "application_id": chosen["id"]},
                reason=(f"Du hast den Brief gezielt zum Antrag „{chosen['name']}“ hinzugefügt."))
        elif len(matches) == 1:
            suggestion.update(
                application_id=matches[0]["id"],
                goal={"mode": "existing", "application_id": matches[0]["id"]},
                reason=(f"Der Brief nennt das {unique['label']} („{unique['quote']}“). Der Antrag "
                        f"„{matches[0]['name']}“ gehört zu diesem Semester."))
        elif len(matches) > 1:
            names = ", ".join(f"„{a['name']}“" for a in matches)
            suggestion.update(
                tie=True, goal={"mode": "choose"},
                reason=(f"Der Brief nennt das {unique['label']} („{unique['quote']}“). Mehrere "
                        f"Anträge passen gleich gut dazu: {names}. Bitte entscheide selbst."))
        elif unique:
            suggestion["reason"] = (
                f"Der Brief nennt das {unique['label']} („{unique['quote']}“). Dafür gibt es noch "
                f"keinen Antrag dieser Behörde, deshalb wird „{proposal['goal']['name']}“ neu "
                "vorgeschlagen.")
        elif semesters:
            listed = ", ".join(s["label"] for s in semesters)
            suggestion["reason"] = (f"Im Brief stehen mehrere Semester ({listed}), also kein "
                                    "eindeutiges Semester. Vorschlag bleibt "
                                    f"„{proposal['goal']['name']}“.")
        else:
            suggestion["reason"] = ("Im Brief steht kein eindeutiges Semester. Vorschlag bleibt "
                                    f"„{proposal['goal']['name']}“.")

        notice, current = None, suggestion["goal"]
        if stored_goal is not None:
            current = stored_goal
            if stored_goal["mode"] == "existing" and \
                    stored_goal["application_id"] not in {a["id"] for a in apps}:
                current = {"mode": "choose"}
                notice = ("Der bisher gewählte Antrag gehört nicht zu dieser Behörde. Wähle einen "
                          "Antrag dieser Behörde oder lege einen neuen an. Alle anderen Angaben "
                          "bleiben erhalten.")
        clash = None
        if current["mode"] == "new":
            wanted = _norm_key(current["name"])
            clash = next(({"id": a["id"], "name": a["name"],
                           "last_letter_date": a["last_letter_date"]}
                          for a in apps if a["name_key"] == wanted), None)
        ordered = sorted(apps, key=lambda a: a not in matches)  # stable: matches first
        return {"current": current, "suggestion": suggestion, "notice": notice,
                "name_clash": clash,
                "applications": [{"id": a["id"], "name": a["name"],
                                  "last_letter_date": a["last_letter_date"],
                                  "matches_semester": a in matches} for a in ordered]}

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
        with self._review_tx(letter_id):
            letter, draft = self._locked_draft(letter_id, draft_id)
            if draft["status"] == "confirmed":
                raise ConflictError("Dieser Brief ist schon bestätigt.", self.review_state(letter_id))
            if draft["version"] != expected_version:
                raise ConflictError("Die Prüfung wurde inzwischen geändert.",
                                    self.review_state(letter_id))
            proposal = _upgrade_proposal(json.loads(draft["original_json"])["proposal"])
            cleaned = _clean_values(end_values, proposal, partial=True)
            old = _upgrade_edits(json.loads(draft["edits_json"]))
            edits = dict(old)
            for area in AREAS:  # authority before goal: the goal baseline depends on it
                if area not in cleaned:
                    continue
                value = cleaned[area]
                baseline = [proposal[area]]
                if area == "goal":  # the suggestion the student saw is no deviation either
                    authority = (edits.get("authority") or {"value": proposal["authority"]})["value"]
                    shown = self._goal_view(
                        letter["masked_text"], proposal, None, authority,
                        (json.loads(draft["original_json"]).get("context") or {}).get(
                            "application_id"))
                    baseline.append(shown["suggestion"]["goal"])
                touched = bool(old.get(area, {}).get("touched")) or value not in baseline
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
        with self._review_tx(letter_id):
            letter, draft = self._locked_draft(letter_id, draft_id)
            original = json.loads(draft["original_json"])
            original["proposal"] = proposal = _upgrade_proposal(original["proposal"])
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
            plan = _plan_tasks(letter["masked_text"], original, cleaned)  # D-10, before any write
            # the stored consent, not anything sent along; never for the frozen test part (T-02-15)
            learns = letter["consent_learn"] == 1 and not bafoeg_holdout.is_holdout(
                letter["masked_text"])
            suggestion = None  # what the form offered as application, before this card changes it
            if learns:
                suggestion = self._goal_view(
                    letter["masked_text"], original["proposal"], None, cleaned["authority"],
                    (original.get("context") or {}).get("application_id"))["suggestion"]["goal"]
            application_id = self._resolve_application(cleaned, letter_id)
            card_id = self._write_card(letter, draft, original, cleaned, application_id, canonical,
                                       plan)
            self.conn.execute("UPDATE review_draft SET status = 'confirmed', updated_at = ?"
                              " WHERE id = ?", (time.strftime("%Y-%m-%dT%H:%M:%S"), draft["id"]))
            if learns:  # in the same transaction as the card (T-02-16)
                self._write_learning_events(letter, draft, card_id, original, cleaned, suggestion)
        return {**self._card_for_letter(letter_id), "already_confirmed": False}

    def _goal_text(self, goal):
        """The application choice as masked text: its mode and the name of the application."""
        if goal["mode"] == "existing":
            row = self.conn.execute("SELECT name FROM application WHERE id = ?",
                                    (goal["application_id"],)).fetchone()
            return _dumps({"mode": "existing", "name": _masked(row["name"]) if row else None})
        if goal["mode"] == "new":
            return _dumps({"mode": "new", "name": _masked(goal["name"])})
        return _dumps({"mode": goal["mode"]})

    def _write_learning_events(self, letter, draft, card_id, original, cleaned, suggestion):
        """One event per reviewed area (summary, authority, goal) of this confirmation (LERN-01).

        Everything comes from the server: the stored original proposal, the acknowledged edits of
        the draft and the validated end values. The type per area:
        `corrected` when the end value differs from the original, `confirmed_after_edit` when it
        equals it but an edit was acknowledged in between, else `confirmed_unchanged`. For the
        application only a deviation from both the initial and the displayed suggestion counts
        (the same rule as review_state). Both sides are stored masked; no letter text, quote or
        photo is part of an event. Must run inside the caller's transaction.
        """
        proposal = original["proposal"]
        edits = _upgrade_edits(json.loads(draft["edits_json"]))
        goal_before = proposal["goal"] if cleaned["goal"] == proposal["goal"] else suggestion
        views = {
            "summary": (_summary_changed(cleaned["summary"], proposal["summary"]),
                        _summary_text(proposal["summary"]), _summary_text(cleaned["summary"])),
            "authority": (cleaned["authority"] != proposal["authority"],
                          _authority_text(proposal["authority"]),
                          _authority_text(cleaned["authority"])),
            "goal": (cleaned["goal"] not in (proposal["goal"], suggestion),
                     self._goal_text(goal_before), self._goal_text(cleaned["goal"])),
        }
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        for area in AREAS:
            changed, before, after = views[area]
            if changed:
                kind = "corrected"
            elif edits.get(area, {}).get("touched"):
                kind = "confirmed_after_edit"
            else:
                kind = "confirmed_unchanged"
            self.conn.execute(
                "INSERT INTO learning_event (letter_id, card_id, checkpoint, event_type,"
                " original_masked, final_masked, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (letter["id"], card_id, area, kind, before, after, now))

    def _resolve_application(self, cleaned, letter_id):
        authority = cleaned["authority"]["name"]
        key = _norm_key(authority)
        choice = cleaned["goal"]
        if choice["mode"] == "existing":
            row = self.conn.execute("SELECT id, authority_key FROM application WHERE id = ?",
                                    (choice["application_id"],)).fetchone()
            if row is None:
                raise CoreError("Antrag: unbekannter Antrag.", "goal")
            if row["authority_key"] != key:
                raise CoreError("Dieser Antrag gehört zu einer anderen Behörde.", "goal")
            return row["id"]
        name_key = _norm_key(choice["name"])
        clash = self.conn.execute(
            "SELECT name FROM application WHERE authority_key = ? AND name_key = ?",
            (key, name_key)).fetchone()
        if clash is not None:
            raise ConflictError(
                f"Diese Behörde hat schon einen Antrag „{clash['name']}“. Wähle ihn aus oder "
                "vergib einen anderen Namen.", self.review_state(letter_id, cleaned), "goal")
        application_id = uuid.uuid4().hex[:10]
        try:
            self.conn.execute(
                "INSERT INTO application (id, authority, authority_key, name, name_key, goal,"
                " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (application_id, authority, key, choice["name"], name_key,
                 cleaned["summary"]["goal"], time.strftime("%Y-%m-%dT%H:%M:%S")))
        except sqlite3.IntegrityError:  # the unique index is the final word on duplicates
            raise ConflictError("Diese Behörde hat schon einen Antrag mit diesem Namen.",
                                self.review_state(letter_id, cleaned), "goal") from None
        return application_id

    def _write_card(self, letter, draft, original, cleaned, application_id, canonical, plan):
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
        for position, (task, step) in enumerate(zip(summary["tasks"], plan)):
            source = evidence["tasks"][task["ref"]] if evidence else None
            task_id = uuid.uuid4().hex[:10]
            self.conn.execute(
                "INSERT INTO card_task (id, card_id, position, action, deadline, deadline_basis)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, card_id, position, task["action"], task["deadline"], step["basis"]))
            if source:
                add_evidence("action", source["action"],
                             source["action"]["value"] == task["action"], task_id)
            if step["evidence"]:  # the letter's own quote, or the student's corrected one
                add_evidence("deadline", step["evidence"], True, task_id)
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
        end_values = json.loads(card["end_values_json"])
        original = json.loads(self.conn.execute(
            "SELECT original_json FROM review_draft WHERE id = ?",
            (card["draft_id"],)).fetchone()[0])
        proposal = _upgrade_proposal(original["proposal"])
        shown = _evidence_view(original["prediction"].get("evidence"))
        before = {t["ref"]: t for t in proposal["summary"]["tasks"]}
        for task, final in zip(tasks, end_values["summary"]["tasks"]):  # position == sorted ref
            was = before.get(final["ref"], {"action": None, "deadline": None})
            quotes = (shown["tasks"].get(final["ref"]) or {}) if shown else {}
            task["original"] = {"action": was["action"], "deadline": was["deadline"],
                                "deadline_quote": (quotes.get("deadline") or {}).get("quote")}
            task["changed"] = {"action": task["action"] != was["action"],
                               "deadline": task["deadline"] != was["deadline"]}
        return {"id": card["id"], "letter_id": letter_id, "draft_id": card["draft_id"],
                "application": {"id": card["application_id"], "name": card["application_name"]},
                "authority": card["authority"], "sender": card["sender"], "goal": card["goal"],
                "letter_date": card["letter_date"], "confirmed_at": card["confirmed_at"],
                "tasks": tasks, "evidence": [e for e in evidence if e["task_id"] is None],
                "original": {"summary": proposal["summary"], "authority": proposal["authority"],
                             "goal": proposal["goal"]},
                "changed": {"summary": _summary_changed(end_values["summary"],
                                                        proposal["summary"]),
                            "authority": end_values["authority"] != proposal["authority"]},
                "ki_label": KI_LABEL}

    # --- Zwei Schreiben, ein Antrag (plan 02-06) ------------------------------------------------

    def _application_letters(self, application_id):
        """Confirmed letters of one application in the shape evidence.build_status expects."""
        letters = []
        cards = self.conn.execute(
            "SELECT c.id AS card_id, c.draft_id, c.letter_id, c.letter_date, c.confirmed_at,"
            " l.masked_text"
            " FROM confirmed_card c JOIN letter l ON l.id = c.letter_id"
            " WHERE c.application_id = ? ORDER BY c.confirmed_at, c.rowid",
            (application_id,)).fetchall()
        for order, card in enumerate(cards):
            tasks = []
            for task in self.conn.execute(
                    "SELECT id, action, deadline, deadline_basis FROM card_task WHERE card_id = ?"
                    " ORDER BY position", (card["card_id"],)):
                rows = self.conn.execute(
                    "SELECT role, quote, span_start, span_stop, source_letter_id, letter_date"
                    " FROM card_evidence WHERE task_id = ? AND card_id = ? ORDER BY id",
                    (task["id"], card["card_id"])).fetchall()
                tasks.append({"id": task["id"], "action": task["action"],
                              "deadline": task["deadline"], "basis": task["deadline_basis"],
                              "evidence": [{"role": r["role"], "quote": r["quote"],
                                            "start": r["span_start"], "stop": r["span_stop"],
                                            "letter_id": r["source_letter_id"],
                                            "letter_date": r["letter_date"]} for r in rows]})
            context = json.loads(self.conn.execute(
                "SELECT original_json FROM review_draft WHERE id = ?",
                (card["draft_id"],)).fetchone()[0]).get("context") or {}
            added_for = context.get("expected_date") \
                if context.get("application_id") == application_id else None
            letters.append({"id": card["letter_id"], "date": card["letter_date"], "order": order,
                            "text": card["masked_text"] or "", "tasks": tasks,
                            "added_for": added_for})
        return letters

    def application_status(self, application_id):
        """Open, unclear and received proofs of an application, read from its confirmed cards.

        Nothing is stored: the answer is derived from the cards every time (T-02-11). Letters of
        other applications never take part, whatever their dates say.
        """
        row = self.conn.execute("SELECT id, name, goal FROM application WHERE id = ?",
                                (application_id,)).fetchone()
        if row is None:
            raise NotFound("Unbekannter Antrag.")
        status = evidence.build_status(self._application_letters(application_id))
        return {"application": {"id": row["id"], "name": row["name"], "goal": row["goal"]},
                **status}

    def case_overview(self):
        """Authority -> application -> proofs, steps and letter cards (D-01 to D-04, MEIL-01).

        Confirmed cards only form the hierarchy; drafts and old stock are listed apart under
        `pending` and never mixed in. All of it is read from the database on every call.
        """
        steps = bafoeg_steps()
        grouped = {}
        for app in self.conn.execute(
                "SELECT a.id, a.name, a.goal, a.authority, a.authority_key FROM application a"
                " WHERE EXISTS (SELECT 1 FROM confirmed_card c WHERE c.application_id = a.id)"
                " ORDER BY a.authority_key, a.created_at, a.rowid").fetchall():
            first = self.conn.execute(
                "SELECT end_values_json FROM confirmed_card WHERE application_id = ?"
                " ORDER BY confirmed_at, rowid LIMIT 1", (app["id"],)).fetchone()
            authority_id = json.loads(first["end_values_json"])["authority"]["id"]
            status = self.application_status(app["id"])
            cards = [self._card_for_letter(row["letter_id"]) for row in self.conn.execute(
                "SELECT letter_id FROM confirmed_card WHERE application_id = ?"
                " ORDER BY letter_date IS NULL, letter_date DESC, confirmed_at DESC",
                (app["id"],))]
            berlin = authority_id == BERLIN_BAFOEG_ID
            has_open = bool(status["open_with_deadline"] or status["open_unknown"])
            next_step = next((s for s in steps["steps"] if s["id"] == NEXT_STEP_ID
                              and s["verified"]), None) if berlin and has_open else None
            gaps = {}
            for item in status["open_unknown"]:
                ref = item["reference"]
                if ref and ref["state"] == "missing" and ref["date"]:
                    gaps.setdefault(ref["date"], ref["label"])
            group = grouped.setdefault(app["authority_key"], {
                "name": app["authority"], "authority_id": authority_id,
                "responsibility": (_catalog_entry(authority_id) or {}).get("responsibility"),
                "applications": []})
            group["applications"].append({
                "id": app["id"], "name": app["name"], "goal": app["goal"], "status": status,
                "cards": cards, "steps": steps["steps"] if berlin else [],
                "next_step": next_step,
                "missing_letters": [{"date": d, "label": label} for d, label in sorted(gaps.items())]})
        pending = [row for row in self.overview() if row["status"] != "confirmed"]
        return {"authorities": list(grouped.values()), "pending": pending,
                "has_letters": bool(grouped or pending)}

    def record_usage(self, record):
        """Cost row after a model reply, in its own short transaction (D-24, D-28)."""
        with db.tx(self.conn):
            _insert_usage(self.conn, record)

    def close(self):
        self.conn.close()


def _summary_changed(current, proposal):
    """Whether sender, goal or any task action or date differs from the AI proposal."""
    def essence(summary):
        return (summary["sender"], summary["goal"],
                [(t["ref"], t["action"], t["deadline"]) for t in summary["tasks"]])
    return essence(current) != essence(proposal)


def _summary_text(summary):
    """Sender, goal and per task the action and date, masked, as stored in a learning event."""
    return _dumps({"sender": _masked(summary["sender"]), "goal": _masked(summary["goal"]),
                   "tasks": [{"ref": t["ref"], "action": _masked(t["action"]),
                              "deadline": t["deadline"]} for t in summary["tasks"]]})


def _authority_text(authority):
    return _dumps({"id": authority["id"], "name": _masked(authority["name"])})


def _evidence_view(evidence):
    """The model's quotes by role, for the form and the confirmed view; None without evidence."""
    if not evidence:
        return None
    pick = lambda e: {"value": e["value"], "quote": e["quote"]} if e else None  # noqa: E731
    return {"sender": pick(evidence["sender"]), "goal": pick(evidence["goal"]),
            "letter_date": pick(evidence["letter_date"]),
            "tasks": {i: {"action": pick(t["action"]), "deadline": pick(t.get("deadline"))}
                      for i, t in enumerate(evidence["tasks"])}}


def _plan_tasks(masked_text, original, cleaned):
    """Per task the deadline basis and its evidence, checked before anything is written (D-10).

    The date and its quote must agree. A date that differs from the letter's evidenced one is
    refused unless the student gives a quote from the letter that states exactly that date, or
    removes the date. Where the letter has no evidenced deadline at all, a date stays possible
    but is stored as not evidenced.
    """
    evidence = original["prediction"].get("evidence")
    plan = []
    for task in cleaned["summary"]["tasks"]:
        source = evidence["tasks"][task["ref"]] if evidence else None
        due = (source or {}).get("deadline")
        deadline, quote = task["deadline"], task.get("deadline_quote")
        if deadline is None:
            if quote:
                raise CoreError("Frist: eine Belegstelle ohne Datum gibt es nicht. Gib ein Datum "
                                "an oder lass die Belegstelle leer.", "summary")
            plan.append({"basis": "none", "evidence": None})
        elif quote:
            plan.append({"basis": "evidence", "evidence": _own_quote(masked_text, quote, deadline)})
        elif due and due["value"] == deadline:
            plan.append({"basis": "evidence", "evidence": due})
        elif due:
            raise CoreError(
                f"Frist: Das Datum {deadline} passt nicht zur Belegstelle „{due['quote']}“ (dort "
                f"steht {due['value']}). Ändere das Datum, gib eine Belegstelle aus dem Brief an, "
                f"die {deadline} nennt, oder lösche die Frist.", "summary")
        else:
            plan.append({"basis": "unevidenced", "evidence": None})
    return plan


def _own_quote(masked_text, quote, deadline):
    """The student's quote as an evidence entry: literal, unique, stating exactly the date."""
    hits = masked_text.count(quote)
    if hits == 0:
        raise CoreError("Belegstelle: Der Text steht nicht wörtlich im Brief. Kopiere die Stelle "
                        "aus der Ansicht des Briefs.", "summary")
    if hits > 1:
        raise CoreError("Belegstelle: Die Stelle kommt mehrfach im Brief vor. Nimm eine längere "
                        "Stelle, die nur einmal vorkommt.", "summary")
    if extractor._quoted_date({"quote": quote}) != deadline:
        raise CoreError(f"Belegstelle: Sie nennt nicht genau das Datum {deadline}. Eine Stelle "
                        "mit genau einem Datum, passend zur Frist, ist nötig.", "summary")
    start = masked_text.index(quote)
    return {"quote": quote, "start": start, "stop": start + len(quote)}


def _authority_suggestion(pred, proposal):
    """Why the list entry was suggested: the evidenced sender line and the matched alias."""
    entry = _catalog_entry(proposal["authority"]["id"])
    sender = proposal["summary"]["sender"]
    quote = (((pred.get("evidence") or {}).get("sender")) or {}).get("quote") or sender
    if entry["id"] == NOT_LISTED_ID:
        reason = (f"Der Absender „{quote}“ passt zu keinem Eintrag und steht deshalb nicht in der "
                  "Liste. „Nicht in der Liste“ ist vorgewählt; du kannst einen anderen Eintrag "
                  "wählen.")
    else:
        alias = _suggest_authority(sender)[1] or entry["name"]
        reason = f"Der belegte Absender „{quote}“ passt zu „{alias}“ in der Liste."
    return {"id": entry["id"], "name": proposal["authority"]["name"], "reason": reason,
            "quote": quote, "responsibility": entry["responsibility"]}


def _review_status(draft_status, origin):
    """`confirmed`, an open `draft`, or `legacy_unreviewed` (old row or draft opened from one)."""
    if draft_status == "confirmed":
        return "confirmed"
    return "draft" if draft_status == "open" and origin == "upload" else "legacy_unreviewed"


def _dumps(value):
    return json.dumps(value, ensure_ascii=False)
