import json
import io
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest

from llm import Reply
from privacy import mask


FIRST = Path(__file__).resolve().parents[1] / "testfaelle/bafoeg/01-nachforderung/01-brief.txt"
LETTER = FIRST.read_text(encoding="utf-8")
SENDER = "Amt für Ausbildungsförderung"
GOAL = "BAföG-Förderung erhalten"
ACTION = "die Einkommenserklärung eines Elternteils (Formblatt 3)"
DUE = "Bitte reichen Sie beide Unterlagen bis zum 29. April 2027 ein."


def candidate(value, quote):
    return {"value": value, "quote": quote}


def evidence():
    return {
        "sender": candidate(SENDER, f"Absender: {SENDER} (fiktive Teststelle)"),
        "goal": candidate(GOAL, "Betreff: Zwei Unterlagen zu Ihrem Förderungsantrag"),
        "letter_date": candidate("2027-04-08", "Datum: 8. April 2027"),
        "tasks": [{"action": candidate(ACTION, f"2. {ACTION}"),
                   "deadline": candidate("2027-04-29", DUE)}],
    }


class Model:
    def __init__(self, proposal, transcript=LETTER):
        self.proposal = proposal
        self.transcript = transcript
        self.calls = []

    def __call__(self, *, purpose, messages, **kw):
        self.calls.append(purpose)
        usage = {"input_tokens": 1, "output_tokens": 1, "cost_eur": 0}
        if purpose == "ocr":
            return Reply(text=self.transcript, usage=usage)
        if purpose == "explainer":
            return Reply(text="Bitte prüfen Sie die Unterlagen.", usage=usage)
        assert purpose == "extraction"
        assert "evidence" in kw["schema"]["required"]
        assert mask(self.transcript).strip() in messages[0]["content"]
        return Reply(text="", data={
            "sender": SENDER, "action": ACTION, "deadline": "2027-04-29", "letter_type": "other",
            "confidence": {"sender": 1, "deadline": 1, "action": 1},
            "evidence": deepcopy(self.proposal),
        }, usage=usage)


def upload(web, data, name="brief.txt", store=True):
    status, _, body = web.request("POST", f"/api/letters?send=1&store={int(store)}&learn=1",
                                  body=data, headers={"X-Filename": name})
    assert status == 200, body
    return body.decode()


@pytest.mark.parametrize("store", [True, False])
def test_upload_receipt_and_reopened_database(web, tmp_path, store):
    letter = LETTER + "\nKontakt: studentin@example.org"
    web.lotse.llm = Model(evidence(), letter)
    html = upload(web, letter.encode(), store=store)
    preview = html.split("<details>")[0]
    for text in [GOAL, "KI-generiert – bitte Original prüfen", DUE, f"2. {ACTION}",
                 "Absender: " + SENDER, "Betreff: Zwei Unterlagen", "Datum: 8. April"]:
        assert text in preview
    assert "studentin@example.org" not in html
    with sqlite3.connect(tmp_path / "lotse.db") as reopened:
        row = reopened.execute("SELECT masked_text, pred_json FROM letter").fetchone()
    if store:
        assert row[0] == mask(letter)
        proposal = json.loads(row[1])["evidence"]
        assert proposal["goal"]["value"] == GOAL
        for field in [proposal["letter_date"], proposal["sender"], proposal["goal"],
                      proposal["tasks"][0]["action"], proposal["tasks"][0]["deadline"]]:
            assert row[0][field["start"]:field["stop"]] == field["quote"]
            assert field["role"] in {"sender", "goal", "action", "deadline", "letter_date"}
    else:
        assert row == (None, None)


MULTIPLE = ("BAföG-Antrag\nAbsender: Förderstelle\nDatum: 8. April 2027\n"
            "Bitte Formblatt 3 bis zum 29. April 2027 senden.\n"
            "Bitte Bescheinigung bis zum 2. Mai 2027 senden.\n"
            "Unser Schreiben vom 18. April 2027 liegt bei.\n"
            "Beleg doppelt. Beleg doppelt.\nKontakt: studentin@example.org")


