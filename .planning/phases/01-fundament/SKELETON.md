# Walking Skeleton — Behörden-Lotse

**Phase:** 1
**Generated:** 2026-12-18

Hinweis: Das Projekt ist kein Neubau (Brownfield). Das Skelett ist der dünnste Ende-zu-Ende-Schnitt durch das **neue Fundament**: gemeinsamer Kern → eine SQLite-Datei → deutsche Jinja2-Seite. Es wird in Plan 01-02, Aufgabe 1 (`type="tracer"`) gebaut.

## Capability Proven End-to-End

Eine Studierende schickt einen Brief mit ihren Einwilligungen an `POST /api/letters`, der gemeinsame Kern (`core.Lotse.start_letter`) liest, schwärzt und analysiert ihn, speichert genau eine Zeile in `data/lotse.db` (in einer Transaktion) und die Antwort ist ein deutsches, automatisch escaptes Ergebnis-Fragment; `GET /` liefert die deutsche Seite „Brief hochladen“.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Framework | Standardbibliothek `http.server` (`HTTPServer`, single-threaded), gebunden an `127.0.0.1` | Bestehende App, kein neues Framework nötig; eine Nutzerin pro Demo (D-22, A13) |
| Vorlagen | Jinja2 `>=3.1.6,<4`, `Environment(autoescape=select_autoescape(["html"]))`, Vorlagen in `web/templates/`, Endung `.html` Pflicht | Zentrales Escaping statt `esc()` an vielen Stellen (D-16, D-21, FUND-05) |
| Data layer | Eine SQLite-Datei `data/lotse.db`, `STRICT`-Tabellen, WAL, `foreign_keys=ON`, `busy_timeout=5000`, Migrationen über `PRAGMA user_version` + `migrations/NNN_*.sql` | Eine Datei statt JSON/JSONL/ICS-Kopien; Schema erzwingt Einwilligungsregeln mit CHECK/Trigger (FUND-02, FUND-03, D-17) |
| Transaktionen | Nur `core.py` schreibt, immer über `db.tx(conn)` (`BEGIN IMMEDIATE` … `COMMIT`/`ROLLBACK`); Modellaufruf nie innerhalb einer Transaktion | Kein halb gespeicherter Zustand (FUND-04, D-17) |
| Gemeinsamer Kern | `core.Lotse(conn, llm, harness_version)` mit `start_letter`, `correct_letter`, `ics_for`, `overview`, `dashboard`; `ConsentError`/`NotFound` als `CoreError` | Web, CLI und später MCP rufen dieselben Funktionen (FUND-07) |
| Einwilligung | Drei Entscheidungen pro Brief (senden, speichern, lernen), Standard „nein“, Lernen nur mit Speichern; Prüfung im Kern vor Modellaufruf und Schreiben, zusätzlich CHECK/Trigger | D-01 bis D-04, D-23, DATA-01 bis DATA-03 |
| Auth | Keine Konten; Schutz gegen fremde Webseiten über Pflicht-Header `X-Lotse: 1` bei POST, Host-/Origin-Prüfung, CSP `default-src 'self'` | Lokale Einzelnutzer-Demo; Zugriffsschutz ist eine zurückgestellte Erweiterung (A6) |
| Deployment target | Lokaler Lauf: `python app.py` (Netz, Modellanbieter) oder `python app.py --offline` (FakeLLM, Beispielbriefe) | Demo läuft am Laptop |
| Directory layout | Flache Module im Wurzelverzeichnis (`app.py`, `core.py`, `db.py`, `pipeline.py`, `memory.py`, `import_memory.py`), `migrations/`, `web/templates/`, `web/static/` | Passt zum bestehenden flachen Layout (D-17) |

## Stack Touched in Phase 1

- [x] Project scaffold: bestehendes Python-Projekt, pytest, `requirements.txt` (+ `jinja2`) — Plan 01-01
- [ ] Routing — `GET /`, `POST /api/letters` (Tracer, Plan 01-02); `/static/<name>` (Plan 01-05), `POST /api/letters/<id>/korrektur` (Plan 01-06), `/uebersicht`, `/lernen`, `/baseline`, `/ics/<id>` (Plan 01-07)
- [ ] Database — Schreiben: `INSERT INTO letter` in `start_letter`; Lesen: Testabfrage im Tracer-Test, `overview()`/`dashboard()` in Plan 01-07
- [ ] UI — Gestaltung nach D-07 (Plan 01-05), Upload-Seite mit drei Einwilligungen und `app.js` (Plan 01-06), drei Reiter (Plan 01-07)
- [ ] Deployment — dokumentierter lokaler Start `python app.py` / `python app.py --offline` (README, Plan 01-07)

## Out of Scope (Deferred to Later Slices)

- BAföG-Brieftypen, Behörden- und Zielzuordnung, Hierarchie der Behördenübersicht (Phase 2)
- Quellenabruf und Meilenstein-Vorschlag (Phase 3)
- Widerruf der Lern-Einwilligung und Löschkaskade (Phase 4, DATA-04; Phase 1 legt nur `corrections.letter_id … ON DELETE CASCADE` und die Einwilligungsspalten an)
- Lern-Dashboard mit BAföG-Zahlen (Phase 4; bis dahin „Baseline v0“)
- Zugriff vom Handy im LAN, Konten, öffentlicher Betrieb
- MCP-Tool auf denselben Kern (zurückgestellte Erweiterung; Grundlage `.planning/research/MCP.md`)

## Subsequent Slice Plan

Jede spätere Phase legt einen Schnitt auf dieses Skelett, ohne die Entscheidungen oben zu ändern (neue Spalten über Migration `002_*.sql` ff., neue Use-Cases als Methoden von `core.Lotse`, neue Seiten als Vorlagen):

- Phase 2: Brief, Behörde, Ziel und Karte (BAföG-Vorlage, Lernereignisse, Gold-Set, Demo ohne Netz)
- Phase 3: Quellenabruf, Freigabe und Meilenstein-Vorschlag
- Phase 4: Lern-Dashboard und Belege, Löschen eines Briefs
