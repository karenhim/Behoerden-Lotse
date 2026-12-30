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
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
    tables = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"letter", "corrections", "usage", "review_draft", "confirmed_card"} <= tables
    assert conn.execute("SELECT COUNT(*) FROM confirmed_card").fetchone()[0] == 0  # not confirmed yet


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


def test_review_form_needs_storing_not_learning(web):
    _, _, with_learn = post_letter(web, query="send=1&store=1&learn=1")
    _, _, without = post_letter(web, query="send=1&store=1&learn=0")
    _, _, unsaved = post_letter(web, query="send=1&store=0")

    for body in (with_learn, without):  # confirming a card needs no learning consent
        assert 'class="bestaetigung"' in body.decode("utf-8")
        assert 'class="korrektur"' not in body.decode("utf-8")
    assert 'class="bestaetigung"' not in unsaved.decode("utf-8")
    assert "Nicht gespeichert" in unsaved.decode("utf-8")


def make_legacy(web, lid):
    """Turn a letter into old stock: stored before the review existed, so no draft row."""
    web.lotse.conn.execute("DELETE FROM review_draft WHERE letter_id = ?", (lid,))


def test_correction_route(web):
    count_rows = lambda: web.lotse.conn.execute(  # noqa: E731
        "SELECT COUNT(*) FROM corrections").fetchone()[0]
    post_letter(web, query="send=1&store=1&learn=1")
    lid = letter_id(web)
    make_legacy(web, lid)  # the old single correction stays for old stock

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
    make_legacy(web, letter_id(web))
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
                            "corrected", "status", "authority", "application"}
    assert rows[0]["deadline"] == "2027-02-01" and rows[0]["corrected"] is False
    assert rows[0]["status"] == "draft" and rows[0]["application"] is None
    assert rows[0]["id"] == ids["Amt Zwei"]


# --- Plan 01-07, Aufgabe 2: Lern-Dashboard, Baseline v0 und Kalender-Download -----------------

BASELINE_CSP = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'")


def letter_ids_by_sender(web):
    rows = web.lotse.conn.execute("SELECT id, pred_json FROM letter WHERE pred_json IS NOT NULL")
    return {json.loads(r["pred_json"])["sender"]: r["id"] for r in rows}


def test_learn_tab_empty_states(web, monkeypatch, tmp_path):
    import app
    monkeypatch.setattr(app, "BASELINE_PATH", tmp_path / "gibt-es-nicht.html")

    status, headers, body = web.request("GET", "/lernen")
    html = body.decode("utf-8")

    assert status == 200 and headers["content-type"].startswith("text/html")
    nav = _Nav()
    nav.feed(html)
    assert [a["href"] for a in nav.links if a.get("aria-current") == "page"] == ["/lernen"]
    assert "Noch keine Briefe." in html and "Noch keine Korrekturen." in html
    assert "<h2>Baseline v0</h2>" in html and "<iframe" not in html
    assert "python sweep.py" in html and "python viewer.py" in html
    assert web.request("GET", "/baseline")[0] == 404


def test_learn_tab_counts(web, letter_file):
    store_letter(web, letter_file, "Amt Nur Senden", store=False)
    store_letter(web, letter_file, "Amt Speichern", store=True)
    store_letter(web, letter_file, "Amt Lernen", store=True, learn=True)
    ids = letter_ids_by_sender(web)
    web.lotse.correct_letter(ids["Amt Lernen"], "deadline", "15.01.2027")
    for n in (1, 2):
        web.lotse.memory.add(source_id=f"legacy-{n}", letter_type="other", masked_text="Altbrief",
                             field="sender", wrong="a", right="b", origin="legacy")

    html = web.request("GET", "/lernen")[2].decode("utf-8")

    for label in ("Nur senden", "Senden und speichern", "Senden, speichern und lernen"):
        assert re.search(rf"<th scope=\"row\">{label}</th>\s*<td>1</td>", html), label
    assert "Noch keine Briefe." not in html and "Noch keine Korrekturen." not in html
    assert "Frist" in html and "2027-01-15" in html and "vorher" in html and "nachher" in html
    assert "Altbestand (importiert): 2" in html
    assert "Altbrief" not in html and "legacy-1" not in html  # legacy rows only as a number
    assert "Korrekturquote" in html and "bezogen auf Briefe mit Einwilligung zum Lernen" in html


