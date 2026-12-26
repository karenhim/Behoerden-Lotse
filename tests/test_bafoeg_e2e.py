"""Plan 02-08: Offline-Einstieg und Durchlauf der beiden BAföG-Briefpaare über echtes HTTP.

Alle Tests laufen ohne API-Schlüssel und mit gesperrtem externen Netz (`tests/netguard.py`);
erlaubt ist nur Loopback. Die App startet über denselben Pfad wie `python app.py --offline`
(`app.configure`) und antwortet mit den gespeicherten Antworten aus `demo/bafoeg`.
Die Replays belegen einen reproduzierbaren Ablauf. Die Trefferqualität eines echten Modells
messen sie nicht.
"""
import hashlib
import io
import json
import socket
import sys
from pathlib import Path

import pytest

from conftest import OfflineApp
from netguard import NetworkBlocked

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "testfaelle" / "bafoeg"
DEMO = ROOT / "demo" / "bafoeg"
RESPONSES = DEMO / "responses.json"

# registrierte Demobriefe -> Quelle im Teamfall (nur zum Vergleich der Kopien)
DEMO_LETTERS = {
    "fall-1-brief-1.txt": CASES / "01-nachforderung" / "01-brief.txt",
    "fall-1-brief-2.txt": CASES / "01-nachforderung" / "02-brief.txt",
    "fall-2-brief-1.txt": CASES / "02-nachforderung" / "01-brief.txt",
    "fall-2-brief-2.txt": CASES / "02-nachforderung" / "02-brief.txt",
}
# Was nur dieser Brief enthält (Betreff und Briefdatum); die Köpfe der vier Briefe sind gleich.
OWN_MARK = {
    "fall-1-brief-1.txt": ("Betreff: Zwei Unterlagen zu Ihrem Förderungsantrag", "8. April 2027"),
    "fall-1-brief-2.txt": ("Betreff: Rückmeldung zu Ihren Unterlagen", "20. April 2027"),
    "fall-2-brief-1.txt": ("Betreff: Fehlende Unterlagen zu Ihrem Förderungsantrag", "3. Mai 2027"),
    "fall-2-brief-2.txt": ("Betreff: Eingang einer Unterlage", "14. Mai 2027"),
}
MISSING_HINT = "Offline"


def post_sample(client, name, query="send=1&store=1&learn=1"):
    return client.request("POST", f"/api/letters?{query}", body=b"", headers={"X-Sample": name})


def post_file(client, data, name, query="send=1&store=1&learn=1"):
    return client.request("POST", f"/api/letters?{query}", body=data,
                          headers={"X-Filename": name})


def photo(text="Anderer Brief"):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (400, 120), "white")
    ImageDraw.Draw(image).multiline_text((8, 8), text, fill="black")
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    return buf.getvalue()


# --- Netzsperre ----------------------------------------------------------------------------

def test_guard_refuses_external_targets_and_lets_loopback_through(net_guard):
    with pytest.raises(NetworkBlocked):
        socket.create_connection(("203.0.113.7", 443), timeout=1)
    with pytest.raises(NetworkBlocked):
        socket.create_connection(("api.anthropic.com", 443), timeout=1)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    try:
        socket.create_connection(("127.0.0.1", listener.getsockname()[1]), timeout=2).close()
    finally:
        listener.close()
    assert net_guard.blocked == ["203.0.113.7:443", "api.anthropic.com:443"]
    assert any(item.startswith("127.0.0.1:") for item in net_guard.allowed)


def test_guard_covers_the_thread_that_serves_the_running_app(offline_app, net_guard, monkeypatch):
    import core

    def reach_out(self, *args, **kwargs):
        socket.create_connection(("203.0.113.9", 443), timeout=1)

    monkeypatch.setattr(core.Lotse, "start_letter", reach_out)
    status, _, body = post_sample(offline_app.client, "fall-1-brief-1.txt")
    assert status == 500 and "gesperrt" in json.loads(body)["error"]
    assert net_guard.blocked == ["203.0.113.9:443"]


# --- Start ohne Zugangsdaten, nur registrierte Demodateien --------------------------------

