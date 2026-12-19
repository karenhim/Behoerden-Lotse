# Phase 1: Fundament - Context

**Erhoben:** 2026-12-18
**Status:** Bereit für die Planung

<domain>
## Phasengrenze

Die App läuft ohne den Pilot Wohnsitz-Anmeldung auf einer einzigen SQLite-Datenbank (`data/lotse.db`) mit einer deutschen, mobil nutzbaren Oberfläche mit drei Reitern (Brief hochladen, Behördenübersicht, Lern-Dashboard). Der Einwilligungs-Fehler ist behoben, die Einwilligung ist dreigeteilt, und alle Fachfunktionen liegen in einem gemeinsamen Kern, den Web-App, CLI und später MCP aufrufen.

Anforderungen: FUND-01 bis FUND-07, DATA-01 bis DATA-03. Nicht in dieser Phase: BAföG-Brieftypen, Behörden-/Zielzuordnung (Phase 2), Quellenabruf (Phase 3), Löschen und Widerruf (Phase 4).

</domain>

<decisions>
## Umsetzungsentscheidungen

### Einwilligungs-Dialog
- **D-01:** Beim Hochladen stehen drei getrennte Einwilligungen: (a) an den Modellanbieter senden, (b) geschwärzten Text speichern, (c) zum Lernen nutzen. **Nichts ist vorausgewählt.**
- **D-02:** Ohne (a) ist das Hochladen gesperrt, mit klarem Hinweis („Ohne Senden kann der Lotse den Brief nicht lesen.“). Kein lokaler Ersatzweg.
- **D-03:** Gefragt wird **bei jedem Brief**; die drei Entscheidungen werden pro Brief mit Zeitstempel gespeichert. — **Reversibility:** costly — Schema-Spalten pro Brief; ein Wechsel auf „einmal fragen“ ändert Datenmodell und Oberfläche.
- **D-04:** Ohne (b) wird kein Brieftext gespeichert (das Ergebnis wird nur angezeigt); ohne (c) entstehen weder Korrektur noch Lernereignis noch Gold-Eintrag. Regressionstest für den bisherigen Fehler in `correct.py`.
- **D-23:** (c) „Zum Lernen nutzen“ ist **nur wählbar, wenn (b) „Speichern“ gewählt ist**. Ohne (b) ist (c) deaktiviert und wird serverseitig auf „nein“ gesetzt. Grund: Lernen braucht den gespeicherten geschwärzten Text (`corrections.masked_text`). Das Schema erzwingt die Regel zusätzlich (CHECK/Trigger). Bestätigt von der Nutzerin am 18.12.2026 (Annahme A1 aus RESEARCH.md).
- **D-24:** Das Kostenprotokoll (Tokens, Kosten in €, bisher `data/usage.jsonl` aus `llm.py`) kommt als Tabelle in `data/lotse.db`; `analysis.py` liest es von dort. Damit entfällt jeder JSONL-Schreibpfad der App (FUND-02); einzige Ausnahme ist das Evaluationswerkzeug, siehe D-25. Bestätigt von der Nutzerin am 18.12.2026 (Open Question 3 aus RESEARCH.md).
- **D-25:** Das Evaluationswerkzeug (`sweep.py` mit `traces/*.jsonl` und `runs/runs.jsonl`, gelesen von `viewer.py` für „Baseline v0“) bleibt in Phase 1 unverändert und ist eine **dokumentierte Ausnahme** von FUND-02. Begründung: Gold-Set-Läufe sind ein Entwicklerwerkzeug, kein Schreibpfad der App; Brief- und Nutzerdaten entstehen nie als JSONL. FUND-02 und Erfolgskriterium 3 gelten für die App (Web-App, Kern, CLI-Zugänge zu Briefdaten). Bestätigt von der Nutzerin am 18.12.2026 (Planprüfung Iteration 2, Blocker 2).
- **D-26:** Bei „nur anzeigen“ (ohne Einwilligung b) wird trotzdem eine Zeile in `letter` angelegt, aber **ohne Inhalte**: nur Einwilligungsspalten, Kosten und Zeitstempel; Text, Vorhersage und Erklärung sind NULL (vom Schema erzwungen). In der Übersicht erscheinen nur Briefe mit `consent_store = 1`. Bestätigt von der Nutzerin am 18.12.2026 (Annahme A2 aus RESEARCH.md).
- **D-27:** `data/results/*.json` und `data/ics/*.ics` (je 6 alte Demo-Läufe ohne Einwilligungsangabe) werden **nicht importiert**; sie bleiben git-ignoriert liegen und werden vor der Demo von Hand weggeräumt. Importiert wird nur `memory.db` als Altbestand. Bestätigt von der Nutzerin am 18.12.2026 (Annahme A4 aus RESEARCH.md).
- **D-28:** Scheitert das Speichern eines Briefs nach dem Modellaufruf, **bleibt die Kostenzeile in `usage` stehen** (die Kosten sind real angefallen). Bewusste, dokumentierte Ausnahme zu „kein halb gespeicherter Zustand“ (FUND-04, Erfolgskriterium 3): die Briefzeile und alle Inhalte werden zurückgerollt, nur die Kostenzeile nicht. Bestätigt von der Nutzerin am 18.12.2026 (Planprüfung Iteration 2, W5).
- **D-05 [deferred]:** Nachträglicher Widerruf der Lern-Einwilligung und Löschen kommen in Phase 4 (DATA-04). Phase 1 speichert nur die Entscheidung so, dass ein späterer Widerruf möglich ist.