def multiple():
    return {
        "sender": candidate("Förderstelle", "Absender: Förderstelle"),
        "goal": candidate(GOAL, "BAföG-Antrag"),
        "letter_date": candidate("2027-04-08", "Datum: 8. April 2027"),
        "tasks": [
            {"action": candidate("Formblatt 3", "Formblatt 3"),
             "deadline": candidate("2027-04-29", MULTIPLE.splitlines()[3])},
            {"action": candidate("Bescheinigung", "Bescheinigung"),
             "deadline": candidate("2027-05-02", MULTIPLE.splitlines()[4])},
        ],
    }


@pytest.mark.parametrize("value,quote", [
    ("2027-04-18", "Unser Schreiben vom 18. April 2027 liegt bei."),
    ("2027-04-08", "Datum: 8. April 2027"),
    ("2027-04-30", MULTIPLE.splitlines()[3]),
    ("2027-05-02", MULTIPLE.splitlines()[4]),
    ("2027-04-29", "Beleg doppelt."),
    ("2027-04-29", "Das steht hier nirgendwo."),
])
def test_unsupported_deadline_does_not_replace_valid_sibling(web, value, quote):
    proposed = multiple()
    proposed["tasks"][0]["deadline"] = candidate(value, quote)
    web.lotse.llm = Model(proposed, MULTIPLE)
    html = upload(web, MULTIPLE.encode())
    assert "Keine Frist gefunden" in html.split("<details>")[0]
    saved = json.loads(web.lotse.conn.execute("SELECT pred_json FROM letter").fetchone()[0])
    assert saved["deadline"] is None
    assert saved["evidence"]["tasks"][1]["deadline"]["value"] == "2027-05-02"


def test_date_roles_checked_in_original_context_and_ambiguous_pairing_declined(web):
    line = "Formblatt 3 bis zum 29. April 2027 und Bescheinigung bis zum 2. Mai 2027 senden."
    text = MULTIPLE.replace("\n".join(MULTIPLE.splitlines()[3:5]), line)
    proposed = multiple()
    proposed["letter_date"] = candidate("2027-04-18", "18. April 2027")
    proposed["tasks"][0]["deadline"] = candidate("2027-05-02", "bis zum 2. Mai 2027")
    web.lotse.llm = Model(proposed, text)
    upload(web, text.encode())
    saved = json.loads(web.lotse.conn.execute("SELECT pred_json FROM letter").fetchone()[0])
    assert saved["evidence"]["letter_date"] is None
    assert saved["evidence"]["tasks"][0]["deadline"] is None


def binary_letter(kind):
    from PIL import Image, ImageDraw
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    buf = io.BytesIO()
    if kind == "text-pdf":
        writer = PdfWriter()
        page = writer.add_blank_page(width=600, height=800)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                 NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica"),
                                 NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        stream = DecodedStreamObject()
        lines = " Tj T* ".join(f"({line})" for line in MULTIPLE.splitlines())
        stream.set_data(f"BT /F1 12 Tf 16 TL 20 750 Td {lines} Tj ET".encode("cp1252"))
        page[NameObject("/Contents")] = writer._add_object(stream)
        writer.write(buf)
    else:
        image = Image.new("RGB", (550, 170), "white")
        ImageDraw.Draw(image).multiline_text((8, 8), MULTIPLE, fill="black")
        image.save(buf, format="JPEG" if kind == "photo" else "PDF")
    return buf.getvalue()


@pytest.mark.parametrize("kind", ["photo", "text-pdf", "scan-pdf"])
def test_binary_upload_pairs_distinct_tasks_and_discards_original(web, tmp_path, monkeypatch, kind):
    import tempfile

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(upload_dir))
    model = web.lotse.llm = Model(multiple(), MULTIPLE)
    html = upload(web, binary_letter(kind), "brief.jpg" if kind == "photo" else "brief.pdf",
                  store=False)
    preview = html.split("<details>")[0]
    for label in ["Absender", "Ziel", "Aufgabe", "Frist"]:
        assert label in preview
    assert preview.index("Formblatt 3") < preview.index("2027-04-29") < preview.index("Bescheinigung")
    assert preview.index("Bescheinigung") < preview.index("2027-05-02")
    assert "studentin@example.org" not in html
    assert model.calls == ([] if kind == "text-pdf" else ["ocr"]) + ["extraction", "explainer"]
    assert list(upload_dir.iterdir()) == []


