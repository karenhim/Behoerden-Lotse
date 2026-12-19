"""Walking skeleton end to end over HTTP: upload -> core.Lotse -> lotse.db -> German fragment."""
import json

from config import HERE

SAMPLE = HERE / "gold" / "samples" / "finanzamt_01.txt"
UPLOAD = "/api/letters?send=1&store=1&learn=0&lang=de"


def test_upload_stores_letter_and_renders_german_result(web):
    status, headers, body = web.request(
        "POST", UPLOAD, body=SAMPLE.read_bytes(), headers={"X-Filename": "finanzamt_01.txt"})
    text = body.decode("utf-8")

    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert "Absender" in text and "Finanzamt Berlin-Mitte" in text and "KI-generiert" in text
    assert headers["content-security-policy"] == "default-src 'self'"
    assert headers["x-content-type-options"] == "nosniff"

    conn = web.lotse.conn
    rows = conn.execute("SELECT * FROM letter").fetchall()
    assert len(rows) == 1
    row = rows[0]
    assert (row["consent_send"], row["consent_store"], row["consent_learn"]) == (1, 1, 0)
    assert row["consent_at"] is not None and row["masked_text"] is not None
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    tables = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"letter", "corrections", "usage"} <= tables


def test_refused_send_creates_nothing(web):
    status, _, body = web.request(
        "POST", "/api/letters?store=1", body=SAMPLE.read_bytes(),
        headers={"X-Filename": "finanzamt_01.txt"})

    assert status == 400
    assert json.loads(body)["error"] == "Ohne Senden kann der Lotse den Brief nicht lesen."
    assert web.lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0
    assert web.lotse.llm.calls == []