### Oberfläche und Reiter
- **D-06:** Reiter mit **echten Leerzuständen**: Behördenübersicht listet die gespeicherten Briefe schlicht auf (Hierarchie kommt in Phase 2); Lern-Dashboard zeigt Einwilligungen und gespeicherte Korrekturen sowie den Abschnitt „Baseline v0“ (siehe D-11).
- **D-07:** Aussehen im **Stil der Präsentation**: Schrift Public Sans, Dunkel #26272B, Hell #F7F6F2, Akzent Rot #B3131B, Rosa #F2B8B8. Barrierearm (Kontrast, Tastatur, Fokus sichtbar).
- **D-08:** Oberfläche komplett deutsch. Die Erklärung eines Briefs in **einfachem Deutsch, Englisch wählbar** (wie heute in `explainer.py`).
- **D-09:** **Mobil zuerst**: Seiten funktionieren auf dem Handy, Upload über **zwei Knöpfe**: „Foto aufnehmen“ (`accept="image/*"`, `capture`) öffnet direkt die Kamera, „Datei wählen“ (`accept="image/*,application/pdf"`, ohne `capture`) erlaubt Foto oder PDF. (Geändert am 18.12.2026 von der Nutzerin bestätigt: ein Feld mit `capture` sperrt auf vielen Handys die PDF-Auswahl.) Die Demo läuft am Laptop; Zugriff vom Handy im LAN ist kein Ziel dieser Phase.

### Altbestand
- **D-10:** Die 11 erfundenen Korrekturen aus `data/memory.db` werden in `lotse.db` importiert und als **Altbestand** markiert: Sie bleiben Beispiele im Korrektur-Gedächtnis, erscheinen aber nicht in der Behördenübersicht. Import idempotent. *(Korrigiert am 19.12.2026: vorher „12 Briefe und Korrekturen“; gemessen sind 11 Zeilen in `corrections`.)*
- **D-11:** Das bisherige Bewertungs-Dashboard (`viewer.py`, `/dashboard`) bleibt **im Lern-Dashboard als Abschnitt „Baseline v0“** erreichbar, bis Phase 4 es durch BAföG-Zahlen ersetzt.
- **D-12:** Brieftypen (`LETTER_TYPES`) bleiben in Phase 1 unverändert; BAföG kommt in Phase 2. So bleiben die bestehenden Tests und der Vergleich mit Baseline v0 gültig.

### Pilot-Reste
- **D-13:** Der ganze Pilot (`services.py`, `mcp_server.py`, `requirements-mcp.txt`, Pilot-Teile in `app.py` und README) wird zuerst auf den Branch `pilot/residence` committet, dann im Hauptzweig entfernt (eigener Commit). **Erledigt am 18.12.2026:** Branch `pilot/residence` (Commit `e12b7d6`) ist angelegt und nach GitHub gepusht, damit das Team ihn sieht. In Phase 1 bleibt nur das Entfernen aus `main` (plus `ics.py`/`viewer.py`-Umbenennung zurückholen und `MCP.md` aus `git show pilot/residence:README.md`).
- **D-14:** Die Umbenennung in **„Behörden-Lotse“** bleibt (Titel in `ics.py`, `viewer.py`); die README wird auf Deutsch und BAföG umgeschrieben. Repo auf GitHub am 18.12.2026 in `Behoerden-Lotse` umbenannt (Remote umgestellt); der lokale Ordner heißt vorerst weiter `BriefBuddy`.
- **D-15:** Die MCP-Erkenntnisse des Pilots (Connector, HTTPS für claude.ai, MCP Apps, PVOG) kommen auf Deutsch nach `.planning/research/MCP.md` als Grundlage für v2.

