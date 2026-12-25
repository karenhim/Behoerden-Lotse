"""Der Kern ohne Dateischreibpfade: keine Ergebnisdateien, CLI, Kennzahl, Kalender bei Abruf."""
import hashlib
from pathlib import Path

import pytest

import config
import core
import pipeline
from sweep import GOLD_PATH, load_gold

ROOT = Path(__file__).resolve().parent.parent
FRIST = "Bezirksamt Testhausen Abteilung Kern\nBitte Unterlagen senden. Frist: 15.01.2027\n"
GOLD = {"sender": "Bezirksamt Testhausen", "deadline": "2027-01-15",
        "action": "Unterlagen senden"}


def snapshot(path):
    path = Path(path)
    return sorted(p.name for p in path.iterdir()) if path.exists() else None


def gold_hash():
    return hashlib.sha256(GOLD_PATH.read_bytes()).hexdigest()


def test_no_result_files_written(lotse, letter_file, tmp_path):
    path = letter_file(FRIST, GOLD)
    results, ics_dir = config.DATA_DIR / "results", config.DATA_DIR / "ics"
    before = (snapshot(results), snapshot(ics_dir), gold_hash())

    lotse.start_letter(path, send=True, store=True, learn=True)
    lotse.start_letter(path, send=True, store=False)
    with pytest.raises(core.ConsentError):
        lotse.start_letter(path)

    allowed = {"brief.txt", "lotse.db", "lotse.db-wal", "lotse.db-shm"}
    assert set(snapshot(tmp_path)) <= allowed
    assert (snapshot(results), snapshot(ics_dir), gold_hash()) == before


