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
