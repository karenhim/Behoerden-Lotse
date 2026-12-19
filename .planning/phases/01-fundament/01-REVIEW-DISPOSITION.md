---
phase: 01-fundament
source: 01-REVIEW.md
recorded: 2026-12-19
updated: 2026-12-19
---

# Code-Review-Disposition Phase 01

| Befund | Schwere | Disposition | Notiz |
|---|---|---|---|
| WR-01 | warning | open |  |
| WR-02 | warning | open |  |
| WR-03 | warning | open |  |
| WR-04 | warning | open |  |
| WR-05 | warning | open |  |
| WR-06 | warning | open |  |
| WR-07 | warning | open |  |
| WR-08 | warning | open |  |
| WR-09 | warning | open |  |
| IN-01 | info | open |  |
| IN-02 | info | open |  |
| IN-03 | info | open |  |
| IN-04 | info | open |  |
| IN-05 | info | open |  |
| IN-06 | info | open |  |
| IN-07 | info | open |  |
| IN-08 | info | open |  |
| IN-09 | info | open |  |
| IN-10 | info | open |  |
| IN-11 | info | open |  |
| IN-12 | info | open |  |
| CR-01 | critical | fixed | behoben in fef7e53/cc1c223 (Plan 01-10); im inkrementellen Review 2026-12-19 adversarial nachgeprüft, kein Weg aus web/static und kein UNC-Zugriff mehr |
| WR-10 | warning | open | neu (inkrementelles Review): Gerätenamen (NUL, COM1 …) und Punkt/Leerzeichen am Segmentende erreichen resolve(); kein Ausbruch aus web/static; als T-01-44 im Plan akzeptiert |
| IN-13 | info | open | neu: Traversal-Tests zielen nur auf .py, zweite Linie is_relative_to ungetestet |
| IN-14 | info | open | neu: Rekorder prüft nur lexikalisch und nur vier Path-Methoden |
