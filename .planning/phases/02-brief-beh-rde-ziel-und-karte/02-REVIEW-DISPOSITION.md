---
phase: 02
review: 02-REVIEW.md
titles: json
findings:
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "Prüfung von Altbestand-Briefen im Browser nicht abschließbar (Entwurfs-ID „None“)"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`find_references` stürzt bei Monat 13 ab und liefert bei Monat 0 ein falsches Label"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "`do_GET` fängt keine Ausnahmen, der Browser bekommt eine leere Antwort"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "`find_references` wirft `ValueError` bei Monatsnamen mit „ı“ oder „İ“"
  - id: IN-01
    severity: info
    disposition: open
    title: "Toter Code und ungenutzte Werte im Review-Pfad"
  - id: IN-02
    severity: info
    disposition: open
    title: "`--offline` ohne `--db` schreibt die Demobriefe in die echte Datenbank"
  - id: IN-03
    severity: info
    disposition: open
    title: "Netzsperre deckt nicht alle Wege ab und ist nicht verschachtelbar"
  - id: IN-04
    severity: info
    disposition: open
    title: "Holdout-Erkennung ist ein exakter Hash und liest das Manifest bei jedem Aufruf"
  - id: IN-05
    severity: info
    disposition: open
    title: "Fachliche Zweitprüfung trägt denselben Namen wie der Repo-Nutzer"
  - id: IN-06
    severity: info
    disposition: open
    title: "ICS-Zeilen werden nicht gefaltet"
  - id: IN-07
    severity: info
    disposition: open
    title: "Unerwartete Fehler in POST-Routen hinterlassen keinen Traceback"
  - id: IN-08
    severity: info
    disposition: open
    title: "Nach „Änderung übernehmen“ wird der Fokus nicht neu gesetzt"
open: 8
total: 12
recorded: 2026-12-30T10:30:51.388Z
---

# Phase 02: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | 6ebaaff, f8a6e20 |
| WR-01 | warning | fixed | b3e13cc |
| WR-02 | warning | fixed | 52c203a, 535b191 |
| WR-03 | warning | fixed | 02-REVIEW-FIX.md (c96a2ff) |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |
| IN-06 | info | open | - |
| IN-07 | info | open | - |
| IN-08 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