def test_core_dashboard_without_server(lotse, letter_file):
    for sender, store, learn in (("Amt A", False, False), ("Amt B", True, False),
                                 ("Amt C", True, True)):
        text = f"Amt {sender} Kerntafel Posteingang\nBitte Unterlagen senden.\n"
        path = letter_file(text, {"sender": sender, "deadline": None, "action": "Unterlagen senden"},
                           name=f"{sender}.txt")
        result = lotse.start_letter(path, send=True, store=store, learn=learn)
    lotse.correct_letter(result["id"], "sender", "Amt C neu")
    lotse.memory.add(source_id="legacy-1", letter_type="other", masked_text="Altbrief",
                     field="sender", wrong="a", right="b", origin="legacy")

    data = lotse.dashboard()

    assert data["letters"] == 3
    assert data["consent"] == {"nur_senden": 1, "speichern": 1, "speichern_lernen": 1}
    assert [(c["field"], c["right"]) for c in data["user_corrections"]] == [("sender", "Amt C neu")]
    assert data["legacy_corrections"] == 1
    assert data["stats"] == lotse.pilot_stats()


def test_baseline_iframe_sandboxed(web, monkeypatch, tmp_path):
    import app
    import http.client
    page = tmp_path / "index.html"
    page.write_text("<html><script>1</script></html>", encoding="utf-8")
    monkeypatch.setattr(app, "BASELINE_PATH", page)

    html = web.request("GET", "/lernen")[2].decode("utf-8")
    status, headers, body = web.request("GET", "/baseline")

    assert '<iframe src="/baseline" title="Baseline v0" sandbox="allow-scripts"' in html
    assert "Noch keine Auswertung erstellt." not in html
    assert status == 200 and headers["content-type"].startswith("text/html")
    assert headers["content-security-policy"] == BASELINE_CSP
    assert body == page.read_bytes()
    conn = http.client.HTTPConnection("127.0.0.1", web.port, timeout=30)  # no doubled header
    try:
        conn.request("GET", "/baseline")
        resp = conn.getresponse()
        resp.read()
        assert resp.msg.get_all("Content-Security-Policy") == [BASELINE_CSP]
    finally:
        conn.close()


def test_ics_download(web, letter_file):
    """Der alte Link /ics/<id> liefert nichts mehr aus einem KI-Vorschlag (Plan 02-06)."""
    deadline_text = "Amt Kalenderprobe Fristbrief Posteingang\nFrist: 15.01.2027\n"
    gold = {"sender": "Amt Kalender", "deadline": "2027-01-15", "action": "Unterlagen senden"}
    letter_file(deadline_text, gold)
    status, _, body = web.request("POST", "/api/letters?send=1&store=1&learn=0",
                                  body=deadline_text.encode("utf-8"), headers=LETTER_FILENAME)
    stored = body.decode("utf-8")
    lid = letter_ids_by_sender(web)["Amt Kalender"]

    assert web.request("GET", f"/ics/{lid}")[0] == 404  # nur Entwurf mit KI-Datum
    assert "/ics/" not in stored  # before the confirmation the fragment has no calendar link

    unsaved = "Amt Kalenderprobe Ohne Speichern Posteingang\nFrist: 15.01.2027\n"
    letter_file(unsaved, {**gold, "sender": "Amt Ungespeichert"})
    _, _, fragment = web.request("POST", "/api/letters?send=1&store=0", body=unsaved.encode("utf-8"),
                                 headers=LETTER_FILENAME)
    assert "/ics/" not in fragment.decode("utf-8")
    unsaved_id = web.lotse.conn.execute(
        "SELECT id FROM letter WHERE consent_store = 0").fetchone()["id"]
    assert web.request("GET", f"/ics/{unsaved_id}")[0] == 404

    for bad in ("../x", "zzzz", "0123456789", "%2e%2e%2fx", f"{lid}/zzzz", f"{lid}/0123456789",
                f"{lid}/../x", f"{lid}/a/b"):
        assert web.request("GET", f"/ics/{bad}")[0] == 404, bad

    no_deadline = "Amt Kalenderprobe Ohne Frist Posteingang\nBitte melden.\n"
    letter_file(no_deadline, {**gold, "sender": "Amt Ohnefrist", "deadline": None})
    _, _, fragment = web.request("POST", "/api/letters?send=1&store=1",
                                 body=no_deadline.encode("utf-8"), headers=LETTER_FILENAME)
    assert "/ics/" not in fragment.decode("utf-8")
    assert web.request("GET", f"/ics/{letter_ids_by_sender(web)['Amt Ohnefrist']}")[0] == 404