def test_offline_start_uses_the_replay_adapter_and_never_the_online_one(tmp_path, net_guard,
                                                                        monkeypatch):
    import app
    import llm
    import offline_replay

    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)

    def online_adapter(*args, **kwargs):
        raise AssertionError("Der Offline-Start darf den Online-Adapter nicht erzeugen.")

    monkeypatch.setattr(llm.LLM, "__init__", online_adapter)
    monkeypatch.setitem(sys.modules, "anthropic", None)  # import anthropic would fail
    started = OfflineApp(tmp_path / "start.db")
    try:
        assert isinstance(app.STATE["lotse"].llm, offline_replay.ReplayLLM)
        assert app.STATE["offline"] is True
        status, _, body = started.client.request("GET", "/")
        assert status == 200 and b"Brief hochladen" in body
    finally:
        started.stop()
    assert net_guard.blocked == []


def test_upload_page_offers_only_registered_demo_letters(offline_app):
    status, _, body = offline_app.client.request("GET", "/")
    page = body.decode()
    assert status == 200
    offered = sorted(__import__("re").findall(r'<option value="([^"]+\.txt)"', page))
    assert offered == sorted(DEMO_LETTERS)
    assert "finanzamt_01" not in page


def test_demo_copies_equal_the_team_letters_and_each_has_a_stored_answer():
    registry = json.loads(RESPONSES.read_text(encoding="utf-8"))
    assert registry["version"] == 1
    from privacy import mask

    for name, source in DEMO_LETTERS.items():
        copy = DEMO / "briefe" / name
        assert copy.read_bytes() == source.read_bytes(), name
        entry = next(e for e in registry["letters"] if e["file"] == name)
        masked = mask(copy.read_text(encoding="utf-8"))
        assert entry["text_sha256"] == hashlib.sha256(masked.encode("utf-8")).hexdigest()
        assert set(entry["explanation"]) == {"de", "en"}
        assert entry["extraction"]["evidence"]["tasks"], name
    assert len(registry["letters"]) == len(DEMO_LETTERS)


def test_registry_refuses_two_answers_for_the_same_complete_text(tmp_path):
    import offline_replay

    registry = json.loads(RESPONSES.read_text(encoding="utf-8"))
    registry["letters"].append(dict(registry["letters"][0], file="doppelt.txt"))
    broken = tmp_path / "responses.json"
    broken.write_text(json.dumps(registry), encoding="utf-8")
    with pytest.raises(ValueError, match="doppelt|mehrfach"):
        offline_replay.ReplayLLM(broken)


@pytest.mark.parametrize("name", sorted(DEMO_LETTERS))
def test_identical_letter_heads_do_not_collide(offline_app, name):
    heads = {DEMO_LETTERS[n].read_text(encoding="utf-8")[:40] for n in DEMO_LETTERS}
    assert len(heads) == 1  # Voraussetzung: alle vier Briefe beginnen gleich

    status, _, body = post_sample(offline_app.client, name)
    html = body.decode()
    assert status == 200, html
    own_subject, own_date = OWN_MARK[name]
    assert own_subject in html and own_date in html
    # die gespeicherte Antwort gehört zu diesem Brief: ihr Zitat steht in der Karte
    assert f"<blockquote>{own_subject}</blockquote>" in html
    assert f"<blockquote>Datum: {own_date}</blockquote>" in html
    for other, (subject, _) in OWN_MARK.items():
        if other != name:
            assert subject not in html, f"{name} zeigt die Antwort von {other}"
    assert "KI-generiert – bitte Original prüfen" in html


# --- Unbekanntes bleibt unbeantwortet, nie online -----------------------------------------

@pytest.mark.parametrize("kind", ["text", "changed-demo", "photo"])
def test_unknown_upload_names_the_missing_offline_answer_and_stores_nothing(
        offline_app, net_guard, monkeypatch, kind):
    import llm

    def online_call(self, *args, **kwargs):
        raise AssertionError("Kein Online-Fallback erlaubt.")

    monkeypatch.setattr(llm.LLM, "__call__", online_call)
    monkeypatch.setitem(sys.modules, "anthropic", None)
    client = offline_app.client
    if kind == "text":
        status, _, body = post_file(client, "Anderer Brief vom Amt.\nBitte melden.".encode(), "x.txt")
    elif kind == "changed-demo":  # ein Zeichen mehr als der registrierte Brief
        text = DEMO_LETTERS["fall-1-brief-1.txt"].read_text(encoding="utf-8") + "Nachtrag.\n"
        status, _, body = post_file(client, text.encode(), "x.txt")
    else:
        status, _, body = post_file(client, photo(), "x.jpg")
    message = json.loads(body)["error"]
    assert status == 400, message
    assert MISSING_HINT in message and "Demonstrationsbriefe" in message
    assert client.lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0
    assert net_guard.blocked == []


