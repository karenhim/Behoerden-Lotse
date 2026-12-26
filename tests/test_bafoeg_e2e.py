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