def test_ics_download_per_confirmed_deadline_and_old_link_for_exactly_one(web, tmp_path):
    import test_evidence as ev
    lotse = web.lotse
    lotse.llm = ev.Model(ev.multiple(), ev.MULTIPLE)
    web.request("POST", "/api/letters?send=1&store=1&learn=0", body=ev.MULTIPLE.encode(),
                headers=LETTER_FILENAME)
    letter_id = lotse.conn.execute("SELECT id FROM letter").fetchone()["id"]
    state = lotse.review_state(letter_id)
    deadline_id = lambda card, action: next(t["id"] for t in card["tasks"] if t["action"] == action)  # noqa: E731
    assert web.request("GET", f"/ics/{letter_id}")[0] == 404  # Entwurf
    card = lotse.confirm_letter(letter_id, state["current"], state["version"],
                                draft_id=state["draft_id"])
    task = deadline_id(card, "Formblatt 3")

    status, headers, body = web.request("GET", f"/ics/{letter_id}/{task}")
    assert status == 200 and headers["content-type"] == "text/calendar; charset=utf-8"
    assert headers["content-disposition"] == f'attachment; filename="frist-{letter_id}-{task}.ics"'
    assert "DTSTART;VALUE=DATE:20270429" in body.decode("utf-8")
    second = web.request("GET", f"/ics/{letter_id}/{deadline_id(card, 'Bescheinigung')}")
    assert second[0] == 200 and "DTSTART;VALUE=DATE:20270502" in second[2].decode("utf-8")
    assert web.request("GET", f"/ics/{letter_id}")[0] == 404  # zwei Fristen: mehrdeutig
    assert web.request("GET", f"/ics/{letter_id}/0123456789")[0] == 404
    html = web.request("GET", "/uebersicht")[2].decode("utf-8")
    assert html.count(f'href="/ics/{letter_id}/') >= 2
    assert f'href="/ics/{letter_id}/{task}"' in html


# --- Plan 02-06: Hierarchie, Quellen und gezieltes Hinzufügen ----------------------------------

import re  # noqa: E402
from copy import deepcopy  # noqa: E402

import core  # noqa: E402
import test_evidence as ev  # noqa: E402

STW_LABEL = "BAföG-Amt des studierendenWERKs BERLIN"
UPLOAD_PORTAL = "https://www.bafoeg-berlin.de/BAfoeGOnline/ABAfoeG/UploadPortalView.aspx"


def uebersicht(web):
    status, headers, body = web.request("GET", "/uebersicht")
    assert status == 200 and headers["content-type"].startswith("text/html")
    return body.decode("utf-8")


def section(html, start, end=None):
    """The part of the page between two headings (end None: to the end of the page)."""
    first = html.index(start)
    return html[first:html.index(end, first + len(start))] if end else html[first:]


def test_overview_shows_authority_goal_milestones_and_cards_in_order(web, tmp_path):
    ev.pair(web.lotse, tmp_path, ev.april_first(), ev.april_second())
    html = uebersicht(web)

    order = [STW_LABEL, "BAföG · Sommersemester 2027", "Offene Aufgaben", "Erledigte Nachweise",
             "Meilensteine", "Noch keinem Meilenstein zugeordnet", "Briefkarte"]
    positions = [html.index(text) for text in order]
    assert positions == sorted(positions), order
    assert html.index("Offene Aufgaben") < html.index("Erledigte Nachweise")  # D-01

    open_block = section(html, "Offene Aufgaben", "Erledigte Nachweise")
    assert "<details" not in open_block  # D-02: beide Zitate ohne Aufklappen lesbar
    assert "Einkommenserklärung (Formblatt 3)" in open_block
    assert "29. April 2027" in open_block
    assert "Die Einkommenserklärung (Formblatt 3) liegt uns weiterhin nicht vor." in open_block
    assert ev.DUE in open_block
    assert "Schreiben vom 20. April 2027" in open_block and "Schreiben vom 8. April 2027" in open_block
    assert "Aufgabe" in open_block and "Frist" in open_block
    assert "Bitte beachten Sie dafür die Frist aus unserem Schreiben vom 8. April." in open_block

    done_block = section(html, "Erledigte Nachweise", "Meilensteine")
    assert "Immatrikulationsbescheinigung" in done_block and "ist bei uns eingegangen" in done_block
    assert "Einkommenserklärung" not in done_block  # nur der gemeldete Nachweis ist erledigt