def test_binary_transcription_is_found_by_its_fixture_id_and_only_by_it(tmp_path, net_guard):
    import ocr
    import offline_replay

    known, other = photo("Foto eines Briefs"), photo("Ein anderes Foto")
    sample = tmp_path / "bekannt.jpg"
    sample.write_bytes(known)
    key = offline_replay.block_key(ocr._image_block(sample))
    registry = json.loads(RESPONSES.read_text(encoding="utf-8"))
    transcript = DEMO_LETTERS["fall-1-brief-1.txt"].read_text(encoding="utf-8")
    registry["ocr"] = [{"fixture_id": "foto-fall-1-brief-1", "block_sha256": key,
                        "transcript": transcript}]
    responses = tmp_path / "responses.json"
    responses.write_text(json.dumps(registry), encoding="utf-8")

    started = OfflineApp(tmp_path / "foto.db", responses=responses)
    try:
        status, _, body = post_file(started.client, known, "brief.jpg")
        assert status == 200, body
        assert "Betreff: Zwei Unterlagen zu Ihrem Förderungsantrag" in body.decode()
        status, _, body = post_file(started.client, other, "brief.jpg")
        assert status == 400 and MISSING_HINT in json.loads(body)["error"]
    finally:
        started.stop()
    assert net_guard.blocked == []


# =============================================================================================
# Aufgabe 2: beide Briefpaare über die normale Oberfläche bis zur wiedergefundenen Karte
# =============================================================================================
# Die Tests ersetzen den Browser durch HTTP-Anfragen, die Seiten parsen und wie `web/static/app.js`
# nur sichtbare Formularwerte, Entwurfs-ID und Version zurücksenden. DOM-Verhalten (Fokus,
# Sperren, Klicks) deckt das nicht ab; es steht in der SUMMARY als manuelle Prüfung.

import html as htmllib
import os
import re
import subprocess
import time
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

from conftest import WebClient

CONSENT = "send=1&store=1&learn=1"
CASE = {
    "april": dict(
        first="fall-1-brief-1.txt", second="fall-1-brief-2.txt",
        action="Einkommenserklärung (Formblatt 3)", due="29. April 2027", due_iso="20270429",
        due_task="die Einkommenserklärung eines Elternteils (Formblatt 3)",
        action_quote="Die Einkommenserklärung (Formblatt 3) liegt uns weiterhin nicht vor.",
        due_quote="Bitte reichen Sie beide Unterlagen bis zum 29. April 2027 ein.",
        first_date="8. April 2027", second_date="20. April 2027",
        receipt="Immatrikulationsbescheinigung", receipt_quote="ist bei uns eingegangen",
        missing_label="8. April", missing_iso="2027-04-08"),
    "may": dict(
        first="fall-2-brief-1.txt", second="fall-2-brief-2.txt",
        action="Lohnabrechnung für März 2027", due="24. Mai 2027", due_iso="20270524",
        due_task="eine Kopie Ihrer Lohnabrechnung für März 2027",
        action_quote="Die Lohnabrechnung für März 2027 fehlt uns noch.",
        due_quote="Bitte reichen Sie beide Nachweise bis zum 24. Mai 2027 ein.",
        first_date="3. Mai 2027", second_date="14. Mai 2027",
        receipt="Mitgliedsbescheinigung", receipt_quote="ist eingegangen",
        missing_label="3. Mai", missing_iso="2027-05-03"),
}


