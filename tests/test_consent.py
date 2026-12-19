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
