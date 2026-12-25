"""Einwilligung serverseitig: Matrix, Schema-Regeln, Byte-Test, Korrektur, Atomarität."""
import itertools
import sqlite3

import pytest

import core

GOLD = {"sender": "Bezirksamt Testhausen", "deadline": "2027-01-15",
        "action": "Unterlagen senden"}
SIMPLE = "Bezirksamt Testhausen Abteilung Matrix\nBitte Unterlagen senden. Frist: 15.01.2027\n"
PII = ("Bezirksamt Testhausen Abteilung PII-Probe\n"
       "Herrn Jürgen Müller\n"
       "IBAN DE12 1001 0010 0123 4567 89\n"
       "Steuer-ID: 12 345 678 901\n"
       "E-Mail: max@example.org\n"
       "Bitte Unterlagen senden. Frist: 15.01.2027\n")
PII_RAW = ["Jürgen Müller", "Müller", "DE12 1001", "12 345 678 901", "max@example.org"]
CONTENT_COLUMNS = ["letter_type", "masked_text", "pred_json", "conf_json", "explanation_text",
                   "examples_json"]


def count(lotse, table):
    return lotse.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def db_bytes(lotse):
    """All bytes of lotse.db and lotse.db-wal after a full checkpoint."""
    lotse.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    path = lotse.conn.execute("PRAGMA database_list").fetchone()["file"]
    data = open(path, "rb").read()
    try:
        data += open(path + "-wal", "rb").read()
    except FileNotFoundError:
        pass
    return data


def insert_letter(conn, **override):
    row = {"id": "x1", "created_at": "t", "harness_version": "v0", "consent_send": 1,
           "consent_store": 1, "consent_learn": 0, "consent_at": "t"}
    row.update(override)
    cols = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    conn.execute(f"INSERT INTO letter ({cols}) VALUES ({marks})", list(row.values()))


def stored_letter(lotse, letter_file, learn=True, text=SIMPLE):
    path = letter_file(text, GOLD)
    return lotse.start_letter(path, send=True, store=True, learn=learn)["id"]


# --- Aufgabe 1: Matrix und Schema ---------------------------------------------------------

@pytest.mark.parametrize("send,store,learn", list(itertools.product([0, 1], repeat=3)))
def test_consent_matrix(lotse, letter_file, send, store, learn):
    path = letter_file(SIMPLE, GOLD)
    if not send:
        with pytest.raises(core.ConsentError) as err:
            lotse.start_letter(path, send=bool(send), store=bool(store), learn=bool(learn))
        assert err.value.which == "send"
        assert lotse.llm.calls == []
        assert count(lotse, "letter") == 0 and count(lotse, "corrections") == 0
        return
    result = lotse.start_letter(path, send=True, store=bool(store), learn=bool(learn))
    row = lotse.conn.execute("SELECT * FROM letter").fetchall()
    assert len(row) == 1
    row = row[0]
    assert row["consent_store"] == store
    assert row["consent_learn"] == int(bool(store and learn))
    for column in CONTENT_COLUMNS:
        assert (row[column] is None) == (store == 0), column
    assert result["prediction"]["deadline"] == "2027-01-15"
    assert result["letter_type"] == "finanzamt"
    assert result["explanation"]["text"]


def test_learn_without_store_is_forced_off(lotse, letter_file):
    result = lotse.start_letter(letter_file(SIMPLE, GOLD), send=True, store=False, learn=True)
    row = lotse.conn.execute("SELECT consent_learn FROM letter").fetchone()
    assert row["consent_learn"] == 0
    assert result["consent"]["learn"] is False


def test_unconsented_binary_body_is_rejected_before_tempfile_or_model(web, tmp_path, monkeypatch):
    import tempfile

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(upload_dir))
    status, _, _ = web.request("POST", "/api/letters?learn=1", body=b"unique-private-bytes",
                               headers={"X-Filename": "brief.jpg"})
    assert status == 400
    assert web.lotse.llm.calls == []
    assert list(upload_dir.iterdir()) == []
    assert count(web.lotse, "letter") == 0
    assert b"unique-private-bytes" not in db_bytes(web.lotse)


def test_schema_rejects_learn_without_store(lotse):
    with pytest.raises(sqlite3.IntegrityError):
        insert_letter(lotse.conn, consent_store=0, consent_learn=1)


def test_schema_rejects_text_without_store(lotse):
    with pytest.raises(sqlite3.IntegrityError):
        insert_letter(lotse.conn, consent_store=0, consent_learn=0, masked_text="x")