def test_overview_lists_all_eight_released_steps_with_source_and_portal(web, tmp_path):
    ev.pair(web.lotse, tmp_path, ev.april_first(), ev.april_second())
    html = uebersicht(web)
    steps = section(html, "Meilensteine", "Noch keinem Meilenstein zugeordnet")
    data = core.bafoeg_steps()
    assert data["approved"] and [s["id"] for s in data["steps"]] == [f"M{i}" for i in range(1, 9)]
    for step in data["steps"]:
        assert step["title"] in steps and step["verified"]
        assert f'href="{step["url"].replace("&", "&amp;")}"' in steps
        assert step["retrieved_on"] in steps or "22. Dezember 2026" in steps
        assert step["quote"] in steps
    assert steps.count('class="meilenstein"') == 8
    assert f'href="{UPLOAD_PORTAL}"' in steps
    assert "Das Berliner BAföG-Amt verweist auf dieses Portal." in steps
    assert "KI-generiert" not in steps  # die Vorlage ist kuratiert, nicht von der KI


def test_next_step_comes_from_the_released_steps_with_the_upload_portal(web, tmp_path):
    ev.pair(web.lotse, tmp_path, ev.april_first(), ev.april_second())
    html = uebersicht(web)
    block = section(html, "Nächster Schritt", "Erledigte Nachweise")
    assert "Nachweise nachreichen" in block and "Amt-Förderungsnummer" in block
    assert f'href="{UPLOAD_PORTAL}"' in block


def test_unreleased_step_content_never_reaches_the_page(tmp_path, monkeypatch):
    import json
    import shutil
    folder = tmp_path / "bafoeg"
    shutil.copytree(core.BAFOEG_DIR, folder)
    steps = json.loads((folder / "milestones.json").read_text(encoding="utf-8"))
    steps[2]["portal_url"] = "https://evil.example/upload"  # M3 nach der Freigabe verändert
    (folder / "milestones.json").write_text(json.dumps(steps, ensure_ascii=False),
                                            encoding="utf-8")
    data = core.bafoeg_steps(folder)
    m3 = next(s for s in data["steps"] if s["id"] == "M3")
    assert m3["verified"] is False and "portal_url" not in m3 and "description" not in m3
    assert "evil.example" not in json.dumps(data)
    assert all(s["verified"] for s in data["steps"] if s["id"] != "M3")


