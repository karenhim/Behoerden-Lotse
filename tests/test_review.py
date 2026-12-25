"""Plan 02-04: bewusste Bestätigung einer gespeicherten Analyse, atomar im Kern (BRIEF-02, ZUORD-03/04).

Alle Tests laufen offline gegen echte temporäre SQLite-Dateien. Der Kern liefert Original und
Version selbst; der Browser sendet nur Endwerte, IDs und die Versionskennung.
"""
import json
import re
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest

import core
import db
import test_evidence as ev

ROOT = Path(__file__).resolve().parent.parent
STW = "stw-berlin-bafoeg"
STW_NAME = "BAföG-Amt des studierendenWERKs BERLIN"
BVA_NAME = "Bundesverwaltungsamt (BVA) Köln"
SEMESTER = "Sommersemester 2027"
SEMESTER_NAME = "BAföG · Sommersemester 2027"


@pytest.fixture
def stored(lotse, tmp_path):
    """A stored, learning-consented letter analysed by the evidence model, not yet confirmed."""
    lotse.llm = ev.Model(ev.evidence())
    path = tmp_path / "brief.txt"
    path.write_text(ev.LETTER, encoding="utf-8")
    return lotse.start_letter(path, send=True, store=True, learn=True)


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


CARD_TABLES = ("application", "confirmed_card", "card_task", "card_evidence")


def counts(conn, tables=CARD_TABLES):
    return {t: count(conn, t) for t in tables}


def final_values(lotse, letter_id):
    """What the final view shows, as the browser would send it back."""
    state = lotse.review_state(letter_id)
    return state, deepcopy(state["current"])


# --- Entwurf statt Karte ------------------------------------------------------------------

def test_upload_creates_only_an_open_draft_never_a_card(lotse, stored):
    state = lotse.review_state(stored["id"])
    assert state["status"] == "draft" and state["version"] == 1 and state["card"] is None
    assert state["proposal"]["summary"]["sender"] == ev.SENDER
    assert state["proposal"]["summary"]["tasks"][0]["deadline"] == "2027-04-29"
    assert state["proposal"]["authority"] == {"id": STW, "name": STW_NAME}
    assert state["proposal"]["goal"] == {"mode": "new", "name": SEMESTER_NAME}
    assert state["current"] == state["proposal"]  # nothing edited yet
    assert state["ki_label"] == "KI-generiert – bitte Original prüfen"
    assert counts(lotse.conn) == {"application": 0, "confirmed_card": 0, "card_task": 0,
                                  "card_evidence": 0}
    row = lotse.conn.execute("SELECT original_json FROM review_draft").fetchone()
    assert json.loads(row[0])["prediction"]["evidence"]["goal"]["value"] == ev.GOAL


def test_unsaved_letter_gets_no_draft_and_cannot_be_confirmed(lotse, tmp_path):
    lotse.llm = ev.Model(ev.evidence())
    path = tmp_path / "brief.txt"
    path.write_text(ev.LETTER, encoding="utf-8")
    result = lotse.start_letter(path, send=True, store=False)
    assert count(lotse.conn, "review_draft") == 0
    assert lotse.review_state(result["id"]) is None
    with pytest.raises(core.ConsentError) as err:
        lotse.confirm_letter(result["id"], {}, 1)
    assert err.value.which == "store"
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert count(lotse.conn, "review_draft") == 0


# --- Atomarer Abschluss -------------------------------------------------------------------

def test_confirm_creates_exactly_one_card_in_the_chosen_application(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    card = lotse.confirm_letter(stored["id"], values, state["version"], draft_id=state["draft_id"])

    assert card["application"]["name"] == SEMESTER_NAME and card["authority"] == STW_NAME
    assert card["sender"] == ev.SENDER and card["goal"] == ev.GOAL
    assert card["letter_date"] == "2027-04-08" and card["already_confirmed"] is False
    assert [(t["action"], t["deadline"], t["deadline_basis"], t["receipt_status"])
            for t in card["tasks"]] == [(ev.ACTION, "2027-04-29", "evidence", "open")]
    assert counts(lotse.conn) == {"application": 1, "confirmed_card": 1, "card_task": 1,
                                  "card_evidence": 5}

    roles = {r["role"] for r in lotse.conn.execute("SELECT role FROM card_evidence")}
    assert roles == {"sender", "goal", "letter_date", "action", "deadline"}
    masked = lotse.conn.execute("SELECT masked_text FROM letter").fetchone()[0]
    for row in lotse.conn.execute("SELECT * FROM card_evidence"):
        assert row["source_letter_id"] == stored["id"]
        assert masked[row["span_start"]:row["span_stop"]] == row["quote"]
    deadline_row = lotse.conn.execute(
        "SELECT letter_date FROM card_evidence WHERE role = 'deadline'").fetchone()
    assert deadline_row["letter_date"] == "2027-04-08"  # dated reference

    assert lotse.review_state(stored["id"])["status"] == "confirmed"
    other = db.connect(tmp_path / "lotse.db")  # a second connection sees it complete
    try:
        assert counts(other) == {"application": 1, "confirmed_card": 1, "card_task": 1,
                                 "card_evidence": 5}
    finally:
        other.close()


def test_before_confirming_a_second_connection_sees_nothing(lotse, stored, tmp_path):
    other = db.connect(tmp_path / "lotse.db")
    try:
        assert counts(other) == {t: 0 for t in CARD_TABLES}
        assert count(other, "review_draft") == 1
    finally:
        other.close()


def test_confirming_needs_no_learning_consent_and_writes_no_learning_events(lotse, tmp_path):
    lotse.llm = ev.Model(ev.evidence())
    path = tmp_path / "brief.txt"
    path.write_text(ev.LETTER, encoding="utf-8")
    result = lotse.start_letter(path, send=True, store=True, learn=False)
    state, values = final_values(lotse, result["id"])
    lotse.confirm_letter(result["id"], values, state["version"])
    assert count(lotse.conn, "confirmed_card") == 1
    assert count(lotse.conn, "learning_event") == 0
    assert count(lotse.conn, "corrections") == 0


def test_learning_consent_writes_events_but_never_the_old_correction_memory(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])
    assert count(lotse.conn, "learning_event") == 3  # one per checked area (plan 02-07)
    assert count(lotse.conn, "corrections") == 0