class ReviewForm(HTMLParser):
    """The values the browser would collect from the rendered confirmation form (collect())."""

    def __init__(self, page):
        super().__init__(convert_charrefs=True)
        self.attrs, self.fields, self.tasks = None, {}, []
        self.selected, self.options = {}, {}
        self._select = None
        self.feed(page)
        if self.attrs is None:
            raise AssertionError("Kein Bestätigungsformular auf der Seite")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "form" and "bestaetigung" in classes:
            self.attrs = a
        if self.attrs is None:
            return
        if tag == "div" and "aufgabe" in classes:
            self.tasks.append({"ref": int(a["data-ref"])})
        elif tag == "input":
            name, value = a.get("name"), a.get("value") or ""
            if name in ("action", "deadline", "deadline_quote"):
                self.tasks[-1][name] = value
            else:
                self.fields[name] = value
        elif tag == "select":
            self._select = a["name"]
            self.options[self._select] = []
            self.selected[self._select] = None
        elif tag == "option" and self._select:
            self.options[self._select].append(a["value"])
            if "selected" in a:
                self.selected[self._select] = a["value"]

    def handle_endtag(self, tag):
        if tag == "select" and self._select:
            if self.selected[self._select] is None:
                self.selected[self._select] = self.options[self._select][0]
            self._select = None

    @property
    def letter_id(self):
        return self.attrs["data-letter-id"]

    def end_values(self):
        choice = self.selected["application_choice"]
        goal = ({"mode": "new", "name": self.fields["application_name"]} if choice == "new"
                else {"mode": "choose"} if choice == "" else
                {"mode": "existing", "application_id": choice})
        return {"summary": {"sender": self.fields["sender"], "goal": self.fields["goal_text"],
                            "tasks": [{"ref": t["ref"], "action": t["action"],
                                       "deadline": t.get("deadline") or None,
                                       "deadline_quote": (t.get("deadline_quote") or "").strip()
                                       or None} for t in self.tasks]},
                "authority": {"id": self.selected["authority_id"],
                              "name": self.fields["authority"]},
                "goal": goal}


class Session:
    """One student at the screen: upload, check, change one area, confirm."""

    def __init__(self, client):
        self.client = client

    def upload(self, name, query=CONSENT, as_file=True):
        if as_file:  # file content with X-Filename, as the file chooser sends it
            status, _, body = post_file(self.client, DEMO_LETTERS[name].read_bytes(), name, query)
        else:        # the example-letter option of the upload page
            status, _, body = post_sample(self.client, name, query)
        assert status == 200, body
        return body.decode()

    def post_json(self, path, payload):
        return self.client.request("POST", path, body=json.dumps(payload).encode(),
                                   headers={"Content-Type": "application/json"})

    def change_area(self, form, area, value):
        """Like `Ändern` + `Änderung übernehmen`: only this area goes to the server."""
        status, _, body = self.post_json(
            f"/api/letters/{form.letter_id}/review",
            {"draft_id": form.attrs["data-draft-id"], "version": int(form.attrs["data-version"]),
             "end_values": {area: value}})
        assert status == 200, body
        form.attrs["data-version"] = str(json.loads(body)["version"])

    def confirm(self, form, end_values=None):
        status, headers, body = self.post_json(
            f"/api/letters/{form.letter_id}/confirm",
            {"draft_id": form.attrs["data-draft-id"], "version": int(form.attrs["data-version"]),
             "end_values": end_values or form.end_values()})
        assert status == 200, body
        assert headers["content-type"].startswith("text/html")
        return body.decode()

    def review_and_confirm(self, name, *, query=CONSENT, join_existing=True, edit=None,
                           as_file=True):
        """Upload, join an existing application of the authority if one is offered, confirm."""
        page = self.upload(name, query, as_file)
        form = ReviewForm(page)
        offered = [v for v in form.options["application_choice"] if v not in ("", "new")]
        if join_existing and offered and form.selected["application_choice"] in ("", "new"):
            form.selected["application_choice"] = offered[0]  # the student picks it in the list
        if edit:
            edit(form)
        return page, self.confirm(form), form

    def overview(self):
        status, _, body = self.client.request("GET", "/uebersicht")
        assert status == 200
        return htmllib.unescape(body.decode())


def case_text(page):
    return re.sub(r"\s+", " ", page)