### Claude's Discretion (aus der Recherche, vom Planer umzusetzen)
- **D-16:** Neue Abhängigkeiten nur `jinja2>=3.1.6,<4` (Vorlagen mit Autoescape); `pypdf` auf `>=7.4,<8` anheben, sofern die Tests grün bleiben. `beautifulsoup4` erst in Phase 3. Python ≥ 3.12.
- **D-17:** Module: `db.py` (Verbindung, WAL, `busy_timeout`, Migrationen über `PRAGMA user_version` + nummerierte `.sql`-Dateien, `isolation_level=None` mit expliziten Transaktionen), `core.py` (Use-Cases, einzige Stelle mit Transaktionen; MCP-Naht), `web/templates/` + kleines `web/static/app.js`. `app.py` nur Routen und Seitenaufbau.
- **D-18:** `pipeline.process()` schreibt keine Dateien mehr; Speichern läuft über `core`. `.ics` wird bei Abruf aus den gespeicherten Werten erzeugt statt als Datei abgelegt.
- **D-19:** `memory.py` behält seine API (`Memory(path)`, `add`, `search`), läuft aber auf `lotse.db`, damit `sweep`, `reflection` und die 15 Tests weiterlaufen.
- **D-20:** Korrekturen fließen **nicht mehr automatisch ins Gold-Set** (`gold/letters.jsonl`); stattdessen später ein Export zur menschlichen Prüfung. Grund: Vermischung von Lern- und Testdaten (PITFALLS). — **Reversibility:** reversible
- **D-21:** Zentrales HTML-Escaping über Jinja2-Autoescape; kein `|safe` auf Brief- oder Modellinhalt.
- **D-22:** Server bleibt an `127.0.0.1` gebunden.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Projekt und Anforderungen
- `.planning/PROJECT.md` — Kernwert, Rahmenbedingungen (Deutsch, Datenschutz, Technik)
- `.planning/REQUIREMENTS.md` — FUND-01–07, DATA-01–03
- `.planning/ROADMAP.md` §Phase 1 — Ziel und Erfolgskriterien
- `.planning/feedback/2026-12-18-new-workflow.md` — Entscheidungsprotokoll

### Recherche
- `.planning/research/SUMMARY.md` — Gesamtempfehlung, Phasen-Implikationen
- `.planning/research/ARCHITECTURE.md` — Modulgrenzen, Schema-Entwurf (DDL), Build-Reihenfolge
- `.planning/research/STACK.md` — Jinja2, SQLite-Migrationen, WAL, Versionen
- `.planning/research/PITFALLS.md` — Einwilligung/DSGVO, XSS, Doppel-Schreiben bei Migration

### Bestehender Code
- `.planning/codebase/ARCHITECTURE.md`, `STRUCTURE.md`, `CONVENTIONS.md`, `TESTING.md`, `CONCERNS.md` — Ist-Zustand, bekannte Fehler

### Gestaltung
- Präsentationsentwurf https://claude.ai/artifact/3qkk38N82kDazetKy2BLdE — Farben und Schrift (D-07)

</canonical_refs>

<code_context>
## Erkenntnisse aus dem Code

### Wiederverwendbar
- `ocr.py`, `privacy.py`, `extractor.py`, `explainer.py`, `ics.py`: Pipeline-Schritte bleiben, nur Speicherung ändert sich.
- `memory.py` (`Memory`, TF-IDF-Suche): API behalten, Speicherort `lotse.db`.
- `tests/conftest.py` (FakeLLM, Fixture `isolated`): Grundlage für Einwilligungs- und Speichertests.
- `viewer.py`: liefert die Seite „Baseline v0“.

### Muster
- Standardbibliotheks-`http.server`, single-threaded; HTML heute als Zeichenketten in `app.py` (409 Zeilen) und `viewer.py`.
- `pipeline.process()` schreibt `data/results/*.json`; `correct.py` schreibt `gold/letters.jsonl` und speichert die Korrektur auch ohne Einwilligung (Fehler, Zeile 28–50).
- Routen heute: `/`, `/api/info`, `/dashboard`, `/ics/…`, `POST /api/process`, `POST /api/correct`, Pilot `/api/residence-route`.

### Anschlusspunkte
- `app.py` → ruft künftig nur `core` auf.
- `sweep.py`, `reflection.py`, `harness.py` lesen `Memory` und Gold-Set; dürfen nicht brechen.
- Nicht eingecheckte Änderungen: `README.md`, `app.py` (Pilot), `ics.py`/`viewer.py` (nur Umbenennung).

</code_context>

<specifics>
## Konkrete Wünsche

- Demo und Folien sollen optisch zusammenpassen (D-07).
- Studierende fotografieren Briefe mit dem Handy (D-09).
- Einwilligungstexte kurz, verständlich, auf Deutsch; keine Vorauswahl.

</specifics>

<deferred>
## Zurückgestellte Ideen

- Widerruf der Lern-Einwilligung und Löschkaskade — Phase 4 (DATA-04)
- Zugriff vom Handy im LAN / öffentlicher Betrieb — v2 (Zugriffsschutz)
- MCP-Tool auf denselben Kern — v2 (V2-02), Grundlage in `.planning/research/MCP.md`

</deferred>

---

*Phase: 01-fundament*
*Context gathered: 2026-12-18*