# --- Plan 02-06: zwei Schreiben, ein Antrag (BRIEF-03, BRIEF-04, ZUORD-04) ---------------------

CASES = Path(__file__).resolve().parents[1] / "testfaelle" / "bafoeg"
APRIL = "01-nachforderung"
MAY = "02-nachforderung"


def case_text(case, number):
    return (CASES / case / f"0{number}-brief.txt").read_text(encoding="utf-8")


def _card(text, header_date, tasks, goal_quote):
    """Evidence proposal for one team-case letter; tasks are (value, action quote, deadline)."""
    line = next(l for l in text.splitlines() if l.startswith("Absender:"))
    return {
        "sender": candidate(SENDER, line),
        "goal": candidate(GOAL, goal_quote),
        "letter_date": candidate(header_date[0], header_date[1]),
        "tasks": [{"action": candidate(value, quote),
                   "deadline": candidate(due[0], due[1]) if due else None}
                  for value, quote, due in tasks]}


def april_first():
    text = case_text(APRIL, 1)
    due = ("2027-04-29", DUE)
    return text, _card(text, ("2027-04-08", "Datum: 8. April 2027"), [
        ("Ihre Immatrikulationsbescheinigung für das Sommersemester 2027",
         "1. Ihre Immatrikulationsbescheinigung für das Sommersemester 2027", due),
        (ACTION, f"2. {ACTION}", due)], "Betreff: Zwei Unterlagen zu Ihrem Förderungsantrag")


def april_second():
    text = case_text(APRIL, 2)
    return text, _card(text, ("2027-04-20", "Datum: 20. April 2027"), [
        ("Einkommenserklärung (Formblatt 3)",
         "Die Einkommenserklärung (Formblatt 3) liegt uns weiterhin nicht vor.", None)],
        "Betreff: Rückmeldung zu Ihren Unterlagen")


def may_first():
    text = case_text(MAY, 1)
    due = ("2027-05-24", "Bitte reichen Sie beide Nachweise bis zum 24. Mai 2027 ein.")
    return text, _card(text, ("2027-05-03", "Datum: 3. Mai 2027"), [
        ("eine Kopie Ihrer Lohnabrechnung für März 2027", "1. eine Kopie Ihrer Lohnabrechnung für März 2027", due),
        ("Bescheinigung Ihrer Krankenkasse über Ihre Mitgliedschaft",
         "2. eine Bescheinigung Ihrer Krankenkasse über Ihre Mitgliedschaft", due)],
        "Betreff: Fehlende Unterlagen zu Ihrem Förderungsantrag")


def may_second():
    text = case_text(MAY, 2)
    return text, _card(text, ("2027-05-14", "Datum: 14. Mai 2027"), [
        ("Lohnabrechnung für März 2027", "Die Lohnabrechnung für März 2027 fehlt uns noch.", None)],
        "Betreff: Eingang einer Unterlage")


def confirm_letter(lotse, tmp_path, letter, name, application=None):
    """Store and confirm one letter; later letters join the given application."""
    text, proposal = letter
    lotse.llm = Model(proposal, text)
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    result = lotse.start_letter(path, send=True, store=True, learn=True)
    state = lotse.review_state(result["id"])
    values = deepcopy(state["current"])
    if application:
        values["goal"] = {"mode": "existing", "application_id": application}
    card = lotse.confirm_letter(result["id"], values, state["version"], draft_id=state["draft_id"])
    return result["id"], card["application"]["id"]


def pair(lotse, tmp_path, first, second, reverse=False):
    order = [(second, "zweiter.txt"), (first, "erster.txt")] if reverse else \
        [(first, "erster.txt"), (second, "zweiter.txt")]
    ids, application = {}, None
    for letter, name in order:
        ids[name], application = confirm_letter(lotse, tmp_path, letter, name, application)
    return ids["erster.txt"], ids["zweiter.txt"], application