def assert_pair_overview(page, case):
    """The open task, its deadline and both dated quotes are on the page itself, not behind a click."""
    text = case_text(page)
    assert f"<strong>Aufgabe:</strong> {case['action']}" in text
    assert f"<strong>Frist:</strong> bis {case['due']}" in text
    assert (f"Beleg Aufgabe (Schreiben vom {case['second_date']}): "
            f"<q>{case['action_quote']}</q>") in text
    assert (f"Beleg Frist (Schreiben vom {case['first_date']}): "
            f"<q>{case['due_quote']}</q>") in text
    assert "Fristbezug im späteren Schreiben" in text
    done = text.split("Erledigte Nachweise", 1)[1].split("<h4>", 1)[0]
    assert case["receipt"] in done and case["receipt_quote"] in done and "Eingang bestätigt" in done
    assert case["action"] not in done  # die offene Aufgabe gilt nicht als erledigt
    assert "KI-Anteile" in page and "KI-generiert – bitte Original prüfen" in page


def calendar_link(page, case):
    links = re.findall(r'href="(/ics/[0-9a-f]{10}/[0-9a-f]{10})"', page)
    assert links, "Kein Kalenderlink in der Übersicht"
    return links[0]


def assert_calendar(client, link, case):
    status, headers, body = client.request("GET", link)
    ics = body.decode()
    assert status == 200 and headers["content-type"].startswith("text/calendar")
    assert f"DTSTART;VALUE=DATE:{case['due_iso']}" in ics
    assert f"SUMMARY:Frist: {case['due_task']}" in ics
    assert case["due_quote"] in ics  # Belegstelle aus dem Erstbrief in der Beschreibung


@pytest.mark.parametrize("case_name", ["april", "may"])
def test_pair_reaches_confirmed_card_overview_and_calendar(offline_app, net_guard, case_name):
    case, student = CASE[case_name], Session(offline_app.client)

    page, confirmed, _ = student.review_and_confirm(case["first"])
    assert "KI-generiert – bitte Original prüfen" in page and case["due_quote"] in htmllib.unescape(page)
    assert "Noch nicht bestätigt" in page
    assert '<h2 tabindex="-1">Bestätigt</h2>' in confirmed
    before = student.overview()  # nach der ersten Bestätigung: Frist des Erstbriefs ist belegt
    assert f"bis {case['due']}" in before

    page, confirmed, _ = student.review_and_confirm(case["second"])
    assert case["action_quote"] in htmllib.unescape(page)
    overview = student.overview()
    assert_pair_overview(overview, case)
    assert_calendar(offline_app.client, calendar_link(overview, case), case)

    # amtlicher Hinweis: Quelle mit Abrufdatum und Portal des nächsten Schritts, nur freigegebener Inhalt
    steps = json.loads((ROOT / "resources" / "bafoeg" / "milestones.json").read_text("utf-8"))
    excerpts = json.loads((ROOT / "resources" / "bafoeg" / "source_excerpts.json").read_text("utf-8"))
    nachweise = next(s for s in steps if s["id"] == "M3")
    assert "Nächster Schritt" in overview and nachweise["portal_url"] in overview
    assert "abgerufen am" in overview
    assert net_guard.blocked == []


def test_draft_is_no_card_and_has_no_calendar_before_the_deliberate_confirmation(offline_app):
    student = Session(offline_app.client)
    student.upload(CASE["april"]["first"])
    page = student.overview()
    assert "Noch nicht bestätigte Briefe" in page and "Nicht bestätigt" in page
    assert "/ics/" not in page and "<h3>" not in page  # kein Antrag, keine Karte