def test_schema_rejects_letter_without_send(lotse):
    with pytest.raises(sqlite3.IntegrityError):
        insert_letter(lotse.conn, consent_send=0)


def test_missing_consent_defaults_to_refused(lotse, letter_file):
    path = letter_file(SIMPLE, GOLD)
    with pytest.raises(core.ConsentError):
        lotse.start_letter(path)
    assert lotse.llm.calls == []


@pytest.mark.parametrize("store", [True, False])
def test_no_unmasked_text_in_db_bytes(lotse, letter_file, store):
    path = letter_file(PII, GOLD)
    result = lotse.start_letter(path, send=True, store=store, learn=store)
    data = db_bytes(lotse)
    for raw in PII_RAW:
        assert raw.encode("utf-8") not in data, raw
    if store:
        assert "[NAME]" in result["masked_text"] and b"[NAME]" in data
    else:
        assert b"PII-Probe" not in data


def test_photo_bytes_never_stored(lotse, tmp_path, monkeypatch):
    import pipeline
    lotse.llm.gold.append({"id": "custom-foto", "letter_type": "finanzamt", "text": PII,
                           "gold": GOLD})
    monkeypatch.setattr(pipeline, "read_letter", lambda path, llm: PII)
    photo = tmp_path / "brief.png"
    photo.write_bytes(b"\x89PNG\r\n\x1a\n" + b"FOTO-MARKER-7f3a" * 100)
    lotse.start_letter(photo, send=True, store=True, learn=True)
    assert b"FOTO-MARKER-7f3a" not in db_bytes(lotse)


# --- Aufgabe 2: Korrektur nur mit Lern-Einwilligung, atomar ------------------------------------

def corrections(lotse):
    return [dict(r) for r in lotse.conn.execute("SELECT * FROM corrections ORDER BY id")]


def corrected_at(lotse, letter_id):
    return lotse.conn.execute("SELECT corrected_at FROM letter WHERE id = ?",
                              (letter_id,)).fetchone()[0]


def test_correct_without_learn_consent_stores_nothing(lotse, letter_file):
    letter_id = stored_letter(lotse, letter_file, learn=False)
    with pytest.raises(core.ConsentError) as err:
        lotse.correct_letter(letter_id, "deadline", "15.01.2027")
    assert err.value.which == "learn"
    assert err.value.message == core.LEARN_REQUIRED_MESSAGE
    assert count(lotse, "corrections") == 0
    assert corrected_at(lotse, letter_id) is None


def test_correct_with_consent_stores_one_row(lotse, letter_file):
    letter_id = stored_letter(lotse, letter_file)
    out = lotse.correct_letter(letter_id, "deadline", "15.01.2027")
    assert out["right"] == "2027-01-15" and out["saved"] is True
    rows = corrections(lotse)
    assert len(rows) == 1
    assert rows[0]["source_id"] == f"user-{letter_id}"
    assert rows[0]["letter_id"] == letter_id and rows[0]["origin"] == "user"
    assert corrected_at(lotse, letter_id) is not None
    lotse.correct_letter(letter_id, "deadline", "20.02.2027")
    rows = corrections(lotse)
    assert len(rows) == 1 and rows[0]["right"] == "2027-02-20"


def test_correction_value_is_masked(lotse, letter_file):
    letter_id = stored_letter(lotse, letter_file)
    out = lotse.correct_letter(letter_id, "sender",
                               "Herrn Jürgen Müller, IBAN DE12 1001 0010 0123 4567 89")
    stored = corrections(lotse)[0]["right"]
    for value in (out["right"], stored):
        assert "[NAME]" in value and "[IBAN]" in value
        assert "Müller" not in value and "DE12 1001" not in value
    data = db_bytes(lotse)
    for raw in ("Jürgen Müller", "Müller", "DE12 1001"):
        assert raw.encode("utf-8") not in data, raw
    assert lotse.correct_letter(letter_id, "deadline", "15.01.2027")["right"] == "2027-01-15"


def test_correct_unknown_letter_raises_not_found(lotse):
    with pytest.raises(core.NotFound):
        lotse.correct_letter("gibtsnicht", "deadline", "15.01.2027")


def test_correct_rejects_unknown_field(lotse, letter_file):
    letter_id = stored_letter(lotse, letter_file)
    with pytest.raises(core.CoreError):
        lotse.correct_letter(letter_id, "iban", "x")
    assert count(lotse, "corrections") == 0