@pytest.mark.parametrize("first,second,action,due,date1,date2,receipt_of", [
    (april_first, april_second, "Einkommenserklärung (Formblatt 3)", "2027-04-29",
     "2027-04-08", "2027-04-20", "Immatrikulationsbescheinigung"),
    (may_first, may_second, "Lohnabrechnung für März 2027", "2027-05-24",
     "2027-05-03", "2027-05-14", "Krankenkasse")])
def test_team_cases_show_open_task_deadline_and_receipt_from_two_letters(
        lotse, tmp_path, first, second, action, due, date1, date2, receipt_of):
    first_id, second_id, application = pair(lotse, tmp_path, first(), second())
    status = lotse.application_status(application)

    [open_task] = status["open_with_deadline"]
    assert open_task["action"] == action and open_task["deadline"] == due
    assert status["open_unknown"] == []
    # die Aufgabe belegt das zweite Schreiben, die Frist das erste
    assert open_task["action_evidence"]["letter_id"] == second_id
    assert open_task["action_evidence"]["letter_date"] == date2
    assert "fehlt uns noch" in open_task["action_evidence"]["quote"] or \
        "liegt uns weiterhin nicht vor" in open_task["action_evidence"]["quote"]
    assert open_task["deadline_evidence"]["letter_id"] == first_id
    assert open_task["deadline_evidence"]["letter_date"] == date1
    assert open_task["reference"]["state"] == "resolved"
    assert open_task["reference"]["target_letter_id"] == first_id
    assert "Schreiben vom" in open_task["reference"]["quote"]
    assert open_task["export"] == {"letter_id": first_id, "task_id": open_task["export"]["task_id"]}

    [done] = status["received"]  # nur der ausdrücklich gemeldete Nachweis ist erledigt
    assert receipt_of in done["action"] or receipt_of in done["action_evidence"]["quote"]
    assert done["receipt"]["letter_id"] == second_id and done["receipt"]["letter_date"] == date2
    assert "eingegangen" in done["receipt"]["quote"]
    assert done["action_evidence"]["letter_id"] == first_id


def test_reference_date_never_becomes_a_deadline_in_the_stored_card(lotse, tmp_path):
    _, second_id, _ = pair(lotse, tmp_path, april_first(), april_second())
    rows = lotse.conn.execute(
        "SELECT t.deadline, t.deadline_basis FROM card_task t JOIN confirmed_card c"
        " ON c.id = t.card_id WHERE c.letter_id = ?", (second_id,)).fetchall()
    assert [(r[0], r[1]) for r in rows] == [(None, "none")]
    roles = {r[0] for r in lotse.conn.execute(
        "SELECT e.role FROM card_evidence e JOIN confirmed_card c ON c.id = e.card_id"
        " WHERE c.letter_id = ?", (second_id,))}
    assert "deadline" not in roles  # kein Zitat aus dem Bezugssatz als Fristbeleg


@pytest.mark.parametrize("first,second", [(april_first, april_second), (may_first, may_second)])
def test_reverse_confirmation_order_offers_the_deadline_as_update_only(
        lotse, tmp_path, first, second):
    first_id, _, application = pair(lotse, tmp_path, first(), second(), reverse=True)
    status = lotse.application_status(application)

    assert status["open_with_deadline"] == []  # noch keine bestätigte Frist
    [task] = status["open_unknown"]
    assert task["deadline"] is None and task["deadline_state"] == "suggested"
    assert task["suggested_deadline"] in ("2027-04-29", "2027-05-24")
    assert task["reference"]["state"] == "suggested"
    assert task["deadline_evidence"]["letter_id"] == first_id
    assert task["export"] is None  # erst nach Bestätigung auf Karte und Kalender
    assert len(status["received"]) == 1


def test_without_the_first_letter_the_deadline_stays_unknown_and_the_gap_is_named(
        lotse, tmp_path):
    _, application = confirm_letter(lotse, tmp_path, april_second(), "zweiter.txt")
    status = lotse.application_status(application)

    assert status["open_with_deadline"] == []
    [task] = status["open_unknown"]
    assert task["deadline"] is None and task["suggested_deadline"] is None
    assert task["reference"]["state"] == "missing"
    assert task["reference"]["label"] == "8. April" and task["reference"]["date"] == "2027-04-08"
    assert "Schreiben vom 8. April" in task["reference"]["quote"]
    assert status["received"] == []  # ohne früheres Schreiben gibt es nichts zu erledigen


