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


# --- Plan 01-06, Aufgabe 2: Einwilligungsdialog, Kamera, Sprachwahl und Korrektur ------------

from html.parser import HTMLParser  # noqa: E402


class _Inputs(HTMLParser):
    """Collects every <input>, <select> and <option> of a page with its attributes."""

    def __init__(self):
        super().__init__()
        self.inputs, self.selects, self.options = [], [], []
        self._select = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input":
            self.inputs.append(attrs)
        elif tag == "select":
            self._select = attrs.get("name") or attrs.get("id")
            self.selects.append(attrs)
        elif tag == "option":
            self.options.append((self._select, attrs))

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


def start_page(web):
    status, _, body = web.request("GET", "/")
    assert status == 200
    html = body.decode("utf-8")
    parsed = _Inputs()
    parsed.feed(html)
    return html, parsed


def letter_id(web):
    return web.lotse.conn.execute("SELECT id FROM letter").fetchone()["id"]


def correct(web, lid, payload, **kw):
    return web.request("POST", f"/api/letters/{lid}/korrektur", body=json.dumps(payload).encode(),
                       headers={"Content-Type": "application/json"}, **kw)


def test_consent_checkboxes_start_unticked(web):
    _, page = start_page(web)
    boxes = {i["name"]: i for i in page.inputs if i.get("type") == "checkbox"}

    assert set(boxes) == {"send", "store", "learn"}
    assert all("checked" not in box for box in boxes.values())
    assert "disabled" in boxes["learn"]
    assert "disabled" not in boxes["send"] and "disabled" not in boxes["store"]


def test_send_notice_visible(web):
    html, _ = start_page(web)
    assert "Ohne Senden kann der Lotse den Brief nicht lesen." in html


def test_camera_and_file_inputs(web):
    html, page = start_page(web)
    by_id = {i["id"]: i for i in page.inputs if "id" in i}

    assert "Foto aufnehmen" in html and "Datei wählen" in html
    assert by_id["foto"]["accept"] == "image/*" and by_id["foto"]["capture"] == "environment"
    assert by_id["datei"]["accept"] == "image/*,application/pdf"
    assert "capture" not in by_id["datei"]


def test_language_choice(web):
    html, page = start_page(web)
    assert '<select name="lang"' in html
    langs = {a["value"]: a for sel, a in page.options if sel == "lang"}
    assert set(langs) == {"de", "en"} and "selected" in langs["de"] and "selected" not in langs["en"]

    import explainer
    status, _, body = post_letter(web, query="send=1&store=1&lang=en")
    assert status == 200
    assert explainer.AI_LABEL["en"] in body.decode("utf-8")


def test_sample_letter_by_header(web):
    status, headers, body = web.request(
        "POST", "/api/letters?send=1&store=1", body=b"", headers={"X-Sample": "finanzamt_01.txt"})
    assert status == 200 and headers["content-type"].startswith("text/html")
    assert "Finanzamt Berlin-Mitte" in body.decode("utf-8")

    for bad in ("../config.py", "..%2Fconfig.txt", "fehlt.txt", "finanzamt_01.pdf"):
        status, _, body = web.request("POST", "/api/letters?send=1&store=1", body=b"",
                                      headers={"X-Sample": bad})
        assert status == 404, bad
        assert json.loads(body)["error"] == "Beispielbrief nicht gefunden."
    assert letter_count(web) == 1

    html, page = start_page(web)
    assert ("beispiel", {"value": "finanzamt_01.txt"}) in page.options
    assert '<option value="finanzamt_01.txt">finanzamt_01</option>' in html


def test_sample_with_refused_send_is_checked_first(web):
    status, _, body = web.request("POST", "/api/letters?store=1", body=b"",
                                  headers={"X-Sample": "fehlt.txt"})
    assert status == 400
    assert json.loads(body)["error"] == core.SEND_REQUIRED_MESSAGE