def test_missing_first_letter_offers_a_targeted_upload_that_keeps_the_application(web, tmp_path):
    _, application = ev.confirm_letter(web.lotse, tmp_path, ev.april_second(), "zweiter.txt")
    html = uebersicht(web)
    block = section(html, "Offene Aufgaben", "Meilensteine")
    assert "Keine Frist gefunden" in block
    assert "Frist noch zu klären" in block
    assert "Bitte beachten Sie dafür die Frist aus unserem Schreiben vom 8. April." in block
    link = re.search(r'<a href="(/\?antrag=[^"]+)"[^>]*>Brief vom 8\. April hinzufügen</a>', block)
    assert link, block
    url = link.group(1).replace("&amp;", "&")
    assert url == f"/?antrag={application}&verweis=2027-04-08"

    status, _, page = web.request("GET", url)
    page = page.decode("utf-8")
    assert status == 200 and f'data-application="{application}"' in page
    assert 'data-reference="2027-04-08"' in page and "BAföG · Sommersemester 2027" in page

    # erfundener oder fremder Kontext wird nicht übernommen
    for bad in ("/?antrag=0123456789&verweis=2027-04-08", "/?antrag=zz&verweis=x"):
        assert "data-application" not in web.request("GET", bad)[2].decode("utf-8"), bad
    invalid_date = web.request("GET", f"/?antrag={application}&verweis=2027-13-45")[2].decode("utf-8")
    assert f'data-application="{application}"' in invalid_date and "data-reference" not in invalid_date

    # der Brief wird mit serverseitig geprüftem Kontext hochgeladen und bestätigt
    text, proposal = ev.april_first()
    web.lotse.llm = ev.Model(proposal, text)
    status, _, fragment = web.request(
        "POST", f"/api/letters?send=1&store=1&learn=0&application={application}"
                "&reference=2027-04-08", body=text.encode(), headers={"X-Filename": "erster.txt"})
    fragment = fragment.decode("utf-8")
    assert status == 200 and "gesucht war das Schreiben vom 8. April 2027" in fragment
    letter_id = web.lotse.conn.execute(
        "SELECT letter_id FROM review_draft ORDER BY created_at DESC, rowid DESC").fetchone()[0]
    state = web.lotse.review_state(letter_id)
    assert state["context"]["application"]["id"] == application
    assert state["current"]["goal"] == {"mode": "existing", "application_id": application}
    web.lotse.confirm_letter(letter_id, deepcopy(state["current"]), state["version"],
                             draft_id=state["draft_id"])

    html = uebersicht(web)
    block = section(html, "Offene Aufgaben", "Erledigte Nachweise")
    assert "Bis 29. April 2027" in block or "29. April 2027" in block
    assert "Frist noch zu klären" not in block  # der gezielt ergänzte Brief bestätigt den Bezug
    assert ev.DUE in block and "liegt uns weiterhin nicht vor" in block

    # ein beliebig hochgeladener, später bestätigter Erstbrief bleibt nur ein Vorschlag
    other_app = web.lotse.conn.execute("SELECT id FROM application").fetchone()[0]
    assert other_app == application


def test_context_upload_with_unknown_application_is_refused(web):
    status, _, body = web.request(
        "POST", "/api/letters?send=1&store=1&application=0123456789&reference=2027-04-08",
        body=ev.LETTER.encode(), headers={"X-Filename": "brief.txt"})
    assert status == 400 and "Antrag" in body.decode("utf-8")
    assert web.lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0


def test_unconfirmed_letters_are_offered_for_review_apart_from_confirmed_cards(web, tmp_path):
    ev.confirm_letter(web.lotse, tmp_path, ev.april_first(), "bestaetigt.txt")
    text, proposal = ev.may_first()
    web.lotse.llm = ev.Model(proposal, text)
    web.request("POST", "/api/letters?send=1&store=1&learn=0", body=text.encode(),
                headers={"X-Filename": "entwurf.txt"})
    html = uebersicht(web)
    drafts = section(html, "Noch nicht bestätigte Briefe")
    assert "Entwurf, nicht abgeschlossen" in drafts
    letter_id = web.lotse.conn.execute(
        "SELECT letter_id FROM review_draft WHERE status = 'open'").fetchone()[0]
    assert f'href="/pruefung/{letter_id}"' in drafts
    assert ev.GOAL in html.split("Noch nicht bestätigte Briefe")[0]
    assert "Lohnabrechnung" not in html.split("Noch nicht bestätigte Briefe")[0]  # nie vermischt

    status, _, page = web.request("GET", f"/pruefung/{letter_id}")
    assert status == 200 and 'class="bestaetigung"' in page.decode("utf-8")
    assert web.request("GET", "/pruefung/0123456789")[0] == 404
    assert web.request("GET", "/pruefung/zz")[0] == 404

    web.lotse.conn.execute("DELETE FROM review_draft WHERE status = 'open'")  # wie Altbestand
    assert "Altbestand, nicht geprüft" in uebersicht(web)


def test_overview_survives_reopening_the_database(web, tmp_path):
    ev.pair(web.lotse, tmp_path, ev.may_first(), ev.may_second())
    before = web.lotse.case_overview()
    reopened = core.Lotse.open(tmp_path / "lotse.db", web.lotse.llm)
    try:
        assert reopened.case_overview() == before
        assert before["authorities"][0]["applications"][0]["status"]["open_with_deadline"]
    finally:
        reopened.close()


# --- Plan 02-09: Altbestand aus dem Browser (CR-01) ---------------------------------------------