def test_a_letter_of_another_application_with_the_same_date_gives_no_deadline(lotse, tmp_path):
    foreign_id, foreign_app = confirm_letter(lotse, tmp_path, april_first(), "fremder.txt")
    second = april_second()
    lotse.llm = Model(second[1], second[0])
    path = tmp_path / "zweiter.txt"
    path.write_text(second[0], encoding="utf-8")
    result = lotse.start_letter(path, send=True, store=True)
    state = lotse.review_state(result["id"])
    values = deepcopy(state["current"])
    values["goal"] = {"mode": "new", "name": "BAföG · anderer Antrag"}
    card = lotse.confirm_letter(result["id"], values, state["version"], draft_id=state["draft_id"])
    other = card["application"]["id"]
    assert other != foreign_app

    status = lotse.application_status(other)
    [task] = status["open_unknown"]
    assert task["deadline"] is None and task["reference"]["state"] == "missing"
    assert task["deadline_evidence"] is None and status["received"] == []
    assert lotse.application_status(foreign_app)["open_with_deadline"]  # der fremde Antrag bleibt


def test_reference_to_a_date_without_letter_is_not_resolved(lotse, tmp_path):
    text, proposal = april_first()
    text = text.replace("Datum: 8. April 2027", "Datum: 9. April 2027")
    proposal["letter_date"] = candidate("2027-04-09", "Datum: 9. April 2027")
    _, application = confirm_letter(lotse, tmp_path, (text, proposal), "erster.txt")
    confirm_letter(lotse, tmp_path, april_second(), "zweiter.txt", application)

    [task] = [t for t in lotse.application_status(application)["open_unknown"]
              if "Formblatt 3" in t["action"]]
    assert task["deadline"] is None and task["reference"]["state"] == "missing"


# --- Reine Zuordnungsregeln ohne Datenbank ------------------------------------------------------

def letter(letter_id, day, order, text, tasks):
    return {"id": letter_id, "date": day, "order": order, "text": text, "tasks": tasks}


def task(task_id, action, deadline=None, basis="none", act=None, due=None):
    rows = []
    for role, span in (("action", act), ("deadline", due)):
        if span is None:
            continue
        text, quote, letter_id, day = span
        start = text.index(quote)
        rows.append({"role": role, "quote": quote, "start": start, "stop": start + len(quote),
                     "letter_id": letter_id, "letter_date": day})
    return {"id": task_id, "action": action, "deadline": deadline, "basis": basis,
            "evidence": rows}


def test_deadlines_sort_ascending_and_unknown_follow_directly_after():
    import evidence
    text = "Datum: 1. März 2027\nBitte A bis zum 5. Mai 2027.\nBitte B bis zum 2. April 2027.\nC.\n"
    letters = [letter("l1", "2027-03-01", 0, text, [
        task("t1", "Gehaltsnachweis Arbeitgeber", "2027-05-05", "evidence",
             act=(text, "Bitte A", "l1", "2027-03-01"),
             due=(text, "bis zum 5. Mai 2027", "l1", "2027-03-01")),
        task("t2", "Meldebescheinigung Bürgeramt", "2027-04-02", "evidence",
             act=(text, "Bitte B", "l1", "2027-03-01"),
             due=(text, "bis zum 2. April 2027", "l1", "2027-03-01")),
        task("t3", "Steuerbescheid Finanzamt", None, "none",
             act=(text, "C.", "l1", "2027-03-01"))])]
    status = evidence.build_status(letters)
    assert [o["deadline"] for o in status["open_with_deadline"]] == ["2027-04-02", "2027-05-05"]
    assert [o["action"] for o in status["open_unknown"]] == ["Steuerbescheid Finanzamt"]