def test_learn_without_store_via_web(web):
    assert post_letter(web, query="send=1&learn=1")[0] == 200
    row = web.lotse.conn.execute("SELECT consent_store, consent_learn FROM letter").fetchone()
    assert (row["consent_store"], row["consent_learn"]) == (0, 0)


def test_correction_form_only_with_learning_consent(web):
    _, _, with_learn = post_letter(web, query="send=1&store=1&learn=1")
    _, _, without = post_letter(web, query="send=1&store=1&learn=0")

    assert 'class="korrektur"' in with_learn.decode("utf-8")
    assert 'class="korrektur"' not in without.decode("utf-8")
    assert "nur mit Einwilligung zum Lernen" in without.decode("utf-8")


def test_correction_route(web):
    count_rows = lambda: web.lotse.conn.execute(  # noqa: E731
        "SELECT COUNT(*) FROM corrections").fetchone()[0]
    post_letter(web, query="send=1&store=1&learn=1")
    lid = letter_id(web)

    status, _, body = correct(web, lid, {"field": "deadline", "value": "15.01.2027"})
    assert status == 200
    assert json.loads(body)["right"] == "2027-01-15" and json.loads(body)["ok"] is True
    assert count_rows() == 1

    assert correct(web, lid, {"field": "deadline", "value": "x"}, lotse_header=False)[0] == 403
    assert correct(web, "zzzz", {"field": "deadline", "value": "x"})[0] == 404
    assert correct(web, "0123456789", {"field": "deadline", "value": "x"})[0] == 404
    assert web.request("POST", f"/api/letters/{lid}/korrektur", body=b"{kaputt",
                       headers={"Content-Type": "application/json"})[0] == 400
    assert count_rows() == 1


def test_correction_route_refuses_without_learning_consent(web):
    post_letter(web, query="send=1&store=1&learn=0")
    status, _, body = correct(web, letter_id(web), {"field": "deadline", "value": "15.01.2027"})

    assert status == 400
    assert json.loads(body)["error"] == core.LEARN_REQUIRED_MESSAGE
    assert web.lotse.conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0


def test_app_js_wires_consent(web):
    status, headers, body = web.request("GET", "/static/app.js")
    js = body.decode("utf-8")

    assert status == 200 and headers["content-type"].startswith("text/javascript")
    assert "X-Lotse" in js and "disabled" in js and "textContent" in js
    html, _ = start_page(web)
    assert '<script src="/static/app.js" defer>' in html


def test_result_fragment_escapes_letter_content(web, letter_file):
    text = "Testamt Skriptprobe Abteilung Escape\nBitte Unterlagen senden.\n"
    gold = {"sender": "<script>alert(1)</script>", "deadline": None, "action": "Unterlagen senden"}
    letter_file(text, gold)

    for query in ("send=1&store=1&learn=1", "send=1"):
        status, headers, body = web.request(
            "POST", f"/api/letters?{query}", body=text.encode("utf-8"), headers=LETTER_FILENAME)
        html = body.decode("utf-8")
        assert status == 200 and headers["content-type"].startswith("text/html"), query
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html, query
        assert "<script>alert" not in html, query


# --- Plan 01-07, Aufgabe 1: Navigation mit drei Reitern und Behördenübersicht -----------------

import re  # noqa: E402


class _Nav(HTMLParser):
    """Collects the links inside <nav aria-label="Hauptnavigation"> with their text."""

    def __init__(self):
        super().__init__()
        self.links, self.navs = [], []
        self._in_nav, self._link = False, None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav":
            self._in_nav = True
            self.navs.append(attrs)
        elif tag == "a" and self._in_nav:
            self._link = {**attrs, "text": ""}
            self.links.append(self._link)

    def handle_data(self, data):
        if self._link is not None:
            self._link["text"] += data

    def handle_endtag(self, tag):
        if tag == "nav":
            self._in_nav = False
        elif tag == "a":
            self._link = None


