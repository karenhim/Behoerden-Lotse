import json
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
            assert row[0][field["start"]:field["end"]] == field["quote"]
            assert field["role"] in {"sender", "goal", "action", "deadline", "letter_date"}
    else:
        assert row == (None, None)