def test_receipt_matching_two_open_tasks_changes_nothing():
    import evidence
    first = "Datum: 1. März 2027\nBitte Lohnabrechnung Januar senden.\nBitte Lohnabrechnung Februar senden.\n"
    second = "Datum: 9. März 2027\nDie Lohnabrechnung ist eingegangen.\n"
    letters = [
        letter("l1", "2027-03-01", 0, first, [
            task("t1", "Lohnabrechnung Januar", act=(first, "Lohnabrechnung Januar", "l1", "2027-03-01")),
            task("t2", "Lohnabrechnung Februar", act=(first, "Lohnabrechnung Februar", "l1", "2027-03-01"))]),
        letter("l2", "2027-03-09", 1, second, [])]
    status = evidence.build_status(letters)
    assert status["received"] == [] and len(status["open_unknown"]) == 2


def test_negated_or_foreign_wording_is_no_receipt():
    import evidence
    assert evidence.find_receipts("Die Einkommenserklärung (Formblatt 3) liegt uns weiterhin nicht vor.") == []
    assert evidence.find_receipts("Unterlage fehlt, nicht eingegangen.") == []
    [one] = evidence.find_receipts("Alles gut. Ihre Mitgliedsbescheinigung ist eingegangen. Danke.")
    assert one["quote"] == "Ihre Mitgliedsbescheinigung ist eingegangen."


def test_duplicate_reference_sentence_resolves_once_and_other_sheet_does_not_match():
    import evidence
    sentence = "Bitte beachten Sie dafür die Frist aus unserem Schreiben vom 8. April."
    second = f"Datum: 20. April 2027\n\nFormblatt 3 liegt nicht vor. {sentence} {sentence}\n"
    first = "Datum: 8. April 2027\nFormblatt 3 bis zum 29. April 2027 und Formblatt 4 bis zum 30. April 2027\n"
    letters = [
        letter("l1", "2027-04-08", 0, first, [
            task("a", "Formblatt 4", "2027-04-30", "evidence",
                 act=(first, "Formblatt 4", "l1", "2027-04-08"),
                 due=(first, "bis zum 30. April 2027", "l1", "2027-04-08")),
            task("b", "Formblatt 3", "2027-04-29", "evidence",
                 act=(first, "Formblatt 3", "l1", "2027-04-08"),
                 due=(first, "bis zum 29. April 2027", "l1", "2027-04-08"))]),
        letter("l2", "2027-04-20", 1, second, [
            task("c", "Formblatt 3", act=(second, "Formblatt 3 liegt nicht vor.", "l2", "2027-04-20"))])]
    status = evidence.build_status(letters)
    deadlines = {o["action"]: o["deadline"] for o in status["open_with_deadline"]}
    assert deadlines == {"Formblatt 3": "2027-04-29", "Formblatt 4": "2027-04-30"}


# --- Plan 02-09: unplausibler Monat im Verweis (WR-01) ------------------------------------------

# WR-03: re.I lässt „i“ auch auf U+0131 und U+0130 passen; der Treffer ist kein Monatsname.
@pytest.mark.parametrize("month", ["0.", "00.", "13.", "99.", "Apr\u0131l", "Jun\u0130"])
def test_reference_with_an_impossible_month_is_dropped(month):
    import evidence
    sentence = f"Bitte beachten Sie die Frist aus unserem Schreiben vom 8. {month} 2027."
    assert evidence.find_references(sentence) == []


@pytest.mark.parametrize("month, label", [("1.", "8. Januar"), ("12.", "8. Dezember")])
def test_reference_months_one_and_twelve_stay_valid(month, label):
    import evidence
    [ref] = evidence.find_references(f"Es gilt die Frist aus dem Schreiben vom 8. {month}")
    assert (ref["label"], ref["month"]) == (label, int(month.rstrip(".")))


def test_impossible_month_leaves_the_deadline_open_without_a_reference():
    import evidence
    text = ("Datum: 20. April 2027\n\nFormblatt 3 fehlt. Es gilt die Frist aus unserem"
            " Schreiben vom 8. 13.\n")
    letters = [letter("l1", "2027-04-20", 0, text, [
        task("t1", "Formblatt 3", act=(text, "Formblatt 3 fehlt.", "l1", "2027-04-20"))])]
    status = evidence.build_status(letters)
    assert status["open_with_deadline"] == []
    [open_task] = status["open_unknown"]
    assert open_task["deadline"] is None and open_task["reference"] is None