def test_identical_repeat_returns_the_same_card_without_new_rows(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    first = lotse.confirm_letter(stored["id"], values, state["version"])
    before = counts(lotse.conn)
    again = lotse.confirm_letter(stored["id"], deepcopy(values), state["version"])
    assert again["id"] == first["id"] and again["already_confirmed"] is True
    assert counts(lotse.conn) == before


def test_different_second_confirmation_conflicts_and_returns_current_state(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    first = lotse.confirm_letter(stored["id"], values, state["version"])
    before = counts(lotse.conn)
    changed = deepcopy(values)
    changed["summary"]["tasks"][0]["action"] = "etwas ganz anderes"
    with pytest.raises(core.ConflictError) as err:
        lotse.confirm_letter(stored["id"], changed, state["version"])
    assert err.value.state["status"] == "confirmed" and err.value.state["card"]["id"] == first["id"]
    assert counts(lotse.conn) == before


def test_second_session_with_different_values_conflicts_identical_values_repeat(lotse, stored,
                                                                             tmp_path):
    state, values = final_values(lotse, stored["id"])
    rival = core.Lotse.open(tmp_path / "lotse.db", None)
    try:
        first = lotse.confirm_letter(stored["id"], values, state["version"])
        changed = deepcopy(values)
        changed["authority"] = {"id": "sonstige", "name": "Anderes Amt"}
        with pytest.raises(core.ConflictError):
            rival.confirm_letter(stored["id"], changed, state["version"])
        same = rival.confirm_letter(stored["id"], deepcopy(values), state["version"])
        assert same["id"] == first["id"]
        assert count(rival.conn, "confirmed_card") == 1
    finally:
        rival.close()


def test_stale_version_is_a_conflict_and_changes_nothing(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    edited = deepcopy(values)
    edited["summary"]["tasks"][0]["deadline"] = "2027-05-06"
    updated = lotse.review_letter(stored["id"], {"summary": edited["summary"]}, state["version"])
    assert updated["version"] == state["version"] + 1
    with pytest.raises(core.ConflictError) as err:
        lotse.confirm_letter(stored["id"], values, state["version"])  # old version
    assert err.value.state["version"] == updated["version"]
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert lotse.review_state(stored["id"])["status"] == "draft"


def test_failure_after_first_partial_write_rolls_everything_back(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    lotse.conn.execute("CREATE TRIGGER boom BEFORE INSERT ON card_evidence"
                       " BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.IntegrityError, match="boom"):
        lotse.confirm_letter(stored["id"], values, state["version"])
    assert lotse.conn.in_transaction is False
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert lotse.review_state(stored["id"])["status"] == "draft"
    assert lotse.review_state(stored["id"])["version"] == state["version"]
    other = db.connect(tmp_path / "lotse.db")
    try:
        assert counts(other) == {t: 0 for t in CARD_TABLES}
    finally:
        other.close()

    lotse.conn.execute("DROP TRIGGER boom")  # after the defect is gone, the same call works
    assert lotse.confirm_letter(stored["id"], values, state["version"])["already_confirmed"] is False
    assert count(lotse.conn, "confirmed_card") == 1


# --- Validierung der Endwerte -------------------------------------------------------------

BAD_VALUES = {
    "client_original": lambda v: v.__setitem__("original", {"summary": {}}),
    "unknown_area": lambda v: v.__setitem__("milestone", {"id": "M1"}),
    "unknown_field": lambda v: v["summary"].__setitem__("confidence", 1),
    "empty_sender": lambda v: v["summary"].__setitem__("sender", "  "),
    "long_action": lambda v: v["summary"]["tasks"][0].__setitem__("action", "x" * 600),
    "bad_date": lambda v: v["summary"]["tasks"][0].__setitem__("deadline", "31.02.2027"),
    "date_type": lambda v: v["summary"]["tasks"][0].__setitem__("deadline", 20270429),
    "foreign_task_ref": lambda v: v["summary"]["tasks"][0].__setitem__("ref", 7),
    "duplicate_task_ref": lambda v: v["summary"]["tasks"].append(deepcopy(v["summary"]["tasks"][0])),
    "tasks_not_list": lambda v: v["summary"].__setitem__("tasks", "alles"),
    "authority_not_object": lambda v: v.__setitem__("authority", "Amt"),
    "goal_mode": lambda v: v["goal"].__setitem__("mode", "magic"),
    "missing_area": lambda v: v.pop("goal"),
    "unknown_application": lambda v: v.__setitem__(
        "goal", {"mode": "existing", "application_id": "ffffffffff"}),
    "authority_without_id": lambda v: v["authority"].pop("id"),
    "authority_unknown_id": lambda v: v["authority"].__setitem__("id", "gibt-es-nicht"),
    "authority_forged_name": lambda v: v["authority"].__setitem__("name", "Anderes Amt"),
    "free_name_copies_a_listed_authority": lambda v: v.__setitem__(
        "authority", {"id": "sonstige", "name": "  bundesverwaltungsamt (bva)  köln "}),
    "not_listed_without_name": lambda v: v.__setitem__(
        "authority", {"id": "nicht-in-der-liste", "name": "  "}),
    "goal_left_undecided": lambda v: v.__setitem__("goal", {"mode": "choose"}),
}


@pytest.mark.parametrize("name", sorted(BAD_VALUES))
def test_invalid_end_values_are_refused_without_any_row(lotse, stored, name):
    state, values = final_values(lotse, stored["id"])
    BAD_VALUES[name](values)
    with pytest.raises(core.CoreError):
        lotse.confirm_letter(stored["id"], values, state["version"])
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert lotse.review_state(stored["id"])["status"] == "draft"


def test_application_of_another_authority_cannot_be_combined(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    first = lotse.confirm_letter(stored["id"], values, state["version"])
    foreign = first["application"]["id"]

    # a second letter of a different authority may not file itself under that application
    second_text = ev.LETTER.replace(ev.SENDER, "Hochschule Testhausen")
    lotse.llm = ev.Model(_other_evidence("Hochschule Testhausen"), second_text)
    file = tmp_path / "zwei.txt"
    file.write_text(second_text, encoding="utf-8")
    result = lotse.start_letter(file, send=True, store=True, learn=False)
    state2, values2 = final_values(lotse, result["id"])
    assert values2["authority"] == {"id": "hochschule", "name": "Hochschule Testhausen"}
    values2["goal"] = {"mode": "existing", "application_id": foreign}
    with pytest.raises(core.CoreError, match="Behörde"):
        lotse.confirm_letter(result["id"], values2, state2["version"])
    assert count(lotse.conn, "confirmed_card") == 1


def _other_evidence(sender):
    proposal = ev.evidence()
    proposal["sender"] = ev.candidate(sender, f"Absender: {sender} (fiktive Teststelle)")
    return proposal


def test_existing_application_of_same_authority_is_reused(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    first = lotse.confirm_letter(stored["id"], values, state["version"])

    path = tmp_path / "zwei.txt"
    path.write_text(ev.LETTER + "\nZweites Schreiben.", encoding="utf-8")
    lotse.llm = ev.Model(ev.evidence(), ev.LETTER + "\nZweites Schreiben.")
    second = lotse.start_letter(path, send=True, store=True, learn=False)
    state2, values2 = final_values(lotse, second["id"])
    values2["goal"] = {"mode": "existing", "application_id": first["application"]["id"]}
    card2 = lotse.confirm_letter(second["id"], values2, state2["version"])
    assert card2["application"]["id"] == first["application"]["id"]
    assert count(lotse.conn, "application") == 1 and count(lotse.conn, "confirmed_card") == 2


def test_application_name_is_unique_per_authority_after_normalisation(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])

    path = tmp_path / "zwei.txt"
    path.write_text(ev.LETTER + "\nZweites Schreiben.", encoding="utf-8")
    lotse.llm = ev.Model(ev.evidence(), ev.LETTER + "\nZweites Schreiben.")
    second = lotse.start_letter(path, send=True, store=True, learn=False)
    state2, values2 = final_values(lotse, second["id"])
    values2["goal"] = {"mode": "new", "name": "  bafög · SOMMERSEMESTER  2027 "}
    with pytest.raises(core.ConflictError) as err:
        lotse.confirm_letter(second["id"], values2, state2["version"])
    assert SEMESTER_NAME in err.value.message  # the form keeps the name and shows the clash
    assert count(lotse.conn, "application") == 1 and count(lotse.conn, "confirmed_card") == 1
    assert lotse.review_state(second["id"])["status"] == "draft"


def test_user_texts_are_masked_before_they_are_stored(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["sender"] = "Amt, Kontakt studentin@example.org"
    values["goal"] = {"mode": "new", "name": "Antrag von studentin@example.org"}
    card = lotse.confirm_letter(stored["id"], values, state["version"])
    dump = "".join(str(tuple(r)) for t in ("confirmed_card", "application", "card_task")
                   for r in lotse.conn.execute(f"SELECT * FROM {t}"))
    assert "studentin@example.org" not in dump
    assert "studentin@example.org" not in json.dumps(card)


# --- Teilentwurf: serverseitig beobachtete Änderungen ------------------------------------

def test_review_stores_masked_edits_and_remembers_that_an_edit_happened(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    original_action = values["summary"]["tasks"][0]["action"]
    values["summary"]["tasks"][0]["action"] = "Neu, Mail studentin@example.org"
    after_edit = lotse.review_letter(stored["id"], {"summary": values["summary"]}, 1)
    assert after_edit["version"] == 2 and after_edit["touched"]["summary"] is True
    assert "studentin@example.org" not in json.dumps(after_edit["current"])
    assert after_edit["proposal"]["summary"]["tasks"][0]["action"] == original_action

    values["summary"]["tasks"][0]["action"] = original_action  # back to the original value
    back = lotse.review_letter(stored["id"], {"summary": values["summary"]}, 2)
    assert back["version"] == 3 and back["touched"]["summary"] is True  # edit stays observed
    assert back["current"]["summary"] == back["proposal"]["summary"]
    assert back["touched"]["authority"] is False and back["touched"]["goal"] is False
    row = lotse.conn.execute("SELECT original_json FROM review_draft").fetchone()
    assert json.loads(row[0])["proposal"]["summary"]["tasks"][0]["action"] == original_action


def test_review_with_wrong_draft_or_stale_version_changes_nothing(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    with pytest.raises(core.CoreError):
        lotse.review_letter(stored["id"], {"summary": values["summary"]}, 1, draft_id="ffffffffff")
    with pytest.raises(core.ConflictError):
        lotse.review_letter(stored["id"], {"summary": values["summary"]}, 5)
    assert lotse.review_state(stored["id"])["version"] == 1
    with pytest.raises(core.NotFound):
        lotse.review_letter("0123456789", {"summary": values["summary"]}, 1)


def test_review_after_confirmation_is_a_conflict(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])
    with pytest.raises(core.ConflictError):
        lotse.review_letter(stored["id"], {"summary": values["summary"]}, state["version"])


# --- Altbestand und Statuswerte ----------------------------------------------------------

def test_legacy_letter_stays_unreviewed_until_the_review_is_confirmed(legacy_db):
    lotse = core.Lotse.open(legacy_db, None)
    try:
        assert lotse.review_state("aaaaaaaaaa")["status"] == "legacy_unreviewed"
        overview = {row["id"]: row for row in lotse.overview()}
        assert overview["aaaaaaaaaa"]["status"] == "legacy_unreviewed"
        assert count(lotse.conn, "confirmed_card") == 0
        corrections_before = count(lotse.conn, "corrections")

        state = lotse.open_review("aaaaaaaaaa")  # offers the review from the stored masked content
        assert state["status"] == "legacy_unreviewed" and state["version"] == 1
        assert state["proposal"]["summary"]["sender"] == "Finanzamt Altbestand"
        assert state["proposal"]["summary"]["tasks"][0]["deadline"] == "2027-01-15"
        assert count(lotse.conn, "confirmed_card") == 0  # opening is not confirming

        values = deepcopy(state["current"])
        values["summary"]["goal"] = "Steuerbescheid prüfen"
        card = lotse.confirm_letter("aaaaaaaaaa", values, state["version"],
                                    draft_id=state["draft_id"])
        assert card["tasks"][0]["deadline_basis"] == "unevidenced"
        assert lotse.review_state("aaaaaaaaaa")["status"] == "confirmed"
        assert count(lotse.conn, "corrections") == corrections_before  # old correction untouched
        assert count(lotse.conn, "learning_event") == 3  # the old row carries a learning consent
        assert {r["id"]: r["status"] for r in lotse.overview()} == {"aaaaaaaaaa": "confirmed"}
    finally:
        lotse.close()


def test_legacy_correction_is_not_a_card_confirmation(legacy_db):
    lotse = core.Lotse.open(legacy_db, None)
    try:
        assert lotse.conn.execute(
            "SELECT corrected_at FROM letter WHERE id = 'aaaaaaaaaa'").fetchone()[0] is not None
        assert lotse.review_state("aaaaaaaaaa")["status"] == "legacy_unreviewed"
        assert lotse.review_state("bbbbbbbbbb") is None  # unsaved legacy row: nothing to review
        with pytest.raises(core.ConsentError):
            lotse.open_review("bbbbbbbbbb")
    finally:
        lotse.close()


def test_overview_distinguishes_draft_and_confirmed(lotse, stored, tmp_path):
    assert [r["status"] for r in lotse.overview()] == ["draft"]
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])
    row = lotse.overview()[0]
    assert row["status"] == "confirmed" and row["application"] == SEMESTER_NAME
    assert row["authority"] == STW_NAME


def test_existing_core_correction_stays_available_for_core_and_cli_callers(lotse, stored):
    result = lotse.correct_letter(stored["id"], "deadline", "15.01.2027")
    assert result["right"] == "2027-01-15"
    assert count(lotse.conn, "confirmed_card") == 0  # a correction never confirms a card
    assert lotse.review_state(stored["id"])["status"] == "draft"


# --- Behörde und Antrag nachvollziehbar vorschlagen (02-05, D-05 bis D-08) ------------------------

def store(lotse, tmp_path, *, text=None, sender=None, evidence=None, name="brief.txt", learn=False):
    """Store one more letter. `sender` renames the sender line, `evidence` replaces the model card."""
    text = ev.LETTER if text is None else text
    proposal = evidence or ev.evidence()
    if sender:
        text = text.replace(ev.SENDER, sender)
        proposal = _other_evidence(sender)
    lotse.llm = ev.Model(proposal, text)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return lotse.start_letter(path, send=True, store=True, learn=learn)


def confirm(lotse, letter_id, goal=None):
    state = lotse.review_state(letter_id)
    values = deepcopy(state["current"])
    if goal is not None:
        values["goal"] = goal
    return lotse.confirm_letter(letter_id, values, state["version"], draft_id=state["draft_id"])


def test_catalog_has_stable_ids_names_aliases_and_responsibility():
    catalog = json.loads((ROOT / "resources" / "bafoeg" / "authorities.json")
                         .read_text(encoding="utf-8"))["authorities"]
    ids = [entry["id"] for entry in catalog]
    assert len(ids) == len(set(ids))
    assert {STW, "bva-koeln", "hochschule", "sonstige", core.NOT_LISTED_ID} <= set(ids)
    assert all(entry["name"] and entry["responsibility"] and isinstance(entry["aliases"], list)
               for entry in catalog)
    assert next(entry for entry in catalog if entry["id"] == STW)["name"] == STW_NAME
    assert next(entry for entry in catalog if entry["id"] == "bva-koeln")["name"] == BVA_NAME


def test_authority_is_suggested_from_the_evidenced_sender_and_the_basis_is_shown(lotse, stored):
    state = lotse.review_state(stored["id"])
    assert state["proposal"]["authority"] == {"id": STW, "name": STW_NAME}
    suggestion = state["authority_suggestion"]
    assert suggestion["id"] == STW
    assert ev.SENDER in suggestion["reason"] and "Liste" in suggestion["reason"]
    assert suggestion["quote"] == f"Absender: {ev.SENDER} (fiktive Teststelle)"
    assert [a["id"] for a in state["authorities"]] == [
        STW, "bva-koeln", "hochschule", "sonstige", core.NOT_LISTED_ID]
    assert all(a["name"] and a["responsibility"] for a in state["authorities"])
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}  # a suggestion assigns nothing


@pytest.mark.parametrize("sender,authority_id,authority_name", [
    ("Bundesverwaltungsamt Köln", "bva-koeln", BVA_NAME),
    ("BVA Köln", "bva-koeln", BVA_NAME),
    ("Studierendenwerk Berlin, BAföG-Amt", STW, STW_NAME),
    ("Hochschule Testhausen", "hochschule", "Hochschule Testhausen"),
    ("Technische Universität Testhausen", "hochschule", "Technische Universität Testhausen"),
    ("Finanzamt Mitte", core.NOT_LISTED_ID, "Finanzamt Mitte"),
    ("Bundesverwaltungsamtshausen", core.NOT_LISTED_ID, "Bundesverwaltungsamtshausen"),
])
def test_known_and_unknown_senders_map_to_distinguishable_entries(lotse, tmp_path, sender,
                                                                   authority_id, authority_name):
    result = store(lotse, tmp_path, sender=sender)
    state = lotse.review_state(result["id"])
    assert state["proposal"]["authority"] == {"id": authority_id, "name": authority_name}
    assert state["current"]["authority"] == state["proposal"]["authority"]
    if authority_id == core.NOT_LISTED_ID:  # an unknown sender is led, explicitly selectable
        assert "nicht in der Liste" in state["authority_suggestion"]["reason"]
        assert core.NOT_LISTED_ID in [a["id"] for a in state["authorities"]]
        assert state["authority_suggestion"]["quote"] == f"Absender: {sender} (fiktive Teststelle)"


def test_unknown_sender_can_be_confirmed_explicitly_as_not_listed(lotse, tmp_path):
    result = store(lotse, tmp_path, sender="Finanzamt Mitte")
    card = confirm(lotse, result["id"])
    assert card["authority"] == "Finanzamt Mitte"
    assert lotse.review_state(result["id"])["status"] == "confirmed"


def test_switching_to_another_listed_entry_is_possible(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["authority"] = {"id": "bva-koeln", "name": BVA_NAME}
    card = lotse.confirm_letter(stored["id"], values, state["version"])
    assert card["authority"] == BVA_NAME


def test_semester_from_the_letter_names_the_proposal_and_gives_the_reason(lotse, stored):
    state = lotse.review_state(stored["id"])
    assert state["proposal"]["goal"] == {"mode": "new", "name": SEMESTER_NAME}
    assert state["current"]["goal"] == state["proposal"]["goal"]
    suggestion = state["goal_suggestion"]
    assert suggestion["semester"] == SEMESTER and suggestion["tie"] is False
    assert SEMESTER in suggestion["reason"] and suggestion["quote"] == SEMESTER
    assert state["semesters"] == [SEMESTER]


@pytest.mark.parametrize("edit,expected_name,expected_semester", [
    (lambda t: t.replace("Sommersemester 2027", "Semester"), "BAföG-Antrag", None),
    (lambda t: t + "\nAußerdem Wintersemester 2026/27.", "BAföG-Antrag", None),
    (lambda t: t.replace("Sommersemester 2027", "Wintersemester 2026/2027"),
     "BAföG · Wintersemester 2026/27", "Wintersemester 2026/27"),
    (lambda t: t.replace("Sommersemester 2027", "Wintersemester 2026"),
     "BAföG · Wintersemester 2026/27", "Wintersemester 2026/27"),
    (lambda t: t.replace("Sommersemester 2027", "Wintersemester 2026/28"),
     "BAföG-Antrag", None),
])
def test_no_semester_is_invented(lotse, tmp_path, edit, expected_name, expected_semester):
    result = store(lotse, tmp_path, text=edit(ev.LETTER))
    state = lotse.review_state(result["id"])
    assert state["proposal"]["goal"] == {"mode": "new", "name": expected_name}
    assert state["goal_suggestion"]["semester"] == expected_semester
    if expected_semester is None:
        assert "kein eindeutiges Semester" in state["goal_suggestion"]["reason"]


def test_existing_application_with_the_evidenced_semester_comes_first(lotse, stored, tmp_path):
    first = confirm(lotse, stored["id"])
    app_id = first["application"]["id"]
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    state = lotse.review_state(second["id"])
    assert state["current"]["goal"] == {"mode": "existing", "application_id": app_id}
    suggestion = state["goal_suggestion"]
    assert suggestion["application_id"] == app_id and suggestion["tie"] is False
    assert SEMESTER in suggestion["reason"] and SEMESTER_NAME in suggestion["reason"]
    assert [(a["id"], a["name"], a["last_letter_date"]) for a in state["applications"]] == [
        (app_id, SEMESTER_NAME, "2027-04-08")]
    assert state["proposal"]["goal"] == {"mode": "new", "name": SEMESTER_NAME}  # AI value unchanged
    assert count(lotse.conn, "confirmed_card") == 1  # nothing assigned before confirming


def test_application_of_another_semester_stays_selectable_but_is_not_suggested(lotse, tmp_path):
    winter = ev.LETTER.replace("Sommersemester 2027", "Wintersemester 2026/27")
    first = confirm(lotse, store(lotse, tmp_path, text=winter)["id"])
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    state = lotse.review_state(second["id"])
    assert state["current"]["goal"] == {"mode": "new", "name": SEMESTER_NAME}
    assert state["goal_suggestion"]["application_id"] is None
    assert [a["id"] for a in state["applications"]] == [first["application"]["id"]]


def test_an_application_is_matched_by_the_semester_of_its_confirmed_letters(lotse, stored,
                                                                           tmp_path):
    first = confirm(lotse, stored["id"], goal={"mode": "new", "name": "Mein Antrag"})
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    state = lotse.review_state(second["id"])
    assert state["current"]["goal"] == {"mode": "existing",
                                        "application_id": first["application"]["id"]}


def test_two_equally_good_applications_need_an_active_choice(lotse, stored, tmp_path):
    first = confirm(lotse, stored["id"])
    other = store(lotse, tmp_path, text=ev.LETTER + "\nB")
    second = confirm(lotse, other["id"], goal={"mode": "new",
                                               "name": f"Zweitantrag {SEMESTER}"})
    third = store(lotse, tmp_path, text=ev.LETTER + "\nC")
    state = lotse.review_state(third["id"])
    ids = {first["application"]["id"], second["application"]["id"]}
    assert state["goal_suggestion"]["tie"] is True
    assert state["current"]["goal"] == {"mode": "choose"}
    assert {a["id"] for a in state["applications"]} == ids
    before = counts(lotse.conn)
    with pytest.raises(core.CoreError) as err:  # never assigned silently
        lotse.confirm_letter(third["id"], deepcopy(state["current"]), state["version"])
    assert err.value.area == "goal"
    assert counts(lotse.conn) == before and lotse.review_state(third["id"])["status"] == "draft"
    card = confirm(lotse, third["id"], goal={"mode": "existing",
                                             "application_id": second["application"]["id"]})
    assert card["application"]["id"] == second["application"]["id"]


def test_application_without_an_evidenced_letter_date_is_marked_unknown(lotse, tmp_path):
    proposal = ev.evidence()
    proposal["letter_date"] = None
    first = confirm(lotse, store(lotse, tmp_path, evidence=proposal)["id"])
    assert first["letter_date"] is None
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    state = lotse.review_state(second["id"])
    assert [a["last_letter_date"] for a in state["applications"]] == [None]


def test_last_letter_date_is_the_latest_evidenced_one(lotse, stored, tmp_path):
    first = confirm(lotse, stored["id"])
    later = ev.evidence()
    later["letter_date"] = ev.candidate("2027-04-20", "Datum: 20. April 2027")
    other = store(lotse, tmp_path, text=ev.LETTER.replace("Datum: 8. April", "Datum: 20. April")
                  + "\nB", evidence=later)
    confirm(lotse, other["id"], goal={"mode": "existing",
                                      "application_id": first["application"]["id"]})
    third = store(lotse, tmp_path, text=ev.LETTER + "\nC")
    state = lotse.review_state(third["id"])
    assert [a["last_letter_date"] for a in state["applications"]] == ["2027-04-20"]


def test_name_clash_in_the_same_authority_is_visible_before_confirming(lotse, stored, tmp_path):
    first = confirm(lotse, stored["id"])
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    typed = {"mode": "new", "name": "  bafög · SOMMERSEMESTER  2027 "}
    updated = lotse.review_letter(second["id"], {"goal": typed}, 1)
    assert updated["name_clash"] == {"id": first["application"]["id"], "name": SEMESTER_NAME,
                                     "last_letter_date": "2027-04-08"}
    values = deepcopy(updated["current"])
    values["summary"]["goal"] = "Mein Ziel bleibt erhalten"
    with pytest.raises(core.ConflictError) as err:
        lotse.confirm_letter(second["id"], values, updated["version"])
    assert SEMESTER_NAME in err.value.message and err.value.area == "goal"
    kept = err.value.state["current"]  # the form keeps what was typed, not only stored values
    assert kept["goal"] == {"mode": "new", "name": "bafög · SOMMERSEMESTER 2027"}
    assert kept["summary"]["goal"] == "Mein Ziel bleibt erhalten"
    assert count(lotse.conn, "application") == 1 and count(lotse.conn, "confirmed_card") == 1


def test_same_name_in_another_authority_is_no_clash(lotse, stored, tmp_path):
    confirm(lotse, stored["id"])
    other = store(lotse, tmp_path, sender="Hochschule Testhausen", text=ev.LETTER + "\nB")
    state = lotse.review_state(other["id"])
    assert state["name_clash"] is None and state["applications"] == []
    assert confirm(lotse, other["id"])["application"]["name"] == SEMESTER_NAME
    assert count(lotse.conn, "application") == 2


def test_parallel_creation_of_the_same_name_is_caught_at_the_commit(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.conn.execute(  # a rival transaction that creates the same name just before ours
        "CREATE TRIGGER rival BEFORE INSERT ON application BEGIN INSERT INTO application"
        " (id, authority, authority_key, name, name_key, goal, created_at) VALUES"
        " ('rival00001', NEW.authority, NEW.authority_key, NEW.name, NEW.name_key, 'x', 'jetzt');"
        " END")
    with pytest.raises(core.ConflictError):
        lotse.confirm_letter(stored["id"], values, state["version"])
    assert lotse.conn.in_transaction is False
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert lotse.review_state(stored["id"])["status"] == "draft"


def test_old_draft_without_authority_id_is_upgraded_on_reading(lotse, stored):
    row = lotse.conn.execute("SELECT id, original_json FROM review_draft").fetchone()
    original = json.loads(row["original_json"])
    original["proposal"]["authority"] = {"name": ev.SENDER}  # as stored by plan 02-04
    original["proposal"]["goal"] = {"mode": "new", "name": "BAföG-Antrag"}
    lotse.conn.execute("DROP TRIGGER trg_draft_original_immutable")
    lotse.conn.execute("UPDATE review_draft SET original_json = ? WHERE id = ?",
                       (json.dumps(original), row["id"]))
    state = lotse.review_state(stored["id"])
    assert state["proposal"]["authority"] == {"id": STW, "name": STW_NAME}
    assert state["current"]["authority"] == {"id": STW, "name": STW_NAME}
    assert lotse.confirm_letter(stored["id"], deepcopy(state["current"]),
                                state["version"])["authority"] == STW_NAME


# --- Gemeinsamer Prüfschritt: Datum gegen Zitat, Original, Amtswechsel (02-05, D-09 bis D-12) ---

NACHFRIST = "Eine Nachfrist gilt bis zum 6. Mai 2027."
LETTER_NACHFRIST = ev.LETTER + "\n" + NACHFRIST


def test_changed_date_that_contradicts_the_quote_is_refused_with_a_concrete_correction(lotse,
                                                                                        stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["tasks"][0]["deadline"] = "2027-05-06"
    with pytest.raises(core.CoreError) as err:
        lotse.confirm_letter(stored["id"], values, state["version"])
    message = err.value.message
    assert err.value.area == "summary"
    assert "2027-05-06" in message and "2027-04-29" in message and ev.DUE in message
    assert "Belegstelle" in message and "Frist" in message  # offers date, quote or removal
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert lotse.review_state(stored["id"])["status"] == "draft"


def test_a_changed_date_with_its_own_letter_quote_is_stored_as_evidenced(lotse, tmp_path):
    result = store(lotse, tmp_path, text=LETTER_NACHFRIST)
    state, values = final_values(lotse, result["id"])
    task = values["summary"]["tasks"][0]
    task["deadline"], task["deadline_quote"] = "2027-05-06", NACHFRIST
    card = lotse.confirm_letter(result["id"], values, state["version"])
    shown = card["tasks"][0]
    assert (shown["deadline"], shown["deadline_basis"]) == ("2027-05-06", "evidence")
    [row] = [e for e in shown["evidence"] if e["role"] == "deadline"]
    masked = lotse.conn.execute("SELECT masked_text FROM letter").fetchone()[0]
    assert row["quote"] == NACHFRIST and masked[row["span_start"]:row["span_stop"]] == NACHFRIST
    assert row["letter_date"] == "2027-04-08" and row["value_matches"] == 1
    assert shown["original"]["deadline"] == "2027-04-29"
    assert shown["original"]["deadline_quote"] == ev.DUE
    assert shown["changed"] == {"action": False, "deadline": True}
    assert card["changed"] == {"summary": True, "authority": False}


@pytest.mark.parametrize("quote,why", [
    ("Diese Stelle gibt es nicht. 6. Mai 2027", "nicht wörtlich"),
    (ev.DUE, "nicht genau das Datum"),
    ("Nachfrist", "nicht genau das Datum"),
    ("x" * 600, "höchstens"),
])
def test_a_wrong_deadline_quote_is_refused_without_any_row(lotse, tmp_path, quote, why):
    result = store(lotse, tmp_path, text=LETTER_NACHFRIST)
    state, values = final_values(lotse, result["id"])
    task = values["summary"]["tasks"][0]
    task["deadline"], task["deadline_quote"] = "2027-05-06", quote
    with pytest.raises(core.CoreError, match=why) as err:
        lotse.confirm_letter(result["id"], values, state["version"])
    assert err.value.area == "summary"
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}


def test_an_ambiguous_deadline_quote_is_refused(lotse, tmp_path):
    result = store(lotse, tmp_path, text=LETTER_NACHFRIST + "\n" + NACHFRIST)
    state, values = final_values(lotse, result["id"])
    task = values["summary"]["tasks"][0]
    task["deadline"], task["deadline_quote"] = "2027-05-06", NACHFRIST
    with pytest.raises(core.CoreError, match="mehrfach"):
        lotse.confirm_letter(result["id"], values, state["version"])
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}


def test_a_quote_without_a_date_is_refused(lotse, tmp_path):
    result = store(lotse, tmp_path, text=LETTER_NACHFRIST)
    state, values = final_values(lotse, result["id"])
    task = values["summary"]["tasks"][0]
    task["deadline"], task["deadline_quote"] = None, NACHFRIST
    with pytest.raises(core.CoreError, match="ohne Datum"):
        lotse.confirm_letter(result["id"], values, state["version"])


def test_removing_the_date_is_an_allowed_unevidenced_state_without_a_calendar_date(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["tasks"][0]["deadline"] = None
    card = lotse.confirm_letter(stored["id"], values, state["version"])
    task = card["tasks"][0]
    assert (task["deadline"], task["deadline_basis"]) == (None, "none")
    assert not [e for e in task["evidence"] if e["role"] == "deadline"]


def test_a_date_entered_where_the_letter_has_none_is_stored_as_not_evidenced(lotse, tmp_path):
    proposal = ev.evidence()
    proposal["tasks"][0]["deadline"] = None
    result = store(lotse, tmp_path, evidence=proposal)
    state, values = final_values(lotse, result["id"])
    assert values["summary"]["tasks"][0]["deadline"] is None
    values["summary"]["tasks"][0]["deadline"] = "2027-06-01"
    card = lotse.confirm_letter(result["id"], values, state["version"])
    assert (card["tasks"][0]["deadline"], card["tasks"][0]["deadline_basis"]) == (
        "2027-06-01", "unevidenced")


def test_the_original_proposal_stays_unchanged_and_changes_are_distinguishable(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["tasks"][0]["action"] = "Formblatt 3 <b>per Post</b> senden"
    values["authority"] = {"id": "sonstige", "name": "Eine andere Stelle"}
    card = lotse.confirm_letter(stored["id"], values, state["version"])
    assert card["changed"] == {"summary": True, "authority": True}
    assert card["tasks"][0]["changed"] == {"action": True, "deadline": False}
    assert card["tasks"][0]["original"]["action"] == ev.ACTION
    assert card["original"]["authority"] == {"id": STW, "name": STW_NAME}
    assert card["authority"] == "Eine andere Stelle"
    row = lotse.conn.execute("SELECT original_json FROM review_draft").fetchone()
    assert json.loads(row[0])["proposal"]["summary"]["tasks"][0]["action"] == ev.ACTION
    after = lotse.conn.execute("SELECT end_values_json FROM confirmed_card").fetchone()[0]
    assert "<b>per Post</b>" in json.loads(after)["summary"]["tasks"][0]["action"]


def test_unchanged_values_and_the_shown_suggestion_are_not_marked_as_edited(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    same = lotse.review_letter(stored["id"], {"summary": values["summary"],
                                              "authority": values["authority"]}, state["version"])
    assert same["touched"] == {"summary": False, "authority": False, "goal": False}
    first = confirm(lotse, stored["id"])
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    shown = lotse.review_state(second["id"])
    assert shown["current"]["goal"]["mode"] == "existing"  # the suggestion is on screen
    accepted = lotse.review_letter(second["id"], {"goal": shown["current"]["goal"]},
                                   shown["version"])
    assert accepted["touched"]["goal"] is False
    other = lotse.review_letter(second["id"], {"goal": {"mode": "new", "name": "Etwas anderes"}},
                                accepted["version"])
    assert other["touched"]["goal"] is True and first["application"]["id"]


def test_authority_switch_keeps_all_other_corrections_and_asks_for_a_new_application(lotse, stored,
                                                                                     tmp_path):
    first = confirm(lotse, stored["id"])
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    shown = lotse.review_state(second["id"])
    values = deepcopy(shown["current"])
    assert values["goal"] == {"mode": "existing", "application_id": first["application"]["id"]}
    values["summary"]["tasks"][0]["action"] = "Meine Korrektur der Aufgabe"
    values["summary"]["goal"] = "Mein Ziel"
    state = lotse.review_letter(second["id"], {"summary": values["summary"],
                                               "goal": values["goal"]}, shown["version"])
    switched = lotse.review_letter(second["id"], {"authority": {"id": "bva-koeln",
                                                                "name": BVA_NAME}},
                                   state["version"])
    assert switched["current"]["authority"] == {"id": "bva-koeln", "name": BVA_NAME}
    assert switched["current"]["summary"] == state["current"]["summary"]  # corrections kept
    assert switched["current"]["summary"]["tasks"][0]["action"] == "Meine Korrektur der Aufgabe"
    assert switched["touched"] == {"summary": True, "authority": True, "goal": False}
    assert switched["current"]["goal"] == {"mode": "choose"}  # only the application is asked again
    assert switched["applications"] == []
    assert "nicht zu dieser Behörde" in switched["goal_notice"]
    assert switched["evidence"]["tasks"][0]["deadline"]["quote"] == ev.DUE  # evidence view stays

    values = deepcopy(switched["current"])
    values["goal"] = {"mode": "new", "name": "Antrag beim BVA"}
    card = lotse.confirm_letter(second["id"], values, switched["version"])
    assert card["authority"] == BVA_NAME and card["application"]["name"] == "Antrag beim BVA"
    assert card["tasks"][0]["action"] == "Meine Korrektur der Aufgabe" and card["goal"] == "Mein Ziel"


def test_old_application_with_a_new_authority_is_refused_at_the_commit(lotse, stored, tmp_path):
    first = confirm(lotse, stored["id"])
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.")
    state, values = final_values(lotse, second["id"])
    values["authority"] = {"id": "bva-koeln", "name": BVA_NAME}
    values["goal"] = {"mode": "existing", "application_id": first["application"]["id"]}
    with pytest.raises(core.CoreError) as err:
        lotse.confirm_letter(second["id"], values, state["version"])
    assert err.value.area == "goal" and "anderen Behörde" in err.value.message
    assert count(lotse.conn, "confirmed_card") == 1


def test_evidence_view_for_the_form_carries_the_original_quotes(lotse, stored):
    state = lotse.review_state(stored["id"])
    task = state["evidence"]["tasks"][0]
    assert task["deadline"] == {"value": "2027-04-29", "quote": ev.DUE}
    assert task["action"]["quote"] == f"2. {ev.ACTION}"
    assert state["evidence"]["letter_date"]["value"] == "2027-04-08"
    assert state["original_tasks"][0] == {"action": ev.ACTION, "deadline": "2027-04-29"}
    assert state["changed"] == {"summary": False, "authority": False, "goal": False}


# --- Über den bestehenden Upload erreichbar (HTTP) ----------------------------------------------

def upload_fragment(web, *, store=True, learn=True, letter=ev.LETTER, proposal=None):
    web.lotse.llm = ev.Model(proposal or ev.evidence(), letter)
    status, headers, body = web.request(
        "POST", f"/api/letters?send=1&store={int(store)}&learn={int(learn)}", body=letter.encode(),
        headers={"X-Filename": "brief.txt"})
    assert status == 200 and headers["content-type"].startswith("text/html"), body
    return body.decode("utf-8")


def post_json(web, path, payload, **kw):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    return web.request("POST", path, body=body, headers={"Content-Type": "application/json"}, **kw)


def confirm_payload(web, **override):
    lotse = web.lotse
    letter_id = lotse.conn.execute("SELECT id FROM letter").fetchone()["id"]
    state = lotse.review_state(letter_id)
    payload = {"draft_id": state["draft_id"], "version": state["version"],
               "end_values": deepcopy(state["current"])}
    payload.update(override)
    return letter_id, payload


def test_upload_fragment_offers_review_but_creates_no_card(web):
    html = upload_fragment(web)
    assert 'class="bestaetigung"' in html
    assert "Zusammenfassung und Zuordnung bestätigen" in html
    assert 'data-version="1"' in html and "data-draft-id=" in html
    assert "KI-generiert – bitte Original prüfen" in html
    assert ev.SENDER in html and ev.GOAL in html and "2027-04-29" in html
    assert "/ics/" not in html  # no calendar link before the confirmation
    assert 'class="korrektur"' not in html  # the old single-field form is gone for new drafts
    assert " checked" not in html  # nothing is pre-confirmed
    assert count(web.lotse.conn, "confirmed_card") == 0
    assert count(web.lotse.conn, "review_draft") == 1


def test_unsaved_upload_shows_only_a_transient_result(web):
    html = upload_fragment(web, store=False, learn=False)
    assert "bestätigen" not in html and "bestaetigung" not in html
    assert "Nicht gespeichert" in html and "/ics/" not in html
    assert count(web.lotse.conn, "review_draft") == 0


def test_deliberate_confirm_returns_the_card_with_authority_and_application(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    status, headers, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    html = body.decode("utf-8")
    assert status == 200 and headers["content-type"].startswith("text/html"), html
    assert "Bestätigt" in html and ev.SENDER in html and SEMESTER_NAME in html
    assert ev.ACTION in html and "2027-04-29" in html and ev.DUE in html  # task, date and quote
    assert 'href="/uebersicht"' in html
    assert count(web.lotse.conn, "confirmed_card") == 1 and count(web.lotse.conn, "card_task") == 1


def test_double_submit_and_lost_response_leave_exactly_one_card(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    path = f"/api/letters/{letter_id}/confirm"
    first = post_json(web, path, payload)
    again = post_json(web, path, payload)  # lost answer: the same request once more
    assert first[0] == again[0] == 200 and first[2] == again[2]
    assert counts(web.lotse.conn) == {"application": 1, "confirmed_card": 1, "card_task": 1,
                                      "card_evidence": 5}


def test_different_second_confirmation_is_409_with_the_current_state(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    path = f"/api/letters/{letter_id}/confirm"
    assert post_json(web, path, payload)[0] == 200
    payload["end_values"]["summary"]["tasks"][0]["action"] = "etwas anderes"
    status, _, body = post_json(web, path, payload)
    data = json.loads(body)
    assert status == 409 and "schon" in data["error"]
    assert data["scope"] == "result" and ev.ACTION in data["html"]  # shows what is stored now
    assert count(web.lotse.conn, "confirmed_card") == 1


def test_stale_version_is_409_and_shows_the_form_with_the_current_values(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    edited = deepcopy(payload["end_values"]["summary"])
    edited["tasks"][0]["deadline"] = "2027-05-06"
    status, _, body = post_json(web, f"/api/letters/{letter_id}/review",
                                {"draft_id": payload["draft_id"], "version": 1,
                                 "end_values": {"summary": edited}})
    assert status == 200 and json.loads(body)["version"] == 2
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)  # version 1
    data = json.loads(body)
    assert status == 409 and data["scope"] == "form" and "2027-05-06" in data["html"]
    assert 'data-version="2"' in data["html"] and data["error"] in data["html"]
    assert count(web.lotse.conn, "confirmed_card") == 0


def test_confirm_route_guards_and_bad_requests_leave_no_partial_state(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    path = f"/api/letters/{letter_id}/confirm"
    assert post_json(web, path, payload, lotse_header=False)[0] == 403
    assert post_json(web, "/api/letters/zzzz/confirm", payload)[0] == 404
    assert post_json(web, "/api/letters/0123456789/confirm", payload)[0] == 404
    assert post_json(web, path, b"{kaputt")[0] == 400
    assert post_json(web, path, {"version": 1})[0] == 400
    assert post_json(web, path, {**payload, "version": "1"})[0] == 400
    assert post_json(web, path, {**payload, "draft_id": "nicht gültig"})[0] == 400
    assert post_json(web, path, {**payload, "draft_id": "ffffffffff"})[0] == 400  # foreign draft
    for forged in ({"original": {}}, {"event_type": "corrected"}, {"consent_learn": 1},
                   {"learn": True}, {"letter_id": "ffffffffff"}):
        assert post_json(web, path, {**payload, **forged})[0] == 400, forged
    assert post_json(web, path, {**payload, "end_values": {"original": {}}})[0] == 400
    big = {**payload, "pad": "x" * 60_000}
    assert post_json(web, path, big)[0] == 413
    assert counts(web.lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert web.lotse.review_state(letter_id)["status"] == "draft"
    assert post_json(web, path, payload)[0] == 200  # the untouched draft can still be confirmed


def test_confirm_for_unsaved_letter_is_refused(web):
    upload_fragment(web, store=False, learn=False)
    letter_id = web.lotse.conn.execute("SELECT id FROM letter").fetchone()["id"]
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm",
                                {"draft_id": None, "version": 1, "end_values": {}})
    assert status == 400 and "nicht gespeichert" in json.loads(body)["error"]
    assert count(web.lotse.conn, "review_draft") == 0


def test_old_single_correction_cannot_confirm_or_learn_for_a_new_draft(web):
    upload_fragment(web)
    letter_id, _ = confirm_payload(web)
    status, _, body = post_json(web, f"/api/letters/{letter_id}/korrektur",
                                {"field": "deadline", "value": "15.01.2027"})
    assert status == 409 and "Prüfung" in json.loads(body)["error"]
    assert count(web.lotse.conn, "corrections") == 0
    assert count(web.lotse.conn, "confirmed_card") == 0
    assert web.lotse.review_state(letter_id)["status"] == "draft"


def test_confirm_without_learning_consent_works_over_http(web):
    upload_fragment(web, learn=False)
    letter_id, payload = confirm_payload(web)
    assert post_json(web, f"/api/letters/{letter_id}/confirm", payload)[0] == 200
    assert count(web.lotse.conn, "confirmed_card") == 1
    assert count(web.lotse.conn, "learning_event") == 0


def test_app_js_sends_only_end_values_and_blocks_the_button(web):
    status, _, body = web.request("GET", "/static/app.js")
    js = body.decode("utf-8")
    assert status == 200 and "/confirm" in js and "form.bestaetigung" in js
    assert "button.disabled = true" in js and "409" in js and "textContent" in js
    for forbidden in ("original", "event_type", "consent"):
        assert forbidden not in js.split("form.bestaetigung", 1)[1], forbidden


def test_overview_shows_the_review_status(web):
    upload_fragment(web)
    _, _, body = web.request("GET", "/uebersicht")
    assert "Nicht bestätigt" in body.decode("utf-8")
    letter_id, payload = confirm_payload(web)
    post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    _, _, body = web.request("GET", "/uebersicht")
    html = body.decode("utf-8")
    # Plan 02-06: bestätigte Briefe stehen als Karte unter Behörde und Antrag, nicht mehr im
    # Entwurfstisch; dort bleibt nichts zurück.
    assert "Briefkarte" in html and SEMESTER_NAME in html and STW_NAME in html
    assert "Noch nicht bestätigte Briefe" not in html


# --- Behörde und Antrag im gewöhnlichen Formular (HTTP, 02-05) ---------------------------------

def test_form_shows_the_authority_list_and_the_basis_of_the_suggestion(web):
    html = upload_fragment(web)
    assert 'name="authority_id"' in html
    for name in (STW_NAME, BVA_NAME, "Hochschule", "Sonstige", "Nicht in der Liste"):
        assert name in html
    assert re.search(r'<option value="stw-berlin-bafoeg"[^>]*selected', html)
    assert f"Absender: {ev.SENDER}" in html  # the evidenced sender line is the stated basis
    assert "passt zu" in html and "Bearbeitet BAföG-Anträge" in html  # responsibility is shown
    assert 'name="application_choice"' in html and 'value="new"' in html
    assert SEMESTER_NAME in html and f"„{SEMESTER}“" in html  # the name and the reason
    assert " checked" not in html and "bestätigt" in html.lower()


def test_unknown_sender_is_led_to_not_in_the_list(web):
    letter = ev.LETTER.replace(ev.SENDER, "Finanzamt Mitte")
    html = upload_fragment(web, letter=letter, proposal=_other_evidence("Finanzamt Mitte"))
    assert re.search(r'<option value="nicht-in-der-liste"[^>]*selected', html)
    assert "nicht in der Liste" in html and 'value="Finanzamt Mitte"' in html


def latest_letter(web):
    return web.lotse.conn.execute(
        "SELECT id FROM letter ORDER BY created_at DESC, rowid DESC").fetchone()["id"]


def test_tie_is_shown_without_preselection_and_is_refused_over_http(web):
    lotse = web.lotse
    ids = []
    for index, name in enumerate((None, f"Zweitantrag {SEMESTER}")):
        upload_fragment(web, letter=ev.LETTER + f"\nBrief {index}")
        letter_id = latest_letter(web)
        state = lotse.review_state(letter_id)
        values = deepcopy(state["current"])
        if name:
            values["goal"] = {"mode": "new", "name": name}
        ids.append(lotse.confirm_letter(letter_id, values, state["version"])["application"]["id"])
    html = upload_fragment(web, letter=ev.LETTER + "\nBrief 3")
    assert '<option value="" selected' in html
    assert all(f'<option value="{app_id}"' in html for app_id in ids)
    assert html.count("letzter Brief vom 2027-04-08") == 2
    assert not re.search(r'<option value="[0-9a-f]{10}"[^>]*selected', html)
    letter_id = latest_letter(web)
    state = lotse.review_state(letter_id)
    payload = {"draft_id": state["draft_id"], "version": state["version"],
               "end_values": deepcopy(state["current"])}
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    data = json.loads(body)
    assert status == 400 and data["area"] == "goal" and "Antrag" in data["error"]
    assert count(lotse.conn, "confirmed_card") == 2
    payload["end_values"]["goal"] = {"mode": "existing", "application_id": ids[1]}
    assert post_json(web, f"/api/letters/{letter_id}/confirm", payload)[0] == 200


def test_application_name_clash_is_409_and_keeps_the_typed_values(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    assert post_json(web, f"/api/letters/{letter_id}/confirm", payload)[0] == 200
    upload_fragment(web, letter=ev.LETTER + "\nZweites Schreiben.")
    second = latest_letter(web)
    state = web.lotse.review_state(second)
    values = deepcopy(state["current"])
    values["goal"] = {"mode": "new", "name": "bafög · sommersemester 2027"}
    values["summary"]["goal"] = "Behaltenes Ziel"
    status, _, body = post_json(web, f"/api/letters/{second}/confirm",
                                {"draft_id": state["draft_id"], "version": state["version"],
                                 "end_values": values})
    data = json.loads(body)
    assert status == 409 and data["scope"] == "form" and data["area"] == "goal"
    assert "Behaltenes Ziel" in data["html"] and "bafög · sommersemester 2027" in data["html"]
    assert SEMESTER_NAME in data["error"]


def test_app_js_sends_authority_id_and_the_application_choice(web):
    js = web.request("GET", "/static/app.js")[2].decode("utf-8")
    form_part = js.split("form.bestaetigung", 1)[1]
    assert "authority_id" in js and "application_choice" in js
    for forbidden in ("original", "event_type", "consent"):
        assert forbidden not in form_part, forbidden


# --- Gemeinsamer Prüfschritt über HTTP (02-05) ------------------------------------------------

def test_form_has_one_change_button_per_area_and_one_common_confirmation(web):
    html = upload_fragment(web)
    assert html.count("data-edit") == 3 and html.count('type="submit"') == 1
    assert html.count("data-apply") == 3
    for area in ("summary", "authority", "goal"):
        assert f'<fieldset data-area="{area}" data-mode="locked"' in html
    assert "Von dir geändert" not in html  # nothing edited yet
    assert 'name="deadline_quote"' in html and ev.DUE in html  # the evidence stays in the form
    assert "Datum: 8. April 2027" in html
    assert " checked" not in html


def test_edit_then_rerender_shows_the_changed_value_and_the_foldable_original(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    edited = deepcopy(payload["end_values"]["summary"])
    edited["tasks"][0]["action"] = "Meine <i>Korrektur</i>"
    status, _, body = post_json(web, f"/api/letters/{letter_id}/review",
                                {"draft_id": payload["draft_id"], "version": 1,
                                 "end_values": {"summary": edited}})
    data = json.loads(body)
    assert status == 200 and data["version"] == 2 and data["touched"]["summary"] is True
    # a stale confirmation shows the form again from the stored state
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    html = json.loads(body)["html"]
    assert status == 409 and "Von dir geändert" in html
    assert "Meine &lt;i&gt;Korrektur&lt;/i&gt;" in html and "<i>" not in html
    assert '<details class="original">' in html
    assert ev.ACTION in html.split('<details class="original">', 1)[1]
    assert "KI-generiert – bitte Original prüfen" in html.split('<details class="original">', 1)[1]


def test_authority_switch_over_http_returns_the_refreshed_application_area(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    assert post_json(web, f"/api/letters/{letter_id}/confirm", payload)[0] == 200
    upload_fragment(web, letter=ev.LETTER + "\nZweites Schreiben.")
    second = latest_letter(web)
    state = web.lotse.review_state(second)
    summary = deepcopy(state["current"]["summary"])
    summary["goal"] = "Behaltenes Ziel"
    status, _, body = post_json(web, f"/api/letters/{second}/review",
                                {"draft_id": state["draft_id"], "version": state["version"],
                                 "end_values": {"summary": summary, "goal": state["current"]["goal"]}})
    version = json.loads(body)["version"]
    status, _, body = post_json(web, f"/api/letters/{second}/review",
                                {"draft_id": state["draft_id"], "version": version,
                                 "end_values": {"authority": {"id": "bva-koeln",
                                                              "name": BVA_NAME}}})
    data = json.loads(body)
    assert status == 200 and data["version"] == version + 1
    assert 'data-area="goal"' in data["goal_html"]
    assert '<option value="" selected>' in data["goal_html"]
    assert "Alle anderen Angaben bleiben erhalten" in data["goal_html"]
    assert web.lotse.review_state(second)["current"]["summary"]["goal"] == "Behaltenes Ziel"


def test_contradicting_date_over_http_is_400_with_the_area_and_leaves_the_form_data(web):
    upload_fragment(web)
    letter_id, payload = confirm_payload(web)
    payload["end_values"]["summary"]["tasks"][0]["deadline"] = "2027-05-06"
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    data = json.loads(body)
    assert status == 400 and data["area"] == "summary"
    assert "2027-04-29" in data["error"] and "Belegstelle" in data["error"]
    assert count(web.lotse.conn, "confirmed_card") == 0
    payload["end_values"]["summary"]["tasks"][0]["deadline"] = "2027-04-29"
    assert post_json(web, f"/api/letters/{letter_id}/confirm", payload)[0] == 200


def test_confirmed_view_shows_the_change_the_quote_and_the_foldable_original(web):
    letter = LETTER_NACHFRIST
    upload_fragment(web, letter=letter)
    letter_id, payload = confirm_payload(web)
    task = payload["end_values"]["summary"]["tasks"][0]
    task["deadline"], task["deadline_quote"] = "2027-05-06", NACHFRIST
    task["action"] = "Formblatt 3 <script>x</script> senden"
    status, _, body = post_json(web, f"/api/letters/{letter_id}/confirm", payload)
    html = body.decode("utf-8")
    assert status == 200 and html.count("Von dir geändert") >= 2
    assert "2027-05-06" in html and NACHFRIST in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    original = html.split('<details class="original">', 1)[1]
    assert "2027-04-29" in original and ev.DUE in original and ev.ACTION in original
    assert "KI-generiert – bitte Original prüfen" in original
    assert html.index("2027-05-06") < html.index('<details class="original">')  # change first


def test_app_js_applies_edits_per_area_and_focuses_the_affected_area(web):
    js = web.request("GET", "/static/app.js")[2].decode("utf-8")
    form_part = js.split("form.bestaetigung", 1)[1]
    assert "/review" in js and "data-edit" in js and "data-apply" in js
    assert "goal_html" in js and "data.area" in js and "[data-area=" in js
    assert "deadline_quote" in js and "button.disabled = true" in js
    for forbidden in ("original", "event_type", "consent"):
        assert forbidden not in form_part, forbidden


# --- Plan 02-06: Relevanz des Folgeschreibens vor dem Bestätigen sichtbar ----------------------

def test_review_shows_receipt_and_reference_statements_before_confirming(lotse, tmp_path):
    text, proposal = ev.april_second()
    lotse.llm = ev.Model(proposal, text)
    path = tmp_path / "zweiter.txt"
    path.write_text(text, encoding="utf-8")
    letter_id = lotse.start_letter(path, send=True, store=True)["id"]
    relations = lotse.review_state(letter_id)["relations"]
    assert [r["quote"] for r in relations["references"]] == [
        "Bitte beachten Sie dafür die Frist aus unserem Schreiben vom 8. April."]
    assert relations["references"][0]["label"] == "8. April"
    assert [r["quote"] for r in relations["receipts"]] == [
        "die Immatrikulationsbescheinigung für das Sommersemester 2027 ist bei uns eingegangen."]
    assert count(lotse.conn, "card_task") == 0  # Anzeigen allein ändert nichts

    plain = ev.LETTER  # ein Erstbrief ohne beides
    first = tmp_path / "erster.txt"
    first.write_text(plain, encoding="utf-8")
    lotse.llm = ev.Model(ev.evidence(), plain)
    other = lotse.start_letter(first, send=True, store=True)["id"]
    assert lotse.review_state(other)["relations"] == {"receipts": [], "references": []}


# --- Lernereignisse je Prüfpunkt (02-07, LERN-01/02/04) -----------------------------------------

AREA_ORDER = ("summary", "authority", "goal")
UNCHANGED, AFTER_EDIT, CORRECTED = "confirmed_unchanged", "confirmed_after_edit", "corrected"
OTHER_AUTHORITY = {"id": "sonstige", "name": "Eine andere Stelle"}
OTHER_GOAL = {"mode": "new", "name": "Etwas ganz anderes"}


def events(conn):
    return {r["checkpoint"]: dict(r) for r in conn.execute("SELECT * FROM learning_event ORDER BY id")}


def event_types(conn):
    return tuple(events(conn)[area]["event_type"] for area in AREA_ORDER)


def edit_summary(values):
    values["summary"]["tasks"][0]["action"] = "Formblatt 3 per Post senden"


def edit_authority(values):
    values["authority"] = deepcopy(OTHER_AUTHORITY)


def edit_goal(values):
    values["goal"] = deepcopy(OTHER_GOAL)


EDITS = {"summary": edit_summary, "authority": edit_authority, "goal": edit_goal}


def go_and_return(lotse, letter_id, area):
    """Acknowledge a changed value for `area`, then bring the shown value back to the original."""
    state, values = final_values(lotse, letter_id)
    changed = deepcopy(values)
    EDITS[area](changed)
    step = lotse.review_letter(letter_id, {area: changed[area]}, state["version"])
    assert step["touched"][area] is True
    back = lotse.review_letter(letter_id, {area: values[area]}, step["version"])
    assert back["current"][area] == state["current"][area] and back["touched"][area] is True
    return back["version"], values


@pytest.mark.parametrize("scenario,expected", [
    ("untouched", (UNCHANGED, UNCHANGED, UNCHANGED)),
    ("summary", (CORRECTED, UNCHANGED, UNCHANGED)),
    ("authority", (UNCHANGED, CORRECTED, UNCHANGED)),
    ("goal", (UNCHANGED, UNCHANGED, CORRECTED)),
    ("all", (CORRECTED, CORRECTED, CORRECTED)),
    ("back-summary", (AFTER_EDIT, UNCHANGED, UNCHANGED)),
    ("back-authority", (UNCHANGED, AFTER_EDIT, UNCHANGED)),
    ("back-goal", (UNCHANGED, UNCHANGED, AFTER_EDIT)),
    ("back-summary-then-corrected", (CORRECTED, UNCHANGED, UNCHANGED)),
])
def test_each_area_gets_its_own_type_from_server_original_edits_and_end_values(
        lotse, stored, scenario, expected):
    letter_id = stored["id"]
    if scenario.startswith("back-"):
        version, values = go_and_return(lotse, letter_id, scenario.split("-")[1])
    else:
        state, values = final_values(lotse, letter_id)
        version = state["version"]
    if scenario in ("summary", "back-summary-then-corrected"):
        edit_summary(values)
    elif scenario in ("authority", "goal"):
        EDITS[scenario](values)
    elif scenario == "all":
        for edit in EDITS.values():
            edit(values)
    card = lotse.confirm_letter(letter_id, values, version)
    rows = events(lotse.conn)
    assert sorted(rows) == sorted(AREA_ORDER) and count(lotse.conn, "learning_event") == 3
    assert event_types(lotse.conn) == expected
    for row in rows.values():
        assert row["letter_id"] == letter_id and row["card_id"] == card["id"] and row["created_at"]
    for area, kind in zip(AREA_ORDER, expected):  # unchanged and re-confirmed values equal the original
        same = rows[area]["original_masked"] == rows[area]["final_masked"]
        assert same == (kind != CORRECTED), area


def test_event_texts_carry_the_masked_before_and_after_of_each_area(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    edit_summary(values)
    edit_authority(values)
    edit_goal(values)
    lotse.confirm_letter(stored["id"], values, state["version"])
    rows = events(lotse.conn)
    before = json.loads(rows["summary"]["original_masked"])
    after = json.loads(rows["summary"]["final_masked"])
    assert before["tasks"][0]["action"] == ev.ACTION and before["tasks"][0]["deadline"] == "2027-04-29"
    assert after["tasks"][0]["action"] == "Formblatt 3 per Post senden"
    assert json.loads(rows["authority"]["original_masked"]) == {"id": STW, "name": STW_NAME}
    assert json.loads(rows["authority"]["final_masked"]) == OTHER_AUTHORITY
    assert json.loads(rows["goal"]["original_masked"]) == {"mode": "new", "name": SEMESTER_NAME}
    assert json.loads(rows["goal"]["final_masked"]) == OTHER_GOAL
    for row in rows.values():  # no letter text, no quote and no draft data travels with the event
        assert ev.LETTER not in json.dumps(row) and ev.DUE not in json.dumps(row)


def test_event_values_are_masked_on_both_sides(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["tasks"][0]["action"] = "Neu, Mail studentin@example.org"
    values["goal"] = {"mode": "new", "name": "Antrag studentin@example.org"}
    lotse.confirm_letter(stored["id"], values, state["version"])
    dump = json.dumps(events(lotse.conn), ensure_ascii=False)
    assert "studentin@example.org" not in dump and "[E-MAIL]" in dump


def test_application_accepted_or_chosen_by_the_student_changes_only_the_goal_event(lotse, stored,
                                                                                    tmp_path):
    confirm(lotse, stored["id"])  # creates the application of this semester
    second = store(lotse, tmp_path, text=ev.LETTER + "\nZweites Schreiben.", learn=True)
    shown = lotse.review_state(second["id"])
    assert shown["current"]["goal"]["mode"] == "existing"  # the suggestion is on screen
    lotse.confirm_letter(second["id"], deepcopy(shown["current"]), shown["version"])
    rows = [r for r in events(lotse.conn).values() if r["letter_id"] == second["id"]]
    assert len(rows) == 3 and {r["event_type"] for r in rows} == {UNCHANGED}
    goal = next(r for r in rows if r["checkpoint"] == "goal")
    assert json.loads(goal["final_masked"]) == {"mode": "existing", "name": SEMESTER_NAME}
    assert goal["original_masked"] == goal["final_masked"]  # what was shown is what was confirmed

    third = store(lotse, tmp_path, text=ev.LETTER + "\nDrittes Schreiben.", learn=True)
    state = lotse.review_state(third["id"])
    values = deepcopy(state["current"])
    values["goal"] = deepcopy(OTHER_GOAL)  # deviates from the shown suggestion
    lotse.confirm_letter(third["id"], values, state["version"])
    goal = lotse.conn.execute("SELECT * FROM learning_event WHERE letter_id = ? AND"
                              " checkpoint = 'goal'", (third["id"],)).fetchone()
    assert goal["event_type"] == CORRECTED
    assert json.loads(goal["original_masked"]) == {"mode": "existing", "name": SEMESTER_NAME}
    assert json.loads(goal["final_masked"]) == OTHER_GOAL


def test_no_learning_consent_means_no_event_at_all(lotse, tmp_path):
    result = store(lotse, tmp_path, learn=False)
    state, values = final_values(lotse, result["id"])
    edit_summary(values)
    lotse.confirm_letter(result["id"], values, state["version"])
    assert count(lotse.conn, "confirmed_card") == 1 and count(lotse.conn, "learning_event") == 0


def test_consent_is_read_from_the_stored_row_at_the_moment_of_confirming(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.conn.execute("UPDATE letter SET consent_learn = 0 WHERE id = ?", (stored["id"],))
    lotse.confirm_letter(stored["id"], values, state["version"])
    assert count(lotse.conn, "confirmed_card") == 1 and count(lotse.conn, "learning_event") == 0


@pytest.mark.parametrize("forged", [
    lambda v: v.__setitem__("learning_events", [{"checkpoint": "summary"}]),
    lambda v: v.__setitem__("event_type", "corrected"),
    lambda v: v.__setitem__("consent_learn", 1),
    lambda v: v.__setitem__("letter_id", "ffffffffff"),
    lambda v: v.__setitem__("original", {"summary": {}}),
    lambda v: v["summary"].__setitem__("event_type", "confirmed_unchanged"),
    lambda v: v["summary"]["tasks"][0].__setitem__("original", "x"),
    lambda v: v["authority"].__setitem__("original", {}),
    lambda v: v["goal"].__setitem__("original", {}),
])
def test_browser_fields_for_original_event_type_consent_or_foreign_ids_are_refused(lotse, stored,
                                                                                    forged):
    state, values = final_values(lotse, stored["id"])
    forged(values)
    with pytest.raises(core.CoreError):
        lotse.confirm_letter(stored["id"], values, state["version"])
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert count(lotse.conn, "learning_event") == 0


def test_identical_repeat_and_double_click_add_no_event_rows(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])
    before = events(lotse.conn)
    for _ in range(2):
        again = lotse.confirm_letter(stored["id"], deepcopy(values), state["version"])
        assert again["already_confirmed"] is True
    assert events(lotse.conn) == before and len(before) == 3


def test_a_competing_different_completion_leaves_the_three_events_alone(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    rival = core.Lotse.open(tmp_path / "lotse.db", None)
    try:
        lotse.confirm_letter(stored["id"], values, state["version"])
        before = events(lotse.conn)
        changed = deepcopy(values)
        edit_authority(changed)
        with pytest.raises(core.ConflictError):
            rival.confirm_letter(stored["id"], changed, state["version"])
        assert events(rival.conn) == before
        assert rival.confirm_letter(stored["id"], deepcopy(values), state["version"])
        assert count(rival.conn, "learning_event") == 3
    finally:
        rival.close()


def test_a_failure_between_the_events_rolls_card_and_events_back_together(lotse, stored, tmp_path):
    state, values = final_values(lotse, stored["id"])
    lotse.conn.execute("CREATE TRIGGER boom BEFORE INSERT ON learning_event"
                       " WHEN NEW.checkpoint = 'authority' BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.IntegrityError, match="boom"):
        lotse.confirm_letter(stored["id"], values, state["version"])
    assert lotse.conn.in_transaction is False
    assert counts(lotse.conn) == {t: 0 for t in CARD_TABLES}
    assert count(lotse.conn, "learning_event") == 0  # the first event went with the rollback
    other = db.connect(tmp_path / "lotse.db")
    try:
        assert count(other, "learning_event") == 0 and count(other, "confirmed_card") == 0
    finally:
        other.close()
    assert lotse.review_state(stored["id"])["status"] == "draft"
    lotse.conn.execute("DROP TRIGGER boom")  # the same call works once the defect is gone
    lotse.confirm_letter(stored["id"], values, state["version"])
    assert count(lotse.conn, "learning_event") == 3 and count(lotse.conn, "confirmed_card") == 1


def test_events_over_http_follow_the_stored_consent_not_the_request(web):
    upload_fragment(web, learn=True)
    letter_id, payload = confirm_payload(web)
    path = f"/api/letters/{letter_id}/confirm"
    payload["end_values"]["summary"]["tasks"][0]["action"] = "per Post senden"
    assert post_json(web, path, {**payload, "consent_learn": 0})[0] == 400  # no client consent
    assert count(web.lotse.conn, "learning_event") == 0
    assert post_json(web, path, payload)[0] == 200
    assert post_json(web, path, payload)[0] == 200  # lost answer, same request again
    assert event_types(web.lotse.conn) == (CORRECTED, UNCHANGED, UNCHANGED)
    assert count(web.lotse.conn, "learning_event") == 3
