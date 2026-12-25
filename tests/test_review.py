"""Plan 02-04: bewusste Bestätigung einer gespeicherten Analyse, atomar im Kern (BRIEF-02, ZUORD-03/04).

Alle Tests laufen offline gegen echte temporäre SQLite-Dateien. Der Kern liefert Original und
Version selbst; der Browser sendet nur Endwerte, IDs und die Versionskennung.
"""
import json
import sqlite3
from copy import deepcopy

import pytest

import core
import db
import test_evidence as ev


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
    assert state["proposal"]["authority"] == {"name": ev.SENDER}
    assert state["proposal"]["goal"] == {"mode": "new", "name": "BAföG-Antrag"}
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

    assert card["application"]["name"] == "BAföG-Antrag" and card["authority"] == ev.SENDER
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


def test_learning_consent_does_not_yet_write_learning_events(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    lotse.confirm_letter(stored["id"], values, state["version"])
    assert count(lotse.conn, "learning_event") == 0  # first writer is plan 02-07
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
        changed["authority"]["name"] = "Anderes Amt"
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
    assert values2["authority"] == {"name": "Hochschule Testhausen"}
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
    values2["goal"] = {"mode": "new", "name": "  bafög-ANTRAG "}
    with pytest.raises(core.ConflictError) as err:
        lotse.confirm_letter(second["id"], values2, state2["version"])
    assert "BAföG-Antrag" in err.value.message  # the form keeps the name and shows the clash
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


def test_changed_deadline_is_stored_as_not_evidenced(lotse, stored):
    state, values = final_values(lotse, stored["id"])
    values["summary"]["tasks"][0]["deadline"] = "2027-05-06"
    card = lotse.confirm_letter(stored["id"], values, state["version"])
    task = card["tasks"][0]
    assert (task["deadline"], task["deadline_basis"]) == ("2027-05-06", "unevidenced")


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
        assert count(lotse.conn, "learning_event") == 0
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
    assert row["status"] == "confirmed" and row["application"] == "BAföG-Antrag"
    assert row["authority"] == ev.SENDER


def test_existing_core_correction_stays_available_for_core_and_cli_callers(lotse, stored):
    result = lotse.correct_letter(stored["id"], "deadline", "15.01.2027")
    assert result["right"] == "2027-01-15"
    assert count(lotse.conn, "confirmed_card") == 0  # a correction never confirms a card
    assert lotse.review_state(stored["id"])["status"] == "draft"


# --- Über den bestehenden Upload erreichbar (HTTP) ----------------------------------------------

def upload_fragment(web, *, store=True, learn=True, letter=ev.LETTER):
    web.lotse.llm = ev.Model(ev.evidence(), letter)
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
    assert "Bestätigt" in html and ev.SENDER in html and "BAföG-Antrag" in html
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
    assert "Bestätigt" in html and "BAföG-Antrag" in html