@pytest.mark.parametrize("learn", [True, False])
def test_deliberate_correction_shows_final_value_first_and_keeps_the_original(offline_app, learn):
    case, student = CASE["april"], Session(offline_app.client)
    query = CONSENT if learn else "send=1&store=1"
    student.review_and_confirm(case["first"], query=query)
    corrected = "Einkommenserklärung eines Elternteils (Formblatt 3)"

    def correct_the_task(form):
        form.tasks[0]["action"] = corrected
        student.change_area(form, "summary", form.end_values()["summary"])

    page, confirmed, form = student.review_and_confirm(case["second"], query=query,
                                                       edit=correct_the_task)
    text = htmllib.unescape(confirmed)
    assert corrected in text and "Von dir geändert" in text
    details = text.split('<details class="original">', 1)[1]
    assert case["action"] in details and corrected not in details.split("</details>")[0]
    assert text.index("Von dir geändert") < text.index('<details class="original">')

    overview = student.overview()
    assert f"<strong>Aufgabe:</strong> {corrected}" in case_text(overview)
    assert f"<strong>Aufgabe:</strong> {case['action']}<" not in case_text(overview)
    assert f"bis {case['due']}" in overview  # Frist und Belege bleiben
    conn = offline_app.client.lotse.conn
    kinds = [r[0] for r in conn.execute(
        "SELECT event_type FROM learning_event WHERE letter_id = ? ORDER BY id", (form.letter_id,))]
    if learn:
        assert len(kinds) == 3 and "corrected" in kinds
    else:
        assert kinds == []  # ohne Lernfreigabe kein Lernereignis, die Karte besteht trotzdem
    assert conn.execute("SELECT COUNT(*) FROM confirmed_card").fetchone()[0] == 2


def test_missing_first_letter_is_added_with_the_visible_action_and_survives_a_restart(
        offline_app):
    case, student = CASE["april"], Session(offline_app.client)
    student.review_and_confirm(case["second"])
    page = student.overview()
    assert "Keine Frist gefunden" in page and "/ics/" not in page
    assert "Frist aus unserem Schreiben vom 8. April" in page  # Verweiszitat
    link = re.search(r'<a href="(/\?antrag=[0-9a-f]{10}&verweis=2027-04-08)">'
                     r"Brief vom 8\. April hinzufügen</a>", page)
    assert link, "Der Link zum gezielten Hinzufügen fehlt"

    status, _, body = offline_app.client.request("GET", link.group(1))
    target = body.decode()
    query = parse_qs(urlsplit(link.group(1)).query)
    assert status == 200 and f'data-application="{query["antrag"][0]}"' in target
    assert "gesucht ist das Schreiben vom 8. April 2027" in target

    # was app.js beim Absenden aus data-application und data-reference macht
    extra = f"{CONSENT}&application={query['antrag'][0]}&reference={query['verweis'][0]}"
    page = student.upload(case["first"], extra)
    form = ReviewForm(page)
    assert form.selected["application_choice"] == query["antrag"][0]  # vorgewählt
    assert "gesucht war das Schreiben vom 8. April 2027" in htmllib.unescape(page)
    student.confirm(form)

    overview = student.overview()
    assert_pair_overview(overview, case)
    assert "Frist noch zu klären" not in overview
    link_ics = calendar_link(overview, case)
    assert_calendar(offline_app.client, link_ics, case)

    student = Session(offline_app.restart())
    assert student.overview() == overview
    assert_calendar(offline_app.client, link_ics, case)


@pytest.mark.parametrize("case_name", ["april", "may"])
def test_restart_with_the_same_database_keeps_task_deadline_quotes_and_sources(
        offline_app, case_name):
    case, student = CASE[case_name], Session(offline_app.client)
    student.review_and_confirm(case["first"])
    student.review_and_confirm(case["second"])
    before = student.overview()

    again = Session(offline_app.restart())
    after = again.overview()
    assert after == before
    assert_pair_overview(after, case)
    assert_calendar(offline_app.client, calendar_link(after, case), case)

    # die Quellen der acht Schritte sind lokal lesbar: Zitat, URL und Abrufdatum
    steps = json.loads((ROOT / "resources" / "bafoeg" / "milestones.json").read_text("utf-8"))
    excerpts = json.loads((ROOT / "resources" / "bafoeg" / "source_excerpts.json").read_text("utf-8"))
    assert len(steps) == 8
    for step in steps:
        source = excerpts[step["source_id"]]
        assert step["quote"] in source["excerpt"]
        assert step["quote"] in after and source["url"] in after
        assert "abgerufen am" in after


# --- echter Prozess: Start ohne Zugang, Netzsperre im Prozess, Neustart --------------------

