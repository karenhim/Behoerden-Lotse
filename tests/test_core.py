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


def test_ics_for_stored_letter(lotse, letter_file):
    path = letter_file(FRIST, GOLD)
    stored = lotse.start_letter(path, send=True, store=True)["id"]
    ics = lotse.ics_for(stored)
    assert "DTSTART;VALUE=DATE:20270115" in ics and "SUMMARY:Frist" in ics

    unstored = lotse.start_letter(path, send=True, store=False)["id"]
    assert lotse.ics_for(unstored) is None

    no_deadline = letter_file("Bezirksamt Testhausen Abteilung Ohne\nNur zur Information.\n",
                              {**GOLD, "deadline": None}, name="ohne.txt")
    assert lotse.ics_for(lotse.start_letter(no_deadline, send=True, store=True)["id"]) is None
    with pytest.raises(core.NotFound):
        lotse.ics_for("gibtsnicht")