from test_bafoeg_e2e import ReviewForm  # noqa: E402

LEGACY_ID = "aaaaaaaaaa"  # der gespeicherte Brief aus conftest.make_legacy_db
LEGACY_GOAL = "Unterlagen beim Amt nachreichen"
# die Zeile, in der post() in app.js das Feld draft_id aus dem Formular bildet
_SENT_DRAFT_ID = re.compile(r"draft_id:\s*form\.dataset\.draftId(\s*\|\|\s*null)?\s*,")


@pytest.fixture
def legacy_web(web, legacy_db, monkeypatch):
    """Der Testserver auf der alten Datenbank (Schema 001, ein Brief ohne Prüfentwurf)."""
    import app
    lotse = core.Lotse.open(legacy_db, None)
    monkeypatch.setitem(app.STATE, "lotse", lotse)
    monkeypatch.setattr(web, "lotse", lotse)
    yield web
    lotse.close()


def browser_draft_id(web, form):
    """Der Wert, den der Browser als draft_id sendet, abgeleitet aus der ausgelieferten app.js.

    JavaScript wird dabei nicht ausgeführt: gelesen wird die Zeile in post(). Mit „|| null“ wird
    ein leeres Attribut zu None, ohne den Zusatz geht der Attributwert unverändert hinaus."""
    status, _, body = web.request("GET", "/static/app.js")
    assert status == 200
    line = _SENT_DRAFT_ID.search(body.decode("utf-8"))
    assert line, "app.js bildet draft_id nicht mehr aus form.dataset.draftId"
    value = form.attrs["data-draft-id"]
    return (value or None) if line.group(1) else value


def send_form(web, form, route, end_values, draft_id=...):
    """Genau das, was post() sendet: draft_id, version und end_values."""
    payload = {"draft_id": browser_draft_id(web, form) if draft_id is ... else draft_id,
               "version": int(form.attrs["data-version"]), "end_values": end_values}
    status, _, body = web.request("POST", f"/api/letters/{form.letter_id}/{route}",
                                  body=json.dumps(payload).encode("utf-8"),
                                  headers={"Content-Type": "application/json"})
    return status, body.decode("utf-8")


def open_review_page(web, lid=LEGACY_ID):
    status, _, page = web.request("GET", f"/pruefung/{lid}")
    assert status == 200
    return ReviewForm(page.decode("utf-8"))


def rows_in(web, table):
    return [tuple(r) for r in web.lotse.conn.execute(f"SELECT * FROM {table} ORDER BY 1")]


def nothing_written(web):
    return {t: len(rows_in(web, t)) for t in ("review_draft", "confirmed_card", "learning_event",
                                              "application")}


NOTHING = {"review_draft": 0, "confirmed_card": 0, "learning_event": 0, "application": 0}


@pytest.mark.parametrize("learn", [1, 0], ids=["mit_lernfreigabe", "ohne_lernfreigabe"])
@pytest.mark.parametrize("review_first", [False, True], ids=["direkt", "nach_aenderung"])
def test_old_letter_is_checked_and_confirmed_with_the_values_of_the_rendered_form(
        legacy_web, review_first, learn):
    web = legacy_web
    web.lotse.conn.execute("UPDATE letter SET consent_learn = ? WHERE id = ?", (learn, LEGACY_ID))
    corrections = rows_in(web, "corrections")
    html = uebersicht(web)
    assert "Altbestand, nicht geprüft" in html and f'href="/pruefung/{LEGACY_ID}"' in html

    form = open_review_page(web)
    assert nothing_written(web) == NOTHING  # das Öffnen bestätigt und speichert nichts
    end_values = form.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL  # der alte Brief nennt kein Ziel
    if review_first:
        status, body = send_form(web, form, "review", {"summary": end_values["summary"]})
        assert status == 200, body
        form.attrs["data-version"] = str(json.loads(body)["version"])  # wie applyArea()

    status, body = send_form(web, form, "confirm", end_values)
    assert status == 200, body
    assert "Bestätigt" in body
    assert len(rows_in(web, "confirmed_card")) == 1
    html = uebersicht(web)
    assert "Briefkarte vom" in html and "Finanzamt Altbestand" in html
    assert "Altbestand, nicht geprüft" not in html

    events = [tuple(r) for r in web.lotse.conn.execute(
        "SELECT checkpoint, event_type FROM learning_event ORDER BY id")]
    expected = [("summary", "corrected"), ("authority", "confirmed_unchanged"),
                ("goal", "confirmed_unchanged")]
    assert events == (expected if learn else [])
    assert rows_in(web, "corrections") == corrections


