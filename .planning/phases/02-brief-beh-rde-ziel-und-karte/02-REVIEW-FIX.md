---
phase: 02-brief-beh-rde-ziel-und-karte
fixed_at: 2026-12-30T10:28:28Z
review_path: C:/Users/karen/.vscode/BriefBuddy/.planning/phases/02-brief-beh-rde-ziel-und-karte/02-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 2: Code Review Fix Report

**Fixed at:** 2026-12-30T10:28:28Z
**Source review:** C:/Users/karen/.vscode/BriefBuddy/.planning/phases/02-brief-beh-rde-ziel-und-karte/02-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 1
- Fixed: 1
- Skipped: 0

Im Umfang lag nur WR-03 (`critical_warning`). CR-01, WR-01 und WR-02 sind laut Review bereits behoben. Die Hinweise IN-01 bis IN-08 liegen außerhalb des Umfangs und bleiben offen.

## Fixed Issues

### WR-03: `find_references` wirft `ValueError` bei Monatsnamen mit „ı“ oder „İ“

**Files modified:** `evidence.py`, `tests/test_evidence.py`, `tests/test_web.py`
**Commit:** 0c9b187 (Test), c96a2ff (Korrektur)
**Applied fix:** `find_references` unterscheidet Zahl und Monatsname am abschließenden Punkt. Ein unbekannter Name ergibt 0 und wird von der vorhandenen Bereichsprüfung verworfen, so wie Monat 13. Es wird nichts geraten oder umgedeutet. Der Vorschlag aus dem Review wurde inhaltlich übernommen.

**Nachweise:**
- Rot (Stand 0c9b187): 3 fehlgeschlagen, 8 bestanden. Beide Einheitentests mit `ValueError: invalid literal for int()`, der Upload antwortete mit 500. Damit ist auch die im Review nur abgeleitete Wirkung über HTTP belegt.
- Grün (Stand c96a2ff): dieselbe Auswahl 11 bestanden. `tests/test_evidence.py tests/test_web.py` vollständig: 101 bestanden (vorher 98).
- Gültige Bezüge: alle zwölf Monatsnamen, „Maerz“, Großschreibung sowie 1. bis 12. (auch 01. bis 09.) werden weiter erkannt.

## Verifikation

Alle Testläufe fanden im isolierten Worktree unter `.claude/worktrees/` statt, mit der `.venv` des Hauptcheckouts und dem `evidence.py` des Worktrees. Danach wurde `spike/mcp-demo` per Fast-Forward auf c96a2ff gebracht und der Worktree entfernt. Im Hauptcheckout lief `python -m pytest -q -p no:cacheprovider tests/test_evidence.py tests/test_web.py` erneut: 101 bestanden, `data/lotse.db` und `runs/runs.jsonl` unverändert. Die volle Suite lief hier nicht.

---

_Fixed: 2026-12-30T10:28:28Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
