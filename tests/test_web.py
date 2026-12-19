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


# --- Plan 01-06, Aufgabe 1: Server gegen fremde Seiten und kaputte Uploads absichern ---------

import socket  # noqa: E402
import tempfile  # noqa: E402

import pytest  # noqa: E402

import core  # noqa: E402

LETTER_FILENAME = {"X-Filename": "brief.txt"}


def raw_post(port, raw_bytes):
    """Send exactly these bytes and return the status code of the first response line."""
    with socket.create_connection(("127.0.0.1", port), timeout=30) as sock:
        sock.sendall(raw_bytes)
        chunks = []
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
    return int(b"".join(chunks).split(b" ", 2)[1])


def letter_count(web):
    return web.lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0]


def post_letter(web, query="send=1&store=1", headers=None, body=None, **kw):
    sent = {**LETTER_FILENAME, **(headers or {})}
    payload = SAMPLE.read_bytes() if body is None else body
    return web.request("POST", f"/api/letters?{query}", body=payload, headers=sent, **kw)


def test_post_without_lotse_header_is_rejected(web):
    status, _, body = post_letter(web, lotse_header=False)

    assert status == 403
    assert "Lotse-Kennung" in json.loads(body)["error"]
    assert letter_count(web) == 0
    assert web.lotse.llm.calls == []


def test_foreign_origin_is_rejected(web):
    status, _, _ = post_letter(web, headers={"Origin": "http://evil.example"})
    assert status == 403
    assert letter_count(web) == 0 and web.lotse.llm.calls == []
    for origin in (f"http://127.0.0.1:{web.port}", f"http://localhost:{web.port}"):
        assert post_letter(web, headers={"Origin": origin})[0] == 200


def test_foreign_host_is_rejected(web):
    assert web.request("GET", "/", headers={"Host": "evil.example"})[0] == 403
    status, _, _ = post_letter(web, headers={"Host": "evil.example"})
    assert status == 403
    assert letter_count(web) == 0 and web.lotse.llm.calls == []
    assert web.request("GET", "/", headers={"Host": f"localhost:{web.port}"})[0] == 200


def test_missing_content_length_is_411(web):
    raw = (f"POST /api/letters?send=1 HTTP/1.1\r\nHost: 127.0.0.1:{web.port}\r\n"
           "X-Lotse: 1\r\nX-Filename: brief.txt\r\nConnection: close\r\n\r\n").encode()

    assert raw_post(web.port, raw) == 411
    assert letter_count(web) == 0 and web.lotse.llm.calls == []


def test_empty_upload_is_rejected(web):
    status, _, body = post_letter(web, body=b"")

    assert status == 400
    assert "Leere Datei" in json.loads(body)["error"]
    assert letter_count(web) == 0 and web.lotse.llm.calls == []


def test_oversized_upload_is_413(web, monkeypatch):
    import app
    monkeypatch.setattr(app, "MAX_UPLOAD_BYTES", 10)

    status, _, _ = post_letter(web)

    assert status == 413
    assert letter_count(web) == 0 and web.lotse.llm.calls == []


def test_unsupported_suffix_is_400(web):
    status, _, body = post_letter(web, headers={"X-Filename": "brief.exe"}, body=b"MZ")

    assert status == 400
    assert "Dateityp nicht unterstützt: .exe" in json.loads(body)["error"]
    assert letter_count(web) == 0 and web.lotse.llm.calls == []


@pytest.mark.parametrize("value", ["yes", "true", "2", ""])
def test_invalid_consent_values_are_refused(web, value):
    status, _, body = post_letter(web, query=f"send={value}&store=1")

    assert status == 400
    assert json.loads(body)["error"] == core.SEND_REQUIRED_MESSAGE
    assert letter_count(web) == 0 and web.lotse.llm.calls == []


def test_invalid_store_value_counts_as_refused(web):
    assert post_letter(web, query="send=1&store=ja")[0] == 200
    row = web.lotse.conn.execute("SELECT consent_store FROM letter").fetchone()
    assert row["consent_store"] == 0


def record_temp_files(monkeypatch):
    paths = []
    real = tempfile.mkstemp

    def recording(*args, **kwargs):
        fd, path = real(*args, **kwargs)
        paths.append(path)
        return fd, path

    monkeypatch.setattr(tempfile, "mkstemp", recording)
    return paths


def test_temp_file_removed_even_on_error(web, monkeypatch):
    import os
    paths = record_temp_files(monkeypatch)
    assert post_letter(web)[0] == 200
    assert len(paths) == 1

    def boom(*args, **kwargs):
        raise RuntimeError("Modell nicht erreichbar")

    monkeypatch.setattr(web.lotse, "start_letter", boom)
    status, headers, body = post_letter(web)

    assert status == 500
    assert headers["content-type"].startswith("application/json")
    assert "Modell nicht erreichbar" in json.loads(body)["error"]
    assert len(paths) == 2
    assert not any(os.path.exists(p) for p in paths)


def test_refused_send_creates_no_temp_file(web, monkeypatch):
    paths = record_temp_files(monkeypatch)

    status, _, _ = post_letter(web, query="store=1")

    assert status == 400
    assert paths == []


def test_security_headers_on_every_response(web, monkeypatch):
    import app
    responses = [web.request("GET", "/"),
                 post_letter(web, lotse_header=False),
                 web.request("GET", "/gibt-es-nicht")]
    monkeypatch.setattr(app, "MAX_UPLOAD_BYTES", 10)
    responses.append(post_letter(web))

    assert [r[0] for r in responses] == [200, 403, 404, 413]
    for _, headers, _ in responses:
        assert headers["content-security-policy"] == "default-src 'self'"
        assert headers["x-content-type-options"] == "nosniff"