def test_old_letter_without_goal_names_the_area_and_stores_nothing(legacy_web):
    web = legacy_web
    form = open_review_page(web)
    status, body = send_form(web, form, "confirm", form.end_values())

    assert status == 400, body
    assert json.loads(body).get("area") == "summary", body
    assert nothing_written(web) == NOTHING


@pytest.mark.parametrize("draft_id", ["", "None"], ids=["leer", "text_none"])
@pytest.mark.parametrize("route", ["review", "confirm"])
def test_server_still_refuses_empty_or_textual_draft_ids(legacy_web, route, draft_id):
    web = legacy_web
    form = open_review_page(web)
    end_values = form.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL
    if route == "review":
        end_values = {"summary": end_values["summary"]}
    status, body = send_form(web, form, route, end_values, draft_id=draft_id)

    assert status == 400 and json.loads(body)["error"] == "Ungültige Anfrage."
    assert nothing_written(web) == NOTHING


SECOND_LEGACY_ID = "cccccccccc"


def copy_legacy_letter(web, new_id=SECOND_LEGACY_ID):
    """Ein zweiter Altbestand-Brief: gleiche Zeile wie der erste, nur mit anderer ID."""
    columns = [r["name"] for r in web.lotse.conn.execute("PRAGMA table_info(letter)")]
    values = ", ".join("?" if c == "id" else c for c in columns)
    web.lotse.conn.execute(f"INSERT INTO letter ({', '.join(columns)}) SELECT {values}"
                           " FROM letter WHERE id = ?", (new_id, LEGACY_ID))


def test_name_clash_of_a_second_old_letter_can_be_solved_in_the_returned_form(legacy_web):
    web = legacy_web
    copy_legacy_letter(web)
    first = open_review_page(web)
    end_values = first.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL
    status, body = send_form(web, first, "confirm", end_values)
    assert status == 200, body

    second = open_review_page(web, SECOND_LEGACY_ID)
    end_values = second.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL
    end_values["goal"] = {"mode": "new", "name": second.fields["application_name"]}
    status, body = send_form(web, second, "confirm", end_values)
    assert status == 409, body
    assert len(rows_in(web, "review_draft")) == 1  # die abgelehnte Bestätigung schreibt nichts

    returned = ReviewForm(json.loads(body)["html"])  # wie showFailure(): Formular ersetzen
    [existing] = [o for o in returned.options["application_choice"] if o not in ("", "new")]
    returned.selected["application_choice"] = existing
    status, body = send_form(web, returned, "confirm", returned.end_values())

    assert status == 200, body
    assert [r["application_id"] for r in web.lotse.conn.execute(
        "SELECT application_id FROM confirmed_card")] == [existing, existing]
    assert len(rows_in(web, "application")) == 1


@pytest.mark.parametrize("route", ["review", "confirm"])
def test_version_conflict_of_an_old_letter_returns_a_usable_form(legacy_web, route):
    web = legacy_web
    form = open_review_page(web)
    form.attrs["data-version"] = "2"  # veralteter Stand, es gibt noch keinen Entwurf
    end_values = form.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL
    if route == "review":
        end_values = {"summary": end_values["summary"]}
    status, body = send_form(web, form, route, end_values)
    assert status == 409, body
    assert nothing_written(web) == NOTHING

    returned = ReviewForm(json.loads(body)["html"])
    end_values = returned.end_values()
    end_values["summary"]["goal"] = LEGACY_GOAL
    status, body = send_form(web, returned, "confirm", end_values)
    assert status == 200, body


# --- Plan 02-09: kein Absturz bei unplausiblem Monat (WR-01) ------------------------------------