def test_file_paths_removed():
    assert not hasattr(pipeline, "process")
    for name in ("pipeline.py", "analysis.py", "correct.py", "app.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "RESULTS_DIR" not in text and "ICS_DIR" not in text, name


def test_pipeline_cli_requires_send(lotse, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pipeline, "LLM", lambda: type(lotse.llm)(load_gold()))
    sample = str(ROOT / "gold" / "samples" / "finanzamt_01.txt")
    db_path = str(tmp_path / "lotse.db")

    with pytest.raises(SystemExit) as exit_info:
        pipeline.main([sample, "--db", db_path])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert core.SEND_REQUIRED_MESSAGE in captured.out + captured.err
    assert lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0

    pipeline.main([sample, "--db", db_path, "--send", "--store"])
    assert "Absender" in capsys.readouterr().out
    assert lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 1


def test_pilot_stats_from_db(lotse, letter_file):
    import analysis
    path = letter_file(FRIST, GOLD)
    kept = lotse.start_letter(path, send=True, store=True, learn=True)["id"]
    lotse.start_letter(path, send=True, store=False)
    lotse.correct_letter(kept, "deadline", "15.01.2027")

    stats = lotse.pilot_stats()
    assert stats["results"] == 2 and stats["learn_consented"] == 1
    assert stats["corrected"] == 1 and stats["correction_rate"] == 1.0
    assert stats["eur_per_letter"] > 0 and stats["seconds_per_letter"] >= 0
    assert analysis.pilot_stats(lotse.conn) == stats
    source = (ROOT / "analysis.py").read_text(encoding="utf-8")
    assert "FROM letter" not in source and "import sqlite3" not in source


def test_ics_for_needs_a_confirmed_evidenced_deadline(lotse, letter_file):
    """Plan 02-06: der alte Vorschlagsexport ist weg. Entwurf, ungespeichert, ohne Frist und
    unbelegtes Datum liefern keine Datei."""
    path = letter_file(FRIST, GOLD)
    stored = lotse.start_letter(path, send=True, store=True)["id"]
    assert lotse.ics_for(stored) is None  # nur ein Entwurf mit KI-Datum
    state = lotse.review_state(stored)
    values = state["current"]
    values["summary"]["goal"] = "Unterlagen einreichen"  # das Modell ohne Karte belegt kein Ziel
    lotse.confirm_letter(stored, values, state["version"], draft_id=state["draft_id"])
    assert lotse.ics_for(stored) is None  # Modell ohne Belegstelle: das Datum ist nicht belegt

    unstored = lotse.start_letter(path, send=True, store=False)["id"]
    assert lotse.ics_for(unstored) is None

    no_deadline = letter_file("Bezirksamt Testhausen Abteilung Ohne\nNur zur Information.\n",
                              {**GOLD, "deadline": None}, name="ohne.txt")
    assert lotse.ics_for(lotse.start_letter(no_deadline, send=True, store=True)["id"]) is None
    with pytest.raises(core.NotFound):
        lotse.ics_for("gibtsnicht")


def _confirmed_pair_of_deadlines(lotse, tmp_path, edit=None):
    import test_evidence as ev
    lotse.llm = ev.Model(ev.multiple(), ev.MULTIPLE)
    path = tmp_path / "zwei.txt"
    path.write_text(ev.MULTIPLE, encoding="utf-8")
    letter_id = lotse.start_letter(path, send=True, store=True)["id"]
    state = lotse.review_state(letter_id)
    values = state["current"]
    if edit:
        edit(values)
    card = lotse.confirm_letter(letter_id, values, state["version"], draft_id=state["draft_id"])
    return letter_id, {t["action"]: t["id"] for t in card["tasks"]}


def test_every_evidenced_confirmed_deadline_has_its_own_calendar_file(lotse, tmp_path):
    letter_id, tasks = _confirmed_pair_of_deadlines(lotse, tmp_path)
    first = lotse.ics_for(letter_id, tasks["Formblatt 3"])
    second = lotse.ics_for(letter_id, tasks["Bescheinigung"])
    assert "DTSTART;VALUE=DATE:20270429" in first and "SUMMARY:Frist: Formblatt 3" in first
    assert "DTSTART;VALUE=DATE:20270502" in second and "SUMMARY:Frist: Bescheinigung" in second
    assert "Bescheinigung" not in first.split("DESCRIPTION", 1)[0]
    assert "Bitte prüfen Sie die Unterlagen." not in first  # keine KI-Erklärung in der Datei
    assert lotse.ics_for(letter_id) is None  # zwei Fristen: der alte Link ist mehrdeutig
    assert lotse.ics_for(letter_id, "0123456789") is None  # fremde Frist-ID


def test_calendar_file_uses_the_corrected_final_values_and_the_evidence(lotse, tmp_path):
    import test_evidence as ev

    def edit(values):
        task = values["summary"]["tasks"][0]
        task["action"] = "Formblatt 3 nachreichen"
        task["deadline"] = "2027-05-02"
        task["deadline_quote"] = ev.MULTIPLE.splitlines()[4]

    letter_id, tasks = _confirmed_pair_of_deadlines(lotse, tmp_path, edit)
    ics = lotse.ics_for(letter_id, tasks["Formblatt 3 nachreichen"])
    assert "DTSTART;VALUE=DATE:20270502" in ics and "20270429" not in ics  # nicht das KI-Datum
    assert "SUMMARY:Frist: Formblatt 3 nachreichen" in ics
    assert "Bitte Bescheinigung bis zum 2. Mai 2027 senden." in ics  # Belegstelle im Text


def test_unevidenced_or_foreign_deadline_has_no_export_and_single_one_works_by_old_link(
        lotse, tmp_path):
    import test_evidence as ev

    def untie(values):  # nur eine Frist bleibt belegt
        values["summary"]["tasks"][1]["deadline"] = None

    letter_id, tasks = _confirmed_pair_of_deadlines(lotse, tmp_path, untie)
    assert "DTSTART;VALUE=DATE:20270429" in lotse.ics_for(letter_id)  # genau eine bestätigte Frist
    other_id, other_tasks = ev_other(lotse, tmp_path)
    assert lotse.ics_for(letter_id, other_tasks["Formblatt 3"]) is None  # Frist eines anderen Briefs
    assert lotse.ics_for(other_id, tasks["Formblatt 3"]) is None


def ev_other(lotse, tmp_path):
    import test_evidence as ev
    text, proposal = ev.april_first()
    lotse.llm = ev.Model(proposal, text)
    path = tmp_path / "anderer.txt"
    path.write_text(text, encoding="utf-8")
    letter_id = lotse.start_letter(path, send=True, store=True)["id"]
    state = lotse.review_state(letter_id)
    values = state["current"]
    values["goal"] = {"mode": "new", "name": "Anderer Antrag"}
    card = lotse.confirm_letter(letter_id, values, state["version"], draft_id=state["draft_id"])
    return letter_id, {t["action"]: t["id"] for t in card["tasks"]} | {"Formblatt 3": card["tasks"][1]["id"]}