def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class AppProcess:
    """`app.py --offline` as its own process; stopped by exactly the handle that started it."""

    def __init__(self, tmp_path, db, folder=ROOT, tag="1"):
        self.port = free_port()
        self.log = tmp_path / f"netguard-{tag}.log"
        self.out = (tmp_path / f"app-{tag}.out").open("wb")
        env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
        env["LOTSE_NETGUARD_LOG"] = str(self.log)
        runner = folder / "tests" / "offline_runner.py"
        self.proc = subprocess.Popen(
            [sys.executable, str(runner), "--offline", "--no-open", "--port", str(self.port),
             "--db", str(db)], cwd=folder, env=env, stdout=self.out, stderr=subprocess.STDOUT)
        self.client = WebClient(self.port, None)
        deadline = time.time() + 40
        while True:
            try:
                if self.client.request("GET", "/")[0] == 200:
                    break
            except OSError:
                pass
            assert self.proc.poll() is None, "Prozess vorzeitig beendet"
            assert time.time() < deadline, "App startet nicht"
            time.sleep(0.2)

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.out.close()

    def blocked_attempts(self):
        return self.log.read_text("utf-8").split() if self.log.exists() else []


def test_real_process_without_credentials_keeps_the_confirmed_card_after_a_hard_restart(
        tmp_path):
    case, db = CASE["may"], tmp_path / "prozess.db"
    first = AppProcess(tmp_path, db, tag="start")
    try:
        student = Session(first.client)
        student.review_and_confirm(case["first"])
        student.review_and_confirm(case["second"])
        assert_pair_overview(student.overview(), case)
        assert first.blocked_attempts() == []  # ein regulärer Durchlauf braucht kein Netz
    finally:
        first.stop()

    second = AppProcess(tmp_path, db, tag="neustart")
    try:
        after = Session(second.client).overview()
        assert_pair_overview(after, case)
        assert_calendar(second.client, calendar_link(after, case), case)
        assert second.blocked_attempts() == []
    finally:
        second.stop()


def test_a_fresh_checkout_with_a_new_database_has_every_file_it_needs(tmp_path):
    clone = tmp_path / "checkout"
    done = subprocess.run(["git", "clone", "-q", str(ROOT), str(clone)], capture_output=True,
                          text=True)
    assert done.returncode == 0, done.stderr
    for needed in ("offline_replay.py", "demo/bafoeg/responses.json", "tests/offline_runner.py",
                   "resources/bafoeg/review.json", "gold/bafoeg/split.json"):
        assert (clone / needed).is_file(), f"nicht versioniert: {needed}"
    assert not (clone / "data").exists()

    started = AppProcess(tmp_path, tmp_path / "neu.db", folder=clone, tag="clone")
    try:
        student = Session(started.client)
        page = student.upload("fall-1-brief-1.txt", as_file=False)
        assert "Betreff: Zwei Unterlagen zu Ihrem Förderungsantrag" in page
        assert started.blocked_attempts() == []
    finally:
        started.stop()


def test_the_process_runner_blocks_an_intended_external_attempt_before_the_app_starts(tmp_path):
    log = tmp_path / "probe.log"
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC_")}
    env.update(LOTSE_NETGUARD_LOG=str(log), LOTSE_NETGUARD_PROBE="203.0.113.5:80")
    done = subprocess.run([sys.executable, str(ROOT / "tests" / "offline_runner.py")], cwd=ROOT,
                          env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stdout + done.stderr
    assert log.read_text("utf-8").split() == ["203.0.113.5:80"]


def test_readme_explains_the_offline_walkthrough_without_naming_the_expected_answers():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "app.py --offline" in readme and "demo/bafoeg/briefe" in readme
    assert "fall-1-brief-1.txt" in readme and "fall-2-brief-2.txt" in readme
    assert "Trefferqualität" in readme  # Replays belegen den Ablauf, nicht ein echtes Modell
    offline = readme.split("--offline", 2)[-1].split("\n---", 1)[0]
    assert "gold/samples" not in offline and "Goldset" not in offline
    for solution in ("29. April 2027", "24. Mai 2027", "Formblatt 3", "Lohnabrechnung",
                     "Immatrikulationsbescheinigung", "Mitgliedsbescheinigung"):
        assert solution not in readme, f"Die README nennt die Sollantwort: {solution}"