def test_failed_save_is_rolled_back(lotse, letter_file):
    letter_id = stored_letter(lotse, letter_file)
    lotse.conn.execute("CREATE TEMP TRIGGER boom BEFORE UPDATE ON letter "
                       "BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.Error):
        lotse.correct_letter(letter_id, "deadline", "15.01.2027")
    assert count(lotse, "corrections") == 0
    assert corrected_at(lotse, letter_id) is None
    assert lotse.conn.in_transaction is False


def test_failed_letter_save_is_rolled_back(lotse, letter_file):
    path = letter_file(SIMPLE, GOLD)
    # (a) Fehler beim letter-INSERT: nichts bleibt, die Verbindung bleibt nutzbar
    lotse.conn.execute("CREATE TEMP TRIGGER boom_letter AFTER INSERT ON letter "
                       "BEGIN SELECT RAISE(ABORT, 'boom'); END")
    with pytest.raises(sqlite3.Error):
        lotse.start_letter(path, send=True, store=True, learn=True)
    assert count(lotse, "letter") == 0 and count(lotse, "corrections") == 0
    assert lotse.conn.in_transaction is False
    lotse.conn.execute("DROP TRIGGER boom_letter")
    lotse.start_letter(path, send=True, store=True, learn=True)
    assert count(lotse, "letter") == 1

    # (b) Modellaufruf bricht nach der Extraktion ab: keine Briefzeile
    base = type(lotse.llm)

    class Boom(base):
        def __call__(self, *, purpose="", **kw):
            if purpose == "explainer":
                raise RuntimeError("kein Modell")
            return super().__call__(purpose=purpose, **kw)

    lotse.llm = Boom(lotse.llm.gold)
    with pytest.raises(RuntimeError):
        lotse.start_letter(path, send=True, store=True, learn=True)
    assert count(lotse, "letter") == 1  # nur die Zeile aus (a), keine neue
    assert lotse.conn.in_transaction is False


def test_correct_cli_uses_stored_consent(lotse, letter_file, tmp_path, capsys):
    import correct
    db_path = str(tmp_path / "lotse.db")
    with_learn = stored_letter(lotse, letter_file, learn=True)
    correct.main([with_learn, "--field", "deadline", "--value", "2027-01-15", "--db", db_path])
    assert "Gespeichert" in capsys.readouterr().out
    assert count(lotse, "corrections") == 1

    no_learn = stored_letter(lotse, letter_file, learn=False)
    with pytest.raises(SystemExit) as exit_info:
        correct.main([no_learn, "--field", "deadline", "--value", "2027-01-15", "--db", db_path])
    assert exit_info.value.code == 1
    assert core.LEARN_REQUIRED_MESSAGE in capsys.readouterr().out
    assert count(lotse, "corrections") == 1


# --- Lernereignisse: Einwilligungsmatrix der gemeinsamen Bestätigung (02-07) -----------------------

@pytest.mark.parametrize("send,store,learn", list(itertools.product([1], [0, 1], [0, 1])))
def test_learning_events_follow_the_stored_consent_matrix(lotse, tmp_path, send, store, learn):
    from copy import deepcopy

    import test_evidence as ev
    lotse.llm = ev.Model(ev.evidence())
    path = tmp_path / "brief.txt"
    path.write_text(ev.LETTER, encoding="utf-8")
    result = lotse.start_letter(path, send=bool(send), store=bool(store), learn=bool(learn))
    if not store:  # nothing stored, nothing to confirm, nothing to learn
        with pytest.raises(core.ConsentError):
            lotse.confirm_letter(result["id"], {}, 1)
        assert count(lotse, "learning_event") == 0 and count(lotse, "confirmed_card") == 0
        return
    state = lotse.review_state(result["id"])
    values = deepcopy(state["current"])
    values["summary"]["tasks"][0]["action"] = "per Post senden"
    lotse.confirm_letter(result["id"], values, state["version"])
    assert count(lotse, "confirmed_card") == 1
    assert count(lotse, "learning_event") == (3 if learn else 0)
    assert count(lotse, "corrections") == 0  # the old memory is never written by the confirmation
    kinds = {r[0]: r[1] for r in lotse.conn.execute("SELECT checkpoint, event_type FROM learning_event")}
    assert kinds == ({"summary": "corrected", "authority": "confirmed_unchanged",
                      "goal": "confirmed_unchanged"} if learn else {})
