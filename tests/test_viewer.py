"""Tests for the German baseline page built by viewer.py (D-08, D-11, D-14)."""
import json

import viewer

RUN = {"ts": "2026-12-08T11:11:32", "tag": "v0", "version": "v0", "use_memory": True,
       "n_rules": 0, "note": "baseline v0", "n": 12,
       "accuracy": {"sender": 0.75, "deadline": 1.0, "action": 0.417}, "overall": 0.722,
       "deadline_miss_rate": 0.0, "tokens_per_letter": 1397, "eur_per_letter": 0.000171}


def test_viewer_page_is_german(tmp_path, monkeypatch):
    monkeypatch.setattr(viewer, "RUNS_PATH", tmp_path / "keine-laeufe.jsonl")
    monkeypatch.setattr(viewer, "RULES_DIR", tmp_path / "keine-regeln")
    out = viewer.build(out=tmp_path / "i.html")
    html = out.read_text(encoding="utf-8")
    assert '<html lang="de">' in html
    assert "Behörden-Lotse" in html
    assert "Auswertung" in html
    assert "Alle Läufe" in html
    assert "Field accuracy" not in html
    assert "All runs" not in html


def test_viewer_escapes_script_end_in_data(tmp_path, monkeypatch):
    runs = tmp_path / "runs.jsonl"
    evil = {**RUN, "note": "</script><script>alert(1)</script>"}
    runs.write_text(json.dumps(evil) + "\n", encoding="utf-8")
    monkeypatch.setattr(viewer, "RUNS_PATH", runs)
    monkeypatch.setattr(viewer, "RULES_DIR", tmp_path / "keine-regeln")
    html = viewer.build(out=tmp_path / "i.html").read_text(encoding="utf-8")
    assert "<\\/script><script>alert(1)<\\/script>" in html
    assert "</script><script>alert(1)</script>" not in html