def nav_of(web, path):
    status, _, body = web.request("GET", path)
    assert status == 200
    parsed = _Nav()
    parsed.feed(body.decode("utf-8"))
    return parsed


def store_letter(web, letter_file, sender, store=True, deadline=None, name="brief.txt",
                 learn=False):
    """Upload one letter over HTTP; the first line is unique per sender (Pitfall 12)."""
    text = f"Amt {sender} Posteingang Probe\nBitte Unterlagen senden.\n"
    letter_file(text, {"sender": sender, "deadline": deadline, "action": "Unterlagen senden"},
                name=name)
    query = f"send=1&store={int(store)}&learn={int(learn)}"
    status, _, body = web.request("POST", f"/api/letters?{query}", body=text.encode("utf-8"),
                                  headers=LETTER_FILENAME)
    assert status == 200
    return body.decode("utf-8")


def test_three_tabs_in_german(web):
    expected = [("/", "Brief hochladen"), ("/uebersicht", "Behördenübersicht"),
                ("/lernen", "Lern-Dashboard")]
    for active, path in enumerate(["/", "/uebersicht"]):
        nav = nav_of(web, path)
        assert [n.get("aria-label") for n in nav.navs] == ["Hauptnavigation"]
        assert [(a["href"], a["text"].strip()) for a in nav.links] == expected
        current = [a["href"] for a in nav.links if a.get("aria-current") == "page"]
        assert current == [expected[active][0]]
        assert [a["href"] for a in nav.links if "aria-current" in a] == current


def test_overview_empty_state(web):
    status, headers, body = web.request("GET", "/uebersicht")
    html = body.decode("utf-8")

    assert status == 200 and headers["content-type"].startswith("text/html")
    assert "Noch keine gespeicherten Briefe." in html
    assert 'href="/"' in html and "<table" not in html


def test_overview_lists_only_stored_letters(web, letter_file):
    store_letter(web, letter_file, "Amt Gespeichert", store=True, deadline="2027-01-15")
    store_letter(web, letter_file, "Amt Geheim", store=False)
    web.lotse.memory.add(source_id="legacy-x", letter_type="other", masked_text="ALTBESTAND-MARKER",
                         field="sender", wrong="a", right="ALTBESTAND-MARKER", origin="legacy")

    html = web.request("GET", "/uebersicht")[2].decode("utf-8")

    assert "Amt Gespeichert" in html and "2027-01-15" in html
    assert "Amt Geheim" not in html
    assert "ALTBESTAND-MARKER" not in html
    assert "Noch keine gespeicherten Briefe." not in html
    for head in ("Datum", "Absender", "Brieftyp", "Frist", "Zu tun", "Korrigiert"):
        assert f"<th>{head}</th>" in html


def test_overview_escapes_letter_content(web, letter_file):
    store_letter(web, letter_file, "<script>alert(1)</script>", store=True)

    html = web.request("GET", "/uebersicht")[2].decode("utf-8")

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)" not in html


def test_core_overview_without_server(lotse, letter_file):
    ids = {}
    for sender, store in (("Amt Eins", True), ("Amt Zwei", True), ("Amt Drei", False)):
        text = f"Amt {sender} Kernprobe Posteingang\nBitte Unterlagen senden.\n"
        path = letter_file(text, {"sender": sender, "deadline": "2027-02-01",
                                  "action": "Unterlagen senden"}, name=f"{sender}.txt")
        ids[sender] = lotse.start_letter(path, send=True, store=store)["id"]

    rows = lotse.overview()

    assert [r["sender"] for r in rows] == ["Amt Zwei", "Amt Eins"]
    assert set(rows[0]) == {"id", "created_at", "letter_type", "sender", "deadline", "action",
                            "corrected"}
    assert rows[0]["deadline"] == "2027-02-01" and rows[0]["corrected"] is False
    assert rows[0]["id"] == ids["Amt Zwei"]