def test_letter_with_an_impossible_month_is_stored_and_can_be_checked(web, letter_file):
    text = ("Amt Monatsprobe Posteingang\nBitte Unterlagen senden, es gilt die Frist aus"
            " unserem Schreiben vom 8. 13.\n")
    letter_file(text, {"sender": "Amt Monatsprobe", "deadline": None,
                       "action": "Unterlagen senden"})
    status, _, body = web.request("POST", "/api/letters?send=1&store=1", body=text.encode("utf-8"),
                                  headers=LETTER_FILENAME)
    assert status == 200, body.decode("utf-8")
    lid = letter_id(web)
    assert web.request("GET", f"/pruefung/{lid}")[0] == 200
    assert web.request("GET", "/uebersicht")[0] == 200


def test_letter_with_a_dotless_i_month_is_stored_and_can_be_checked(web, letter_file):
    # WR-03: OCR oder eine defekte PDF-Schriftkodierung kann „i“ als U+0131 liefern.
    text = ("Amt Schriftprobe Posteingang\nBitte Unterlagen senden, es gilt die Frist aus"
            " unserem Schreiben vom 8. Apr\u0131l.\n")
    letter_file(text, {"sender": "Amt Schriftprobe", "deadline": None,
                       "action": "Unterlagen senden"})
    status, _, body = web.request("POST", "/api/letters?send=1&store=1", body=text.encode("utf-8"),
                                  headers=LETTER_FILENAME)
    assert status == 200, body.decode("utf-8")
    lid = letter_id(web)
    assert web.request("GET", f"/pruefung/{lid}")[0] == 200
    assert web.request("GET", "/uebersicht")[0] == 200


# --- Plan 02-09: Fehler in GET-Routen (WR-02) ---------------------------------------------------

LETTER_SENTENCE = "Sie muessen 1.234 Euro aus Ihrem Bescheid zurueckzahlen."
SECRET_PATH = "C:/Users/studentin/data/lotse.db"
INTERNALS = ("RuntimeError", LETTER_SENTENCE, SECRET_PATH)


def fail(*args, **kwargs):
    raise RuntimeError(f"{LETTER_SENTENCE} ({SECRET_PATH})")


@pytest.mark.parametrize("path, method", [
    ("/uebersicht", "case_overview"),
    ("/pruefung/0123456789", "review_state"),
    ("/lernen", "dashboard"),
    ("/ics/0123456789", "ics_for"),
    ("/?antrag=0123456789", "application_brief"),
], ids=["uebersicht", "pruefung", "lernen", "ics", "startseite"])
def test_failing_page_answers_in_german_without_internals_and_logs_the_error(
        web, monkeypatch, capfd, path, method):
    monkeypatch.setattr(web.lotse, method, fail)
    status, headers, body = web.request("GET", path)
    html = body.decode("utf-8")

    assert status == 500
    assert headers["content-type"] == "text/html; charset=utf-8"
    assert headers["content-security-policy"] == "default-src 'self'"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert '<html lang="de">' in html and "Das hat nicht geklappt" in html
    assert 'class="fehler" role="alert"' in html and 'href="/uebersicht"' in html
    for internal in INTERNALS + ("Traceback",):
        assert internal not in html, internal
    logged = capfd.readouterr().err
    for internal in INTERNALS + ("Traceback",):
        assert internal in logged, internal

    monkeypatch.undo()
    assert web.request("GET", "/")[0] == 200  # der Server beantwortet die nächste Anfrage


def raw_get(port, path):
    """Alles, was der Server auf dieser Verbindung schickt, bis er sie schließt."""
    request = f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"
    with socket.create_connection(("127.0.0.1", port), timeout=30) as sock:
        sock.sendall(request.encode("ascii"))
        chunks = []
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
    return b"".join(chunks)


def test_error_after_the_answer_started_sends_no_second_answer(web, monkeypatch, capfd):
    import app
    send_page = app.Handler._html

    def send_then_fail(handler, html, status=200):
        send_page(handler, html, status)
        fail()

    monkeypatch.setattr(app.Handler, "_html", send_then_fail)
    data = raw_get(web.port, "/uebersicht")

    assert re.findall(rb"HTTP/1\.[01] (\d{3}) ", data) == [b"200"]
    head, body = data.split(b"\r\n\r\n", 1)
    assert f"Content-Length: {len(body)}".encode("ascii") in head  # erster Inhalt vollständig
    assert body.rstrip().endswith(b"</html>")
    logged = capfd.readouterr().err
    assert "Traceback" in logged and LETTER_SENTENCE in logged
