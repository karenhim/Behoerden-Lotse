import hashlib
import json
import unicodedata
from pathlib import Path

import pytest

from privacy import mask


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "gold" / "bafoeg"
DEVELOPMENT = {"DEMO-27-A", "DEMO-27-B", "BE-C", "BE-D"}
HOLDOUT = {"BE-E", "BE-F"}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def fingerprint(text):
    return digest(" ".join(unicodedata.normalize("NFC", text).split()))


def records():
    assert (DATA / "letters.jsonl").is_file(), "Eingefrorener Berliner Bestand fehlt"
    return [json.loads(line) for line in (DATA / "letters.jsonl").read_text("utf-8").splitlines()]


def manifest():
    return json.loads((DATA / "split.json").read_text("utf-8"))


def check_freeze(rows, split):
    assert split["version"] == 1
    entries = {item["id"]: item for item in split["letters"]}
    assert 8 <= len(entries) == len(split["letters"]) == len(rows) <= 12
    assert set(entries) == {row["id"] for row in rows}
    assert {row["case_id"] for row in rows} == DEVELOPMENT | HOLDOUT
    assert len({fingerprint(row["text"]) for row in rows}) == len(rows)
    for row in rows:
        entry = entries[row["id"]]
        assert row["case_id"] == entry["case_id"]
        expected = "holdout" if row["case_id"] in HOLDOUT else "development"
        assert entry["subset"] == expected
        assert row["text"] == mask(row["text"])
        assert digest(row["text"]) == entry["text_sha256"]
        assert fingerprint(row["text"]) == entry["fingerprint"]
        label = json.dumps(row["gold"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        assert digest(label) == entry["label_sha256"]
        gold = row["gold"]
        for field in ("letter_type", "date", "authority", "goal"):
            assert gold[field]
        for task in gold["tasks"]:
            assert task["action"] and task["quote"] and task["quote"] in row["text"]
        if gold["deadline"]:
            assert gold["deadline"]["quote"] in row["text"]
            assert gold["deadline"]["date"]
    assert any(not row["gold"]["tasks"] and row["gold"]["deadline"] is None for row in rows)


def test_frozen_corpus(isolated):
    rows = records()
    check_freeze(rows, manifest())
    for path in (ROOT / "testfaelle" / "bafoeg").glob("*/*-brief.txt"):
        public = path.read_text("utf-8").strip()
        assert any(row["text"] == public and row["case_id"] in DEVELOPMENT for row in rows)


@pytest.mark.parametrize("change", ["duplicate", "text", "label", "subset"])
def test_freeze_detects_changes(change, isolated):
    rows, split = records(), manifest()
    if change == "duplicate":
        rows[1]["id"] = rows[0]["id"]
    elif change == "text":
        rows[0]["text"] += " Zusatz."
    elif change == "label":
        rows[0]["gold"]["goal"] = "Geändert"
    else:
        split["letters"][0]["subset"] = "holdout"
    with pytest.raises(AssertionError):
        check_freeze(rows, split)


def test_upload_identity_uses_only_complete_text_and_manifest(isolated, monkeypatch):
    from importlib.util import find_spec

    assert find_spec("bafoeg_holdout"), "Produktfilter für reservierte Uploads fehlt"
    import bafoeg_holdout

    rows = {r["id"]: r["text"] for r in records()}
    renamed = isolated / "neuer-upload-447.txt"
    renamed.write_text(unicodedata.normalize("NFD", rows["E1"]).replace(" ", "\t"), "utf-8")
    uploaded_text = renamed.read_text("utf-8")
    read_text = Path.read_text

    def only_manifest(path, *args, **kwargs):
        assert path == DATA / "split.json", f"Unerwartete Datenquelle: {path}"
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", only_manifest)
    assert bafoeg_holdout.is_holdout(uploaded_text)
    assert bafoeg_holdout.is_holdout(rows["E1-T"])
    assert rows["D1"][:40] == rows["E1"][:40]
    assert not bafoeg_holdout.is_holdout(rows["D1"])
    assert not bafoeg_holdout.is_holdout(rows["E1"] + " Weitere Unterlage.")


# --- Plan 02-07, Aufgabe 1: reservierte Briefe an allen Lernzugängen ausschließen -----------------

import sqlite3
import subprocess
from copy import deepcopy

import seed_memory
from memory import Memory

GOLD = {"sender": "Amt für Ausbildungsförderung", "deadline": "2027-04-29",
        "action": "Formblatt 3 senden"}
FREEZE_COMMIT = "eeda78d"


def texts():
    return {row["id"]: row["text"] for row in records()}


def stored_text(lotse, letter_file, text, learn=True):
    path = letter_file(text, GOLD)
    return lotse.start_letter(path, send=True, store=True, learn=learn)["id"]


def rows_of(lotse, table):
    return lotse.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def confirm_values(lotse, letter_id):
    state = lotse.review_state(letter_id)
    values = deepcopy(state["current"])
    values["summary"]["goal"] = "BAföG-Förderung erhalten"  # the stub model gives no goal
    return values, state["version"]


def test_freeze_commit_and_manifest_come_before_any_learning_writer():
    git = ["git", "-C", str(ROOT)]
    try:
        verified = subprocess.run(git + ["rev-parse", "--verify", f"{FREEZE_COMMIT}^{{commit}}"],
                                  capture_output=True, text=True)
    except OSError:
        pytest.skip("git nicht verfügbar")
    assert verified.returncode == 0, "Freeze-Commit nicht in der Historie lesbar"
    ancestor = subprocess.run(git + ["merge-base", "--is-ancestor", FREEZE_COMMIT, "HEAD"])
    assert ancestor.returncode == 0
    for name in ("split.json", "letters.jsonl"):  # the frozen files are byte-identical to the freeze
        frozen = subprocess.run(git + ["show", f"{FREEZE_COMMIT}:gold/bafoeg/{name}"],
                                capture_output=True)
        assert frozen.returncode == 0
        assert frozen.stdout.replace(b"\r\n", b"\n") == \
            (DATA / name).read_bytes().replace(b"\r\n", b"\n"), name


@pytest.mark.parametrize("which", ["E1", "E1-T"])
def test_reserved_upload_under_a_fresh_id_leaves_no_learning_signal(lotse, letter_file, which):
    text = texts()[which]
    letter_id = stored_text(lotse, letter_file, text)
    assert lotse.conn.execute("SELECT consent_learn FROM letter").fetchone()[0] == 1
    result = lotse.correct_letter(letter_id, "deadline", "2027-04-29")  # the old single path
    assert result["saved"] is False
    assert rows_of(lotse, "corrections") == 0
    assert lotse.conn.execute("SELECT corrected_at FROM letter").fetchone()[0] is None
    values, version = confirm_values(lotse, letter_id)
    lotse.confirm_letter(letter_id, values, version)  # the card itself is still possible
    assert rows_of(lotse, "confirmed_card") == 1
    assert rows_of(lotse, "learning_event") == 0 and rows_of(lotse, "corrections") == 0
    assert lotse.memory.search(text, k=5) == []


def test_memory_add_refuses_reserved_text_but_accepts_a_development_letter(lotse):
    rows = texts()
    kept = lotse.memory.add(source_id="a", letter_type="other", masked_text=rows["E1"],
                            field="deadline", wrong=None, right="2027-04-29")
    assert kept is False and rows_of(lotse, "corrections") == 0
    assert rows["D1"][:40] == rows["E1"][:40]  # same beginning, different letter
    kept = lotse.memory.add(source_id="b", letter_type="other", masked_text=rows["D1"],
                            field="deadline", wrong=None, right="2027-04-29")
    assert kept is True and rows_of(lotse, "corrections") == 1
    assert [hit["source_id"] for hit in lotse.memory.search(rows["D1"], k=5)] == ["b"]


def test_development_letter_with_consent_stays_usable_for_learning(lotse, letter_file):
    text = texts()["D1"]
    letter_id = stored_text(lotse, letter_file, text)
    assert lotse.correct_letter(letter_id, "deadline", "2027-04-29")["saved"] is True
    assert rows_of(lotse, "corrections") == 1
    assert lotse.memory.search(text, k=5)


def test_search_and_listing_hide_reserved_rows_that_are_already_stored(lotse):
    rows = texts()
    now = "2026-12-25T10:00:00"
    for source, text in (("old-reserved", rows["E1"]), ("old-dev", rows["D1"])):
        lotse.conn.execute(  # old stock: written before the filter existed
            "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
            " created_at, origin) VALUES (?, 'other', ?, 'deadline', NULL, '2027-04-29', ?, 'legacy')",
            (source, text, now))
    assert rows_of(lotse, "corrections") == 2  # the stored rows stay untouched
    for query in (rows["E1"], rows["E1-T"], rows["D1"]):
        assert [hit["source_id"] for hit in lotse.memory.search(query, k=5)] == ["old-dev"]
    assert [c["source_id"] for c in lotse.memory.all()] == ["old-dev"]


def test_seed_takes_over_no_reserved_letter(tmp_path, monkeypatch):
    rows = texts()
    gold = tmp_path / "mini.jsonl"
    gold.write_text("\n".join(json.dumps({"id": key, "letter_type": "other", "text": rows[key],
                                          "gold": {"sender": "x", "deadline": None, "action": "y"}})
                              for key in ("E1", "D1")) + "\n", encoding="utf-8")
    monkeypatch.setattr(seed_memory, "load_traces", lambda tag: [])
    monkeypatch.setattr(seed_memory, "mistakes", lambda traces: [
        {"id": key, "letter_type": "other", "field": "deadline", "predicted": None,
         "gold": "2027-04-29", "reason": "fehlt"} for key in ("E1", "D1")])
    memory = Memory(tmp_path / "lotse.db")
    try:
        assert seed_memory.seed("v0", memory, gold_path=gold) == 1
        assert [r["source_id"] for r in memory.all()] == ["D1"]
        assert memory.count() == 1
    finally:
        memory.close()


@pytest.mark.parametrize("dry_run", [True, False])
def test_legacy_import_skips_reserved_rows(lotse, tmp_path, dry_run):
    rows = texts()
    source = tmp_path / "alt" / "memory.db"
    source.parent.mkdir()
    conn = sqlite3.connect(source)
    conn.execute("CREATE TABLE corrections (id INTEGER PRIMARY KEY AUTOINCREMENT, source_id TEXT,"
                 " letter_type TEXT, masked_text TEXT NOT NULL, field TEXT NOT NULL, wrong TEXT,"
                 " right TEXT, created_at TEXT NOT NULL)")
    conn.executemany(
        "INSERT INTO corrections (source_id, letter_type, masked_text, field, wrong, right,"
        " created_at) VALUES (?, 'other', ?, 'deadline', NULL, '2027-04-29', '2026-12-01T10:00:00')",
        [("alt-reserved", rows["E1-T"]), ("alt-dev", rows["D1"])])
    conn.commit()
    conn.close()
    result = lotse.import_legacy(source, dry_run=dry_run)
    assert result == {"read": 2, "inserted": 1, "skipped": 1, "dry_run": dry_run}
    assert rows_of(lotse, "corrections") == (0 if dry_run else 1)
    if not dry_run:
        assert lotse.import_legacy(source) == {"read": 2, "inserted": 0, "skipped": 2,
                                               "dry_run": False}
        assert [c["source_id"] for c in lotse.memory.all()] == ["alt-dev"]


def test_correct_cli_reports_that_a_reserved_letter_is_not_learned(lotse, letter_file, tmp_path,
                                                                    capsys):
    import core
    import correct
    letter_id = stored_text(lotse, letter_file, texts()["E1"])
    with pytest.raises(SystemExit) as exit_info:
        correct.main([letter_id, "--field", "deadline", "--value", "2027-04-29",
                      "--db", str(tmp_path / "lotse.db")])
    assert exit_info.value.code == 1
    out = capsys.readouterr().out
    assert core.RESERVED_MESSAGE in out and "Gespeichert" not in out
    assert rows_of(lotse, "corrections") == 0


def test_reserved_letter_gets_a_card_but_no_learning_event(lotse, letter_file):
    letter_id = stored_text(lotse, letter_file, texts()["E1"])
    values, version = confirm_values(lotse, letter_id)
    values["summary"]["tasks"][0]["action"] = "Formblatt 3 per Post senden"  # even a correction
    lotse.confirm_letter(letter_id, values, version)
    assert rows_of(lotse, "confirmed_card") == 1
    assert rows_of(lotse, "learning_event") == 0 and rows_of(lotse, "corrections") == 0


def test_development_letter_with_the_same_beginning_still_yields_three_events(lotse, letter_file):
    rows = texts()
    assert rows["D1"][:40] == rows["E1"][:40]
    reserved = stored_text(lotse, letter_file, rows["E1"])
    values, version = confirm_values(lotse, reserved)
    lotse.confirm_letter(reserved, values, version)
    development = stored_text(lotse, letter_file, rows["D1"])
    values, version = confirm_values(lotse, development)
    values["goal"] = {"mode": "new", "name": "Zweiter Antrag"}  # the first letter took the default name
    lotse.confirm_letter(development, values, version)
    per_letter = lotse.conn.execute("SELECT letter_id, COUNT(*) FROM learning_event"
                                    " GROUP BY letter_id").fetchall()
    assert [tuple(r) for r in per_letter] == [(development, 3)]


# --- Plan 02-08: der Offline-Demopfad liest weder Goldlabels noch Musterlösungen -------------------

FORBIDDEN_IN_DEMO_PATH = ("conftest", "load_gold", "import sweep", "from sweep", "musterloesung",
                          "testfaelle", "letters.jsonl")


@pytest.mark.parametrize("name", ["app.py", "offline_replay.py"])
def test_offline_demo_path_does_not_name_test_code_gold_labels_or_solutions(name):
    source = (ROOT / name).read_text(encoding="utf-8")
    for token in FORBIDDEN_IN_DEMO_PATH:
        assert token not in source, f"{name} nennt {token}"
    if name == "offline_replay.py":
        assert "gold" not in source.lower()


def test_offline_session_reads_neither_gold_texts_nor_test_cases_nor_the_hold_out(
        offline_app, monkeypatch):
    import builtins
    import io

    opened = []
    real_open = io.open

    def recording_open(file, *args, **kwargs):
        if isinstance(file, (str, bytes, Path)):
            opened.append(Path(file if not isinstance(file, bytes) else file.decode()).resolve())
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(io, "open", recording_open)
    monkeypatch.setattr(builtins, "open", recording_open)
    client = offline_app.client
    names = ["fall-1-brief-1.txt", "fall-1-brief-2.txt", "fall-2-brief-1.txt", "fall-2-brief-2.txt"]
    for name in names:
        status, _, body = client.request("POST", "/api/letters?send=1&store=1&learn=1", body=b"",
                                         headers={"X-Sample": name})
        assert status == 200, body
    client.request("GET", "/uebersicht")
    client.request("GET", "/")

    assert opened, "Die Aufzeichnung hat nichts erfasst"
    under = lambda path, folder: ROOT / folder in path.parents or path == ROOT / folder  # noqa: E731
    assert not [p for p in opened if under(p, "testfaelle")]
    assert not [p for p in opened if under(p, "tests")]
    gold = [p for p in opened if under(p, "gold")]
    assert set(gold) <= {(DATA / "split.json").resolve()}, gold  # nur das Manifest, nie Texte
    assert (ROOT / "demo" / "bafoeg" / "briefe" / "fall-1-brief-1.txt").resolve() in set(opened)
