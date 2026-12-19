# Phase 1: Fundament - Recherche

**Recherchiert:** 2026-12-18
**Domäne:** Umbau einer kleinen Python-Web-App (`http.server`, SQLite, Anthropic-SDK) auf eine Datenbank, einen gemeinsamen Kern, Jinja2-Vorlagen und getrennte Einwilligungen
**Konfidenz:** HOCH für alles, was aus dem Code und aus lokalen Messungen dieser Sitzung folgt; MITTEL für Gestaltungs- und Webannahmen (siehe Annahmenprotokoll)

<user_constraints>
## User Constraints (aus CONTEXT.md)

### Locked Decisions

**Einwilligungs-Dialog**
- **D-01:** Beim Hochladen stehen drei getrennte Einwilligungen: (a) an den Modellanbieter senden, (b) geschwärzten Text speichern, (c) zum Lernen nutzen. **Nichts ist vorausgewählt.**
- **D-02:** Ohne (a) ist das Hochladen gesperrt, mit klarem Hinweis („Ohne Senden kann der Lotse den Brief nicht lesen.“). Kein lokaler Ersatzweg.
- **D-03:** Gefragt wird **bei jedem Brief**; die drei Entscheidungen werden pro Brief mit Zeitstempel gespeichert. — **Reversibility:** costly — Schema-Spalten pro Brief; ein Wechsel auf „einmal fragen“ ändert Datenmodell und Oberfläche.
- **D-04:** Ohne (b) wird kein Brieftext gespeichert (das Ergebnis wird nur angezeigt); ohne (c) entstehen weder Korrektur noch Lernereignis noch Gold-Eintrag. Regressionstest für den bisherigen Fehler in `correct.py`.
- **D-05 [deferred]:** Nachträglicher Widerruf der Lern-Einwilligung und Löschen kommen in Phase 4 (DATA-04). Phase 1 speichert nur die Entscheidung so, dass ein späterer Widerruf möglich ist.

**Oberfläche und Reiter**
- **D-06:** Reiter mit **echten Leerzuständen**: Behördenübersicht listet die gespeicherten Briefe schlicht auf (Hierarchie kommt in Phase 2); Lern-Dashboard zeigt Einwilligungen und gespeicherte Korrekturen sowie den Abschnitt „Baseline v0“ (siehe D-11).
- **D-07:** Aussehen im **Stil der Präsentation**: Schrift Public Sans, Dunkel #26272B, Hell #F7F6F2, Akzent Rot #B3131B, Rosa #F2B8B8. Barrierearm (Kontrast, Tastatur, Fokus sichtbar).
- **D-08:** Oberfläche komplett deutsch. Die Erklärung eines Briefs in **einfachem Deutsch, Englisch wählbar** (wie heute in `explainer.py`).
- **D-09:** **Mobil zuerst**: Seiten funktionieren auf dem Handy, Upload erlaubt direkt die Kamera (`accept="image/*,application/pdf"`, `capture`). Die Demo läuft am Laptop; Zugriff vom Handy im LAN ist kein Ziel dieser Phase.

**Altbestand**
- **D-10:** Die 12 erfundenen Briefe und Korrekturen aus `data/memory.db` werden in `lotse.db` importiert und als **Altbestand** markiert: Sie bleiben Beispiele im Korrektur-Gedächtnis, erscheinen aber nicht in der Behördenübersicht. Import idempotent.
- **D-11:** Das bisherige Bewertungs-Dashboard (`viewer.py`, `/dashboard`) bleibt **im Lern-Dashboard als Abschnitt „Baseline v0“** erreichbar, bis Phase 4 es durch BAföG-Zahlen ersetzt.
- **D-12:** Brieftypen (`LETTER_TYPES`) bleiben in Phase 1 unverändert; BAföG kommt in Phase 2. So bleiben die bestehenden Tests und der Vergleich mit Baseline v0 gültig.

**Pilot-Reste**
- **D-13:** Der ganze Pilot (`services.py`, `mcp_server.py`, `requirements-mcp.txt`, Pilot-Teile in `app.py` und README) wird zuerst auf den Branch `pilot/residence` committet, dann im Hauptzweig entfernt (eigener Commit).
- **D-14:** Die Umbenennung in **„Behörden-Lotse“** bleibt (Titel in `ics.py`, `viewer.py`); die README wird auf Deutsch und BAföG umgeschrieben. Repo-Name bleibt BriefBuddy.
- **D-15:** Die MCP-Erkenntnisse des Pilots (Connector, HTTPS für claude.ai, MCP Apps, PVOG) kommen auf Deutsch nach `.planning/research/MCP.md` als Grundlage für v2.

### Claude's Discretion (aus der Recherche, vom Planer umzusetzen)
- **D-16:** Neue Abhängigkeiten nur `jinja2>=3.1.6,<4` (Vorlagen mit Autoescape); `pypdf` auf `>=7.4,<8` anheben, sofern die Tests grün bleiben. `beautifulsoup4` erst in Phase 3. Python ≥ 3.12.
- **D-17:** Module: `db.py` (Verbindung, WAL, `busy_timeout`, Migrationen über `PRAGMA user_version` + nummerierte `.sql`-Dateien, `isolation_level=None` mit expliziten Transaktionen), `core.py` (Use-Cases, einzige Stelle mit Transaktionen; MCP-Naht), `web/templates/` + kleines `web/static/app.js`. `app.py` nur Routen und Seitenaufbau.
- **D-18:** `pipeline.process()` schreibt keine Dateien mehr; Speichern läuft über `core`. `.ics` wird bei Abruf aus den gespeicherten Werten erzeugt statt als Datei abgelegt.
- **D-19:** `memory.py` behält seine API (`Memory(path)`, `add`, `search`), läuft aber auf `lotse.db`, damit `sweep`, `reflection` und die 15 Tests weiterlaufen.
- **D-20:** Korrekturen fließen **nicht mehr automatisch ins Gold-Set** (`gold/letters.jsonl`); stattdessen später ein Export zur menschlichen Prüfung. Grund: Vermischung von Lern- und Testdaten (PITFALLS). — **Reversibility:** reversible
- **D-21:** Zentrales HTML-Escaping über Jinja2-Autoescape; kein `|safe` auf Brief- oder Modellinhalt.
- **D-22:** Server bleibt an `127.0.0.1` gebunden.

### Deferred Ideas (OUT OF SCOPE)
- Widerruf der Lern-Einwilligung und Löschkaskade — Phase 4 (DATA-04)
- Zugriff vom Handy im LAN / öffentlicher Betrieb — v2 (Zugriffsschutz)
- MCP-Tool auf denselben Kern — v2 (V2-02), Grundlage in `.planning/research/MCP.md`
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Beschreibung | Recherche-Unterstützung |
|----|--------------|-------------------------|
| FUND-01 | Pilot entfernt (vorher auf eigenem Branch gesichert); App startet, alle Tests laufen | Abschnitt „Pilot sichern und entfernen“ (git-Ablauf, Fallstricke, Prüf-Test) |
| FUND-02 | Alle Daten in einer SQLite-Datei; Ergebnis-JSON/JSONL-Schreibpfade entfallen | Schema Migration 001, Liste der Schreibpfade, `usage.jsonl`-Abgrenzung |
| FUND-03 | Nummerierte Migrationen (`PRAGMA user_version`); einmaliges Import-Skript für `memory.db` | `db.py`-Muster (lokal verifiziert), Import-Muster, Idempotenz-Schlüssel |
| FUND-04 | Ein Speichervorgang = genau eine Transaktion | `db.tx`, LLM-Aufruf vor der Transaktion, Fehlerinjektions-Test |
| FUND-05 | HTML in Vorlagen außerhalb `app.py`, automatisches Escaping | Jinja2-Umgebung (lokal verifiziert), Fragment-Muster, CSP |
| FUND-06 | Deutsche Oberfläche, drei Reiter | Routen-/Vorlagenaufbau, Kontrastmessung, Barrierefreiheit |
| FUND-07 | Web-App und spätere Zugänge rufen denselben Kern; Web-Schicht ohne Fachlogik | `core.Lotse`, AST-Architekturtest |
| DATA-01 | Ablehnen der Einwilligung ⇒ nichts gespeichert (Fehler in `correct.py` behoben, mit Test) | Genaue Fehlerbeschreibung, Regressionstest-Muster, DB-Trigger |
| DATA-02 | Getrennte Entscheidung über Senden / Speichern / Lernen | Einwilligungsmatrix (8 Kombinationen), Annahme (c) ⇒ (b) |
| DATA-03 | Nur geschwärzter Text; nie Foto oder ungeschwärzter Text in der DB | Byte-Test auf DB und WAL, CHECK-Constraints, Temp-Datei-Löschung |
</phase_requirements>

## Projektvorgaben (aus CLAUDE.md und Projektgedächtnis)

- Es gibt keine `./CLAUDE.md` und keine `./.claude/CLAUDE.md` im Repo (`.claude/` enthält nur `settings.json`); Projekt-Skills (`.claude/skills/`, `.agents/skills/`) existieren nicht. [VERIFIED: Dateisystemprüfung 2026-12-18]
- Projektgedächtnis des Nutzers: Antworten, Planungsdokumente und Oberfläche auf Deutsch, Code englisch; GSD läuft nur in Claude, der Stand wird nach `~/.codex/shared-memory/BriefBuddy.md` gespiegelt. [CITED: MEMORY.md des Nutzers]
- `config.json`: `security_enforcement: true`, `security_asvs_level: 1`, `security_block_on: "high"`, `nyquist_validation: true`, `ui_phase: true`, `commit_docs: true`, `response_language: "de"`. [VERIFIED: `.planning/config.json` gelesen]

## Zusammenfassung

Phase 1 ist ein Umbau, kein Neubau: Die Pipeline-Schritte (`ocr.py`, `privacy.py`, `extractor.py`, `explainer.py`, `ics.py`) bleiben, geändert werden Speicherung (Dateien → eine SQLite-Datei mit Transaktionen), Einwilligung (eine Checkbox → drei Entscheidungen pro Brief, serverseitig erzwungen) und Oberfläche (409 Zeilen Inline-HTML in `app.py` → Jinja2-Vorlagen). Alle Bausteine sind mit Standardbibliothek plus `jinja2` machbar; die kritischen Verhaltensweisen (Transaktionen und `user_version` im Rollback, `executescript`-Falle, partieller Unique-Index für den idempotenten Import, Jinja2-Autoescape inkl. Attribut-Kontext, `pypdf` auf einem handgeschriebenen Test-PDF) wurden in dieser Sitzung lokal ausgeführt und bestätigt.

Drei Befunde ändern die Planung gegenüber CONTEXT.md. **Erstens** der Einwilligungs-Fehler ist breiter als „Korrektur ohne Einwilligung“: `pipeline.process()` schreibt jeden maskierten Brieftext und jede Vorhersage nach `data/results/<id>.json`, bevor irgendjemand eingewilligt hat, und `app.py` schreibt die Korrektur samt `masked_text` auch bei `consent=False` zurück, während die Oberfläche „Nothing stored (no consent)“ anzeigt. **Zweitens** der bestehende Test `test_correction_with_and_without_consent` erwartet, dass mit Einwilligung ein Gold-Eintrag in `gold/letters.jsonl` entsteht; D-20 verbietet genau das, der Test muss also umgeschrieben werden (die „15 Tests“ bleiben nicht alle unverändert). **Drittens** das Korrektur-Gedächtnis speichert `masked_text`: Lernen (c) ohne Speichern (b) ist technisch nicht möglich, ohne D-04 zu verletzen; das Datenmodell braucht die Regel „(c) setzt (b) voraus“ (Annahme A1, braucht Bestätigung).

Außerdem: `data/memory.db` enthält **11 Korrekturen aus 8 Briefen**, nicht „12 Briefe“ (die 12 sind die Gold-Briefe in `gold/letters.jsonl`). Die Datei ist git-ignoriert; Tests dürfen sich nicht darauf stützen, sondern bauen eine synthetische Alt-Datenbank im `tmp_path`.

**Primärempfehlung:** Reihenfolge Pilot sichern/entfernen → `db.py` + Migration 001 + `Memory` auf `lotse.db` + Import-Skript → `core.Lotse` mit Einwilligungsmatrix und CHECK-Constraints als Gürtel zusätzlich zum Hosenträger → Jinja2-Oberfläche. Einwilligung, „kein Text ohne (b)“ und Atomarität werden zusätzlich im Schema (CHECK/Trigger) erzwungen, nicht nur im Code.

## Architectural Responsibility Map

| Fähigkeit | Primäre Ebene | Sekundäre Ebene | Begründung |
|-----------|---------------|-----------------|------------|
| Einwilligung erzwingen (a/b/c) | Kern (`core.py`) | Datenbank (CHECK/Trigger) | Der Browser darf nichts erzwingen; der Kern prüft vor jedem Modellaufruf und Schreibvorgang, das Schema verweigert verbotene Zustände zusätzlich |
| Brief lesen, schwärzen, extrahieren, erklären | Pipeline (`pipeline.analyze`) | LLM (`llm.py`) | Reine Funktion ohne Dateischreiben; Modellaufruf nie innerhalb einer Transaktion |
| Speichern, Transaktionen | Kern (`core.py` mit `db.tx`) | SQLite | Einzige Stelle mit Schreibtransaktionen (D-17) |
| Korrektur-Gedächtnis | `memory.py` auf `lotse.db` | — | API bleibt, Speicherort wechselt (D-19) |
| HTML-Erzeugung und Escaping | Web-Schicht (Jinja2-Vorlagen) | `app.py` (Routing) | Autoescape zentral; `app.py` ohne Fachlogik und SQL |
| Statische Dateien (CSS, JS, Schrift) | `app.py` (Whitelist-Handler) | Browser | Lokaler Server, kein CDN (Datenschutz, später Offline-Demo) |
| `.ics`-Erzeugung | Kern (aus gespeicherten Werten) | `ics.py` | Wird bei Abruf erzeugt, nicht abgelegt (D-18) |
| Import des Altbestands | Einmal-Skript (`import_memory.py`) | `db.py` | Idempotent, nur lesender Zugriff auf `memory.db` |
| „Baseline v0“-Abschnitt | `viewer.py` (erzeugt statische Seite) | `app.py` (liefert sie aus) | Bleibt Dateien-basiert bis Phase 4 |
| Eingabeprüfung (Typ, Größe, Origin) | `app.py` | Kern | Roh-Upload begrenzen und Typ prüfen, bevor etwas in den Kern geht |

## Standard Stack

### Core
| Bibliothek | Version | Zweck | Warum Standard |
|-----------|---------|-------|----------------|
| Python | 3.14.6 auf dem Entwicklungsrechner; Untergrenze ≥ 3.12 (D-16) | Laufzeit | [VERIFIED: `.venv\Scripts\python.exe --version`] |
| `sqlite3` (stdlib) | SQLite 3.50.4 | eine Datenbank, WAL, `STRICT`, partielle Indizes, `ON CONFLICT` | [VERIFIED: `sqlite3.sqlite_version` = `3.50.4`] |
| `jinja2` | `>=3.1.6,<4` (aktuell 3.1.6, veröffentlicht 2025-03-05) | Vorlagen mit Autoescape | [VERIFIED: PyPI JSON-API, `pip index versions jinja2`]; Autoescape-Verhalten lokal ausgeführt (siehe unten) |
| `markupsafe` | 3.0.4 (transitiv, `MarkupSafe>=2.0`) | Escaping-Unterbau von Jinja2 | [VERIFIED: PyPI JSON-API `requires_dist` von jinja2] |
| `pypdf` | im venv 7.2.0; PyPI neueste 7.4.1 (2026-12-17) | PDF-Textebene in `ocr.py` | [VERIFIED: `pip list`, PyPI JSON-API] |
| `pytest` | 9.2.0 | Tests | [VERIFIED: `pip list`] |

### Supporting (bleiben unverändert)
| Bibliothek | Zweck |
|-----------|-------|
| `anthropic` (im venv 2.17.0), `pyyaml`, `pillow`, `scikit-learn`, `numpy` | bestehende Pipeline und TF-IDF-Suche; Phase 1 ändert hier nichts [VERIFIED: `pip list`, `requirements.txt`] |

### Alternativen
| Statt | Alternative | Abwägung |
|-------|-------------|----------|
| eigener 30-Zeilen-Migrationsrunner | Alembic/SQLAlchemy | ORM-Konfiguration für 2–3 Tabellen ist Overhead (STACK.md, bestätigt) |
| Jinja2-Fragmente vom Server | JS baut DOM mit `textContent` | Fragment hält das Escaping an einer Stelle (Jinja2) und spart das zweite `esc()` in JS |
| Multipart-Upload | Rohkörper + Query-Parameter (heutiges Muster) | `cgi` ist seit Python 3.13 entfernt [ASSUMED]; Rohkörper braucht keinen Parser |

**Installation (vom Planer in `requirements.txt` einzutragen):**
```bash
# neu
jinja2>=3.1.6,<4
# anheben (siehe Empfehlung zur Untergrenze unten)
pypdf>=7.2,<8
pip install -r requirements.txt
```

**Empfehlung zur `pypdf`-Untergrenze (weicht von D-16 ab, liegt im Ermessen):** `>=7.2,<8` statt `>=7.4,<8`. Grund: 7.4.1 ist am Recherchetag einen Tag alt (2026-12-17), das Legitimitäts-Werkzeug meldet „too-new“; im venv läuft bereits 7.2.0 und alle 15 Tests sind grün. Die Obergrenze `<8` und das Anheben von `>=5.0` bleiben. [VERIFIED: PyPI-Veröffentlichungsdaten 7.2.0 = 2026-11-26, 7.4.1 = 2026-12-17; `pytest -q` = `15 passed`]

**Wichtig:** `jinja2` ist im Projekt-venv **nicht installiert** [VERIFIED: `pip list` ohne jinja2]. Der erste Plan, der Vorlagen braucht, muss die Installation enthalten, sonst bricht `import jinja2` die Testsuite.

**Wichtig:** Die bestehenden 15 Tests berühren `pypdf` nicht (kein Test ruft `ocr.read_letter`). „Tests bleiben grün“ ist deshalb **kein** Beleg für die `pypdf`-Anhebung; ein neuer Test mit einem erzeugten Text-PDF (siehe Codebeispiele) ist nötig. [VERIFIED: `tests/test_offline.py` gelesen]

## Package Legitimacy Audit

| Paket | Registry | Alter / Stand | Downloads | Quell-Repo | Verdikt | Disposition |
|-------|----------|---------------|-----------|------------|---------|-------------|
| `jinja2` | PyPI | 3.1.6 vom 2025-03-05, Pallets-Projekt | PyPI-API liefert keine Zahl (`weeklyDownloads: null`) | github.com/pallets/jinja | SUS (Grund: `unknown-downloads`) | Freigegeben mit Prüf-Checkpoint, siehe Hinweis |
| `markupsafe` | PyPI | 3.0.4 vom 2026-10-02, Pallets-Projekt, transitiv | `null` | github.com/pallets/markupsafe | SUS (`unknown-downloads`) | Transitiv; mit `jinja2` prüfen |
| `pypdf` | PyPI | bereits im Projekt; 7.4.1 vom 2026-12-17 | `null` | github.com/py-pdf/pypdf | SUS (`too-new`, `unknown-downloads`) | Bereits installiert (7.2.0); Anhebung nur auf `>=7.2,<8` empfohlen |

**Hinweis zu den SUS-Verdikten:** Das Werkzeug stuft alle drei nur wegen fehlender Download-Zahlen (PyPI-API liefert keine) bzw. eines sehr frischen Releases ein; Quell-Repos und Herausgeber (Pallets, py-pdf) sind vorhanden, `postinstall` ist nicht anwendbar (PyPI). Gemäß Protokoll gilt trotzdem: Der Planer fügt vor dem ersten `pip install` neuer Pakete einen `checkpoint:human-verify` ein (kurz: Paketname und Herausgeber auf pypi.org prüfen, `pip install` aus `requirements.txt` ausführen, nicht von Hand getippte Namen). [VERIFIED: `gsd-tools query package-legitimacy check --ecosystem pypi jinja2 markupsafe pypdf`]

**Aufgrund von SLOP entfernt:** keine
**Als SUS markiert:** `jinja2`, `markupsafe`, `pypdf` (Checkpoint vor Installation)

*Keine weiteren neuen Pakete in Phase 1. `beautifulsoup4` gehört in Phase 3 (D-16). `mcp` fällt mit dem Pilot weg.*

## Architecture Patterns

### Systemdiagramm (Datenfluss Phase 1)

```
Browser (Handy/Laptop)
  |  GET /  /uebersicht  /lernen  /baseline  /static/*  /ics/<id>
  |  POST /api/letters?send=&store=&learn=&lang=   (Rohkörper = Datei, Header X-Filename)
  |  POST /api/letters/<id>/korrektur              (JSON: field, value)
  v
app.py  (Routing-Tabelle, Eingabeprüfung: Typ, Größe, Host/Origin, ID-Format; ruft NUR core.*; rendert Jinja2)
  |                                   |
  | (HTML-Seiten, Fragmente)          | JSON-Fehler -> 4xx (CoreError)
  v                                   v
web/templates/*.html  (Autoescape)   core.Lotse(conn, llm)
                                      |
        1. Einwilligung prüfen: send=0 -> ConsentError, KEIN Modellaufruf, KEINE Zeile
        2. pipeline.analyze(path, harness, llm, memory, lang)   [kein Datei-/DB-Schreiben, LLM hier]
        3. with db.tx(conn):   INSERT letter (Einwilligungen + Zeitstempel;
        |                       Text/Vorhersage NUR wenn store=1)
        4. Rückgabe: dict (JSON-fähig)
        |
        +-- correct_letter(): with db.tx: Einwilligung(learn) prüfen -> INSERT corrections + UPDATE letter
        +-- overview(): SELECT letter WHERE consent_store=1
        +-- dashboard(): Einwilligungsstatistik, Korrekturen (Altbestand getrennt)
        +-- ics_for(letter_id): make_ics(aus gespeicherten Werten)
        v
   db.py: connect(path) [WAL, foreign_keys=ON, busy_timeout=5000, isolation_level=None] + migrate()
        v
   data/lotse.db   (git-ignoriert: data/)           memory.py  -> gleiche Datei (Tabelle corrections)

  Daneben unverändert: sweep.py / reflection.py / harness.py / analysis.py -> Memory(conn|path), gold/*.jsonl, traces/, runs/
  Einmalig: import_memory.py  --(read-only)-->  data/memory.db  --> corrections(origin='legacy')
```

### Empfohlene Projektstruktur (flach bleibt, D-17)

```
BriefBuddy/
├── app.py            # nur Routen, Eingabeprüfung, render()
├── core.py           # class Lotse(conn, llm, harness): start_letter, correct_letter, overview, dashboard, ics_for
├── db.py             # connect(), tx(), migrate()
├── migrations/       # 001_init.sql  (weitere ab Phase 2)
├── import_memory.py  # einmaliger, idempotenter Import (Funktion + CLI)
├── pipeline.py       # analyze() ohne Schreiben; process() entfällt oder ist dünner Wrapper ohne Dateien
├── memory.py         # Memory(path_or_conn): add/all/count/search
├── correct.py        # dünnes CLI über core (nutzt die gespeicherte Einwilligung, keine Rückfrage)
├── web/
│   ├── templates/    # base.html, upload.html, overview.html, learn.html, _result.html, _consent.html
│   └── static/       # app.css, app.js, fonts/ (Public Sans + OFL-Lizenztext)
└── tests/            # conftest.py (+ lotse-Fixture), test_offline.py (angepasst), test_db.py, test_consent.py, test_core.py, test_web.py, test_pilot_removed.py
```

### Muster 1: `db.py` mit expliziten Transaktionen
**Was:** Eine Funktion öffnet jede Verbindung gleich; `tx()` ist der einzige Weg zu schreiben; Migration läuft transaktional.
**Wann:** Immer. Es gibt keine andere Art, die Datei zu öffnen.
**Entwurf** (Verhalten lokal mit Python 3.14.6 / SQLite 3.50.4 ausgeführt, siehe Verifikationsprotokoll):
```python
# db.py
import sqlite3
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"

def connect(path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, isolation_level=None)      # wir steuern Transaktionen selbst
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")                 # nicht innerhalb einer Transaktion änderbar
    conn.execute("PRAGMA foreign_keys=ON")                  # gilt pro Verbindung, nicht pro Datei
    conn.execute("PRAGMA busy_timeout=5000")
    migrate(conn)
    return conn

@contextmanager
def tx(conn):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")

def migrate(conn):
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for f in sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql")):
        version = int(f.name[:3])
        if version <= current:
            continue
        sql = f.read_text(encoding="utf-8")
        try:
            conn.executescript(f"BEGIN IMMEDIATE;\n{sql}\nPRAGMA user_version = {version};\nCOMMIT;")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
```

### Muster 2: Der Kern prüft zuerst, ruft das Modell dann außerhalb jeder Transaktion, schreibt zuletzt
```python
# core.py (Entwurf)
class ConsentError(Exception): ...

def _consent(send, store, learn):
    if not send:
        raise ConsentError("send")           # D-02: kein lokaler Ersatzweg, kein Modellaufruf, keine Zeile
    return {"send": True, "store": bool(store), "learn": bool(store) and bool(learn)}   # A1: Lernen setzt Speichern voraus

class Lotse:
    def start_letter(self, path, *, send=False, store=False, learn=False, lang="de"):
        c = _consent(send, store, learn)                       # Defaults sind False: "nichts vorausgewählt"
        result = pipeline.analyze(path, self.harness, self.llm, self.memory, lang)   # LLM, keine Transaktion offen
        with db.tx(self.conn):                                 # genau eine Transaktion (FUND-04)
            db.insert_letter(self.conn, result, c)             # Text/Vorhersage nur bei store=1
        return {**result, "consent": c, "saved": c["store"]}
```

### Muster 3: Das Schema erzwingt die Einwilligungsregeln mit
(Gürtel zusätzlich zu den Code-Prüfungen; Entwurf für `migrations/001_init.sql`, `STRICT`-Tabellen. Die Spaltennamen von `corrections` entsprechen dem bestehenden Schema, siehe Zitat unten.)
```sql
CREATE TABLE letter (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  harness_version TEXT NOT NULL,
  consent_send  INTEGER NOT NULL CHECK (consent_send = 1),            -- ohne Senden entsteht gar kein Brief
  consent_store INTEGER NOT NULL CHECK (consent_store IN (0,1)),
  consent_learn INTEGER NOT NULL CHECK (consent_learn IN (0,1)),
  consent_at    TEXT NOT NULL,                                        -- D-03: Zeitstempel pro Brief
  letter_type TEXT,
  masked_text TEXT, pred_json TEXT, conf_json TEXT,
  explanation_text TEXT, explanation_label TEXT, examples_json TEXT,
  over_token_cap INTEGER, tokens INTEGER, cost_eur REAL, seconds REAL,
  corrected_at TEXT,
  CHECK (consent_learn = 0 OR consent_store = 1),                     -- A1
  CHECK (consent_store = 1 OR (masked_text IS NULL AND pred_json IS NULL AND conf_json IS NULL
                               AND explanation_text IS NULL AND examples_json IS NULL))   -- D-04, DATA-03
) STRICT;

CREATE TABLE corrections (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_id TEXT, letter_type TEXT, masked_text TEXT NOT NULL,
  field TEXT NOT NULL, wrong TEXT, right TEXT, created_at TEXT NOT NULL,
  origin TEXT NOT NULL DEFAULT 'user',                                -- 'user' | 'legacy'
  letter_id TEXT REFERENCES letter(id) ON DELETE CASCADE              -- Vorbereitung auf Phase 4 (DATA-04)
) STRICT;
CREATE UNIQUE INDEX ux_corrections_source_field ON corrections(source_id, field);   -- behebt "Retry hängt Beispiel doppelt an"

CREATE TRIGGER trg_corrections_need_consent BEFORE INSERT ON corrections
WHEN NEW.letter_id IS NOT NULL AND (SELECT consent_learn FROM letter WHERE id = NEW.letter_id) = 0
BEGIN SELECT RAISE(ABORT, 'learning consent missing'); END;
```
Hinweise: Das `CHECK (consent_send = 1)` heißt „ohne (a) gibt es keine Zeile“; ein Brief, dessen Senden abgelehnt wurde, wird nie angelegt. `corrections.letter_id` ist bewusst nullable, weil `Memory.add(...)` (API aus D-19, auch von `seed_memory.py` und den Tests ohne Brief aufgerufen) keinen Brief kennt. Spätere Phasen ergänzen Spalten mit `ALTER TABLE ... ADD COLUMN` (Migration 002 ff.), nicht durch Neuaufbau. [ASSUMED: Entwurf; `RIGHT` als Spaltenname ist im bestehenden Schema bereits üblich und funktioniert]

### Muster 4: `Memory` auf `lotse.db` (API unverändert, D-19)
- `Memory(path_or_conn=DEFAULT_PATH)`: Pfad ⇒ `db.connect(path)`; Verbindung ⇒ teilen (der Kern übergibt seine). `DEFAULT_PATH` wird `DATA_DIR / "lotse.db"`.
- `add()` ruft **kein** `commit()` mehr (mit `isolation_level=None` autocommittet ein einzelnes `execute` ohnehin; innerhalb von `db.tx` läuft es in der offenen Transaktion). Statt `INSERT` ein `INSERT … ON CONFLICT(source_id, field) DO UPDATE SET wrong=excluded.wrong, right=excluded.right` ⇒ wiederholtes Speichern erzeugt keinen zweiten Eintrag (behebt den in CONCERNS genannten Retry-Fehler). Der Import nutzt `INSERT OR IGNORE` bzw. `DO NOTHING` (kein Überschreiben).
- `Memory.close()` ergänzen (siehe Fallstrick Windows-Dateisperren).
- `all()` liefert `SELECT *` weiter; zusätzliche Spalten stören `extractor.examples_block` nicht, der nur `letter_type`, `masked_text`, `field`, `wrong`, `right` und `id` liest.

### Muster 5: Seiten als getrennte Routen, Ergebnis als serverseitig gerendertes Fragment
- Drei Routen `/` (Brief hochladen), `/uebersicht`, `/lernen` mit gemeinsamem `base.html` und Navigation (`<nav aria-label="Hauptnavigation">`, aktueller Reiter mit `aria-current="page"`). Getrennte URLs funktionieren ohne JavaScript, sind testbar (ein `GET` je Reiter) und tastaturfreundlich. Kein WAI-ARIA-`tablist` nötig. [ASSUMED: Gestaltungsempfehlung]
- `POST /api/letters` liefert ein HTML-Fragment (`_result.html`, per Jinja2 gerendert, Autoescape an); `app.js` setzt es in den Ergebnisbereich. Damit gibt es genau einen Escaping-Ort, und der Test aus Erfolgskriterium 2 läuft durch den echten Weg. JSON-Fehler (4xx) bleiben JSON.
- Der Abschnitt „Baseline v0“ im Lern-Dashboard: `<iframe src="/baseline" title="Baseline v0">`, die Route liefert `dashboard/index.html` (von `viewer.py` erzeugt, git-ignoriert) wie das heutige `/dashboard`; fehlt die Datei, zeigt `learn.html` einen Leerzustand mit „python viewer.py ausführen“. Das heutige Einfügen eines Zurück-Links per `.replace("<body>", ...)` entfällt. [ASSUMED: iframe statt Include, weil die Seite eigene CSS-Variablen und ein vollständiges Dokument ist]

### Anti-Muster
- **Einwilligung im Browser entscheiden:** Das heutige UI sendet `consent` als JSON-Feld; der Server muss fehlende/ungültige Werte als „abgelehnt“ lesen (nie `default=True`).
- **Fachlogik oder SQL in `app.py`:** Muss für CLI/MCP neu geschrieben werden und widerspricht Erfolgskriterium 5; per AST-Test absichern.
- **LLM-Aufruf innerhalb von `db.tx`:** Hält die Schreibsperre Sekunden.
- **`executescript()` mit `isolation_level=None` ohne eigenes `BEGIN/COMMIT`:** keine Transaktion, DDL halb angewendet (siehe Verifikation).
- **Dual-Write „zur Sicherheit“:** Die alten Dateipfade (`data/results`, `data/ics`, Gold-Schreiben) entfallen im selben Schritt, in dem der DB-Pfad entsteht.

## Don't Hand-Roll

| Problem | Nicht bauen | Stattdessen | Warum |
|---------|-------------|-------------|-------|
| HTML-Escaping | `esc()` in Python **und** JS, `html.escape` an jeder Stelle | Jinja2 `Environment(autoescape=select_autoescape(["html"]))` | Vergessene Stelle = XSS; `select_autoescape` hat `default=False`, also nur für Endungen `html`, `htm`, `xml` an [CITED: jinja.palletsprojects.com/en/stable/api/#autoescaping] |
| Multipart-Parsing | eigener Parser | Rohkörper + Header/Query wie bisher | `cgi` ist ab Python 3.13 entfernt [ASSUMED]; `email`-Parser wäre Umweg |
| Atomares Speichern über mehrere Dateien | Lockdateien, Rename-Tricks | SQLite-Transaktion (`BEGIN IMMEDIATE` … `COMMIT`) | Genau das Problem „Triple-Write“ (CONCERNS) |
| Idempotenter Import | Vorabprüfung per Python-Schleife | `CREATE UNIQUE INDEX … WHERE`/`ON CONFLICT` + `INSERT OR IGNORE` | Von der Datenbank erzwungen, race-frei; lokal verifiziert |
| Schema-Versionierung | Alembic/ORM | `PRAGMA user_version` + nummerierte `.sql` (ca. 30 Zeilen) | Für 2–3 Tabellen ausreichend; Rollback inklusive `user_version` lokal verifiziert |
| Ähnlichkeitssuche | neues Embedding-System | bestehendes TF-IDF in `memory._rank` | D-19: Verhalten und Baseline-Zahlen bleiben vergleichbar |
| Kalender-Escaping | eigenes Zeichen-Escaping neu | `ics._escape` korrigieren (lose `\r`) und testen | Siehe Pitfall 8 |

**Kernaussage:** Die Phase besteht fast nur aus dem Verschieben vorhandener Logik hinter eine saubere Grenze. Neue Eigenentwicklung gehört nur in `db.py`, `core.py` und `import_memory.py`.

## Runtime State Inventory

Phase 1 ist teilweise Umbenennung/Umzug (Speicherort, Titel „BriefBuddy“ → „Behörden-Lotse“, Pilot entfernen). Alle fünf Kategorien:

| Kategorie | Gefunden | Erforderliche Aktion |
|-----------|----------|----------------------|
| Gespeicherte Daten | `data/memory.db`: Tabelle `corrections`, **11 Zeilen aus 8 Quell-Briefen**, `created_at` 2026-12-08T11:12:47 bis 11:23:04, Journalmodus `delete`. `data/results/*.json`: 6 Ergebnisse (Typen finanzamt, buergeramt, krankenkasse; alle `corrected: false`, 0 Korrekturen), `data/ics/*.ics`: 6 Dateien. `data/usage.jsonl` (Kostenprotokoll, 18 KB). `gold/letters.jsonl`: 12 Einträge (git-verfolgt). `runs/runs.jsonl`, `traces/` (Evaluation) | **Datenmigration** nur für `memory.db` (Import, `origin='legacy'`, `created_at` unverändert übernehmen). `data/results` und `data/ics` **nicht** importieren (Annahme A4, bestätigen); Dateien bleiben liegen (git-ignoriert) oder werden von Hand archiviert. `usage.jsonl` bleibt (A3). Gold/Evaluation bleiben unberührt |
| Live-Dienstkonfiguration | Keine bekannt: kein externer Dienst mit Konfiguration außerhalb von Git. Falls das Team den Pilot-MCP-Server als Custom Connector in claude.ai eingetragen hat, liegt diese Konfiguration in der claude.ai-Oberfläche (nicht prüfbar) [ASSUMED] | Team einmal fragen/prüfen; nach dem Entfernen ggf. Connector in claude.ai löschen (Handarbeit, keine Code-Aufgabe) |
| OS-registrierter Zustand | Geplante Aufgaben mit „lotse“/„briefbuddy“: **keine** [VERIFIED: `schtasks /query`, 2026-12-18]. Der Quellenabruf-Task entsteht erst in Phase 3 | Keine |
| Secrets / Umgebungsvariablen | `ANTHROPIC_API_KEY` bzw. `ant auth login` (Namen unverändert); `config.yaml` existiert lokal nicht (nur `config.example.yaml`) [VERIFIED: Dateisystem] | Keine Umbenennung nötig |
| Build-Artefakte / installierte Pakete | `__pycache__/services.cpython-314.pyc` und `mcp_server.cpython-314.pyc` (stale, aber Python importiert aus `__pycache__` ohne Quelle nicht); im `.venv` sind `mcp`, `uvicorn`, `httpx2` usw. installiert (aus dem Pilot) [VERIFIED: `ls`, `pip list`]; `dashboard/index.html` enthält zweimal „BriefBuddy“ (abgeleitete, git-ignorierte Datei) [VERIFIED: grep] | Nach der Umbenennung `python viewer.py --no-open` einmal ausführen (regeneriert die Seite); `.venv` kann bleiben (kein Schaden), Aufräumen optional; kein Eintrag in `requirements.txt` für `mcp` |

**Kanonische Frage:** Nachdem alle Dateien im Repo geändert sind, hält nur noch `data/` (git-ignoriert) alten Zustand, nämlich Ergebnis-JSON und `.ics` ohne Einwilligungsangabe. Diese Dateien enthalten maskierten Brieftext der Demo-Läufe vom 2026-12-08, für die nie eine Einwilligung abgefragt wurde. Empfehlung: nicht importieren, nicht weiter nutzen, vor der Demo `data/results` und `data/ics` löschen oder wegsichern (Entscheidung beim Team, siehe Offene Fragen).

## Pilot sichern und entfernen (FUND-01, D-13)

Arbeitsbaum zum Recherchezeitpunkt [VERIFIED: `git status`]: geändert `README.md`, `app.py`, `ics.py`, `viewer.py`; nicht verfolgt `mcp_server.py`, `requirements-mcp.txt`, `services.py`, `.codex/`, `.claude/`. Es gibt nur den Branch `main` (kein `pilot/residence`).

**Inhalt der nicht eingecheckten Änderungen** [VERIFIED: `git diff`]:
- `ics.py` und `viewer.py`: ausschließlich Umbenennung (`PRODID:-//Behoerden-Lotse//EN`, Titel „Behörden-Lotse“): gehört **nicht** zum Pilot und bleibt (D-14).
- `app.py`: Pilot (Import `from services import residence_route`, Route `/api/residence-route`, ein ganzes „Find your registration office“-Panel in `PAGE`, Vorlese-Funktion) **plus** Umbenennung und kleine UI-Änderungen (`large-text`-Umschalter).
- `README.md`: Kopf, „Pilot“ und „MCP feasibility“ (Quelle für `MCP.md`) plus Umbenennung.

**Ablauf (Entwurf, vom Planer als Aufgaben zu fassen):**
1. `git switch -c pilot/residence`; dann **nur explizit** hinzufügen: `git add README.md app.py ics.py viewer.py services.py mcp_server.py requirements-mcp.txt` (nie `git add -A`, damit `.codex/` und `.claude/` nicht in den Commit gelangen); committen. Beachte: `core.autocrlf=true` erzeugt LF→CRLF-Warnungen, harmlos. [VERIFIED: `git config core.autocrlf`]
2. `git switch main` (Arbeitsbaum ist danach sauber bezüglich der verfolgten Dateien).
3. **Vor** dem Umschreiben der README `.planning/research/MCP.md` auf Deutsch schreiben, Quelle: `git show pilot/residence:README.md` (Abschnitt „MCP feasibility“ mit Links Claude-Connectors, MCP Apps, PVOG-Suchdienst, Wohnsitzanmeldung, FIT-Connect) und `git show pilot/residence:mcp_server.py` (FastMCP, `stateless_http=True, json_response=True`, Port 8001, `ToolAnnotations(readOnlyHint=True, openWorldHint=False)`). STACK.md vermerkt: `mcp` steht inzwischen bei 2.3.0, der Pilot pinnte `mcp>=1.12,<2` (bei v2 neu prüfen). [VERIFIED: `mcp_server.py`, `requirements-mcp.txt`, STACK.md gelesen]
4. Auf `main` die Umbenennung zurückholen: `git checkout pilot/residence -- ics.py viewer.py` (enthalten nur Umbenennung). `app.py` und `README.md` auf `main` stehen auf dem eingecheckten Stand (BriefBuddy); `app.py` wird in der UI-Welle ohnehin ersetzt, die README auf Deutsch neu geschrieben.
5. Pilot-Entfernung als **eigener Commit** auf `main` mit Teststart davor und danach (PITFALLS 16). Prüfung per Test (`tests/test_pilot_removed.py`): Dateien `services.py`, `mcp_server.py`, `requirements-mcp.txt` fehlen; kein `*.py` außerhalb von `.venv`, `.planning`, `.codex`, `.claude` enthält `services`/`residence`/`Wohnsitz`/`mcp`; zusätzlich ein Skript-/Befehlsschritt `git show pilot/residence:services.py` (Branch existiert und enthält den Pilot).
6. Der Branch bleibt lokal; `git push -u origin pilot/residence` ist eine Teamentscheidung (nur auf Wunsch des Nutzers).

**Reihenfolge-Constraint:** Schritt 3 vor dem README-Umschreiben, sonst geht die MCP-Zusammenfassung nur noch über den Branch.

## Einwilligung: genaue Fehlerbeschreibung und Testmatrix (DATA-01 bis DATA-03)

**Was der Fehler tatsächlich ist** [VERIFIED: `correct.py`, `app.py`, `pipeline.py` gelesen]:
- `correct.py:28-36`: `apply_correction` hängt die Korrektur **vor** der Einwilligungsprüfung an `result["corrections"]` und setzt `result["corrected"] = True`; erst danach `if not consent: return result`. Zitat: `result["corrected"] = True` / `if not consent:` / `return result`.
- `app.py` (`_correct`, ca. Z. 131-144): `path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")` schreibt das Ergebnis samt `masked_text` und der Korrektur **unabhängig** von `consent` zurück, die Oberfläche meldet `'✓ Marked as corrected. Nothing stored (no consent).'` (Z. 370).
- `pipeline.py:46,60-62`: Jeder Lauf schreibt `"masked_text": masked` nach `RESULTS_DIR / f"{result['id']}.json"`, ohne dass irgendeine Einwilligung abgefragt wurde. Die Einwilligung wurde bisher nur für die Lernspeicherung gedacht (PITFALLS 4).

Der Memory-/Gold-Pfad schreibt ohne Einwilligung tatsächlich nichts (das zeigt der bestehende Test); der Fehler liegt in den **Ergebnisdateien**. Die Regression muss deshalb prüfen: ohne Einwilligung keine Zeile in `corrections`, kein Eintrag in `gold/letters.jsonl` (bleibt unverändert), kein `corrected_at`, **und** kein Brieftext in der Datenbank.

**Einwilligungsmatrix (parametrisierter Test, 8 Kombinationen):**

| send (a) | store (b) | learn (c) | Erwartung |
|----------|-----------|-----------|-----------|
| 0 | egal | egal | `ConsentError`; `llm.calls == []` (FakeLLM zeichnet Aufrufe auf); keine Zeile in `letter`/`corrections` |
| 1 | 0 | 0 | Ergebnis angezeigt; Zeile in `letter` nur mit Einwilligungsspalten, `masked_text`/`pred_json`/`explanation_text` NULL; keine Korrektur möglich |
| 1 | 0 | 1 | wird auf (c)=0 normalisiert (A1), Ergebnis wie oben |
| 1 | 1 | 0 | Text gespeichert, in der Übersicht sichtbar; `correct_letter` wirft/ignoriert: 0 Zeilen in `corrections` |
| 1 | 1 | 1 | Text gespeichert; Korrektur erzeugt genau eine `corrections`-Zeile (idempotent bei Wiederholung) |

**Zusatztests:**
- DATA-03 (stärkster Test): Brief mit erkennbaren personenbezogenen Mustern (Name nach „Herrn“, IBAN, Steuer-ID) hochladen, danach `PRAGMA wal_checkpoint(TRUNCATE)` und die Bytes von `lotse.db` (und, falls vorhanden, `lotse.db-wal`) lesen: keines der Rohmuster darf vorkommen. Für Bilder `ocr.read_letter` per `monkeypatch` ersetzen (FakeLLM kennt den Zweck `ocr` nicht und würde sonst `AssertionError` auslösen) und prüfen, dass die Foto-Bytes nirgends in der DB auftauchen.
- D-04: `gold/letters.jsonl` ist nach jedem Test byte-gleich (Hash vorher/nachher).
- Atomarität (Erfolgskriterium 3): Fehler **zwischen** zwei Schreibvorgängen erzwingen, z. B. `CREATE TEMP TRIGGER` bzw. regulären Test-Trigger `BEFORE UPDATE ON letter BEGIN SELECT RAISE(ABORT,'boom'); END;`, dann `correct_letter` aufrufen: `corrections` bleibt leer (Rollback). Dasselbe für den Import (Trigger, der bei der 6. Zeile abbricht ⇒ 0 importierte Zeilen).
- Serverseitiges Defaulting: ein `POST /api/letters` ohne Query-Parameter wird als `send=0` behandelt und mit 4xx abgewiesen.

## Common Pitfalls

### Pitfall 1: `executescript()` und Transaktionen
**Was schiefgeht:** `executescript()` führt bei offener Transaktion zuerst ein implizites `COMMIT` aus; ohne eigenes `BEGIN … COMMIT` im Skript ist die Migration nicht atomar. **Verifiziert:** Mit `isolation_level=None` und `executescript("BEGIN; CREATE TABLE b(x); PRAGMA user_version=2; INSERT INTO nope VALUES(1); COMMIT;")` bleibt nach dem Fehler `in_transaction == True`; erst ein explizites `ROLLBACK` stellt den Zustand her (`user_version` blieb 0, keine Tabelle). Die Python-Dokumentation bestätigt das implizite `COMMIT` bei `LEGACY_TRANSACTION_CONTROL` [CITED: docs.python.org/3/library/sqlite3.html]. **Vermeiden:** Runner wie in Muster 1 (Skript in `BEGIN IMMEDIATE … COMMIT` einwickeln, im Fehlerfall `ROLLBACK`). **Warnsignal:** `user_version` steht höher als die vorhandenen Tabellen.

### Pitfall 2: Pragmas gelten pro Verbindung
**Was schiefgeht:** `foreign_keys=ON` und `busy_timeout` gelten nur für die Verbindung; eine zweite Verbindung (z. B. aus einem Skript) ohne `db.connect()` ignoriert `ON DELETE CASCADE` und hängt bei Sperren. `journal_mode=WAL` bleibt dagegen in der Datei, lässt sich aber nicht innerhalb einer Transaktion setzen. **Vermeiden:** Es gibt nur `db.connect()`; ein Test prüft `PRAGMA foreign_keys` und `journal_mode` auf einer frischen Verbindung.

### Pitfall 3: Windows hält Dateien offen
**Was schiefgeht:** Nicht geschlossene Verbindungen halten `lotse.db`, `-wal` und `-shm` offen; pytest-Aufräumen von `tmp_path` und manuelles Löschen schlagen unter Windows dann fehl. `Memory` hat heute kein `close()`. **Vermeiden:** `Memory.close()` und `Lotse.close()`, Fixtures mit `yield` + `close()`, `conn.close()` in `finally`. [ASSUMED: übliches Windows-Verhalten; in dieser Sitzung nicht reproduziert]

### Pitfall 4: Der bestehende Test kodiert das verbotene Verhalten
**Was schiefgeht:** `test_correction_with_and_without_consent` (tests/test_offline.py) erwartet mit Einwilligung einen Gold-Eintrag (`entry["id"] == "user-abc"`). D-20 verbietet das automatische Gold-Schreiben. **Vermeiden:** Test umschreiben: Memory-Zeile ja, Gold-Datei unverändert, ohne Einwilligung nichts. Der Planer muss „alle 15 Tests laufen“ als „14 unverändert, 1 bewusst angepasst“ formulieren.

### Pitfall 5: Idempotenz-Schlüssel des Imports
**Was schiefgeht:** `corrections` hat keinen natürlichen Schlüssel; ein zweiter Lauf würde 11 weitere Zeilen anhängen. **Befund:** In den vorhandenen 11 Zeilen ist `(source_id, field)` eindeutig [VERIFIED: Zählung, höchste Häufigkeit 1]. **Vermeiden:** Eindeutiger Index auf `(source_id, field)` plus `INSERT OR IGNORE`; lokal verifiziert: zwei Läufe ⇒ 1 Zeile, `changes()` des zweiten Laufs = 0. Außerdem `created_at` aus der Quelle übernehmen (nicht `now()`): `reflection.recent_corrections` filtert nach `created_at` der letzten `--days` Tage; neue Zeitstempel würden Altbestand fälschlich als „neue Nutzerkorrekturen“ in die Regelableitung schleusen. **Warnsignal:** Zeilenzahl ändert sich beim zweiten Lauf.

### Pitfall 6: Der Import darf die Quelle nicht verändern
`sqlite3.connect("data/memory.db")` ändert im Journalmodus `delete` die Datei nicht, kann aber Folgedateien anlegen. Öffnen mit `file:…?mode=ro` (`Path.resolve().as_uri() + "?mode=ro"`, `uri=True`): lokal bestätigt, Schreibversuch scheitert mit „attempt to write a readonly database“. Pfad immer mit `resolve().as_uri()` bauen (Windows-Laufwerksbuchstaben). Fehlt die Datei, bricht das Skript mit klarer Meldung ab (keine leere `memory.db` anlegen).

### Pitfall 7: Test-Fixtures dürfen nicht an `data/memory.db` hängen
Die Datei ist git-ignoriert (`.gitignore:9: data/`) und auf anderen Rechnern anders oder nicht vorhanden. Der Import-Test erzeugt eine **synthetische** Alt-Datenbank mit dem alten Schema (Zitat unten) im `tmp_path`. Den echten Bestand prüft ein manueller Schritt (`SELECT COUNT(*)` = 11 nach dem Import auf dem Entwicklungsrechner).

### Pitfall 8: `ics.py` lässt ein loses `\r` durch
`_escape` ersetzt `\n`, aber nicht `\r` (`.replace("\n", r"\n")`). **Verifiziert:** `make_ics('2027-01-15','Pay\r\nATTENDEE:mailto:x@y.z','d')` liefert `SUMMARY:Pay\r\\nATTENDEE:mailto:x@y.z`, also ein rohes CR mitten in der Zeile. Weil `.ics` in dieser Phase erstmals aus Datenbankinhalt (Brief-/Modelltext) bei Abruf erzeugt wird, gehört die Korrektur (`\r\n` und `\r` zuerst zu `\n` normalisieren) und ein Test (PITFALLS 8) in diese Phase. Schweregrad niedrig bis mittel (lokale Einzelnutzer-Demo).

### Pitfall 9: `capture` verdrängt die Dateiauswahl
`<input type="file" accept="image/*,application/pdf" capture>` öffnet auf Handys häufig nur die Kamera, PDF- und Galerie-Auswahl entfallen [ASSUMED: Browserverhalten, nicht getestet]. Empfehlung bleibt D-09-konform: zwei Eingaben, „Foto aufnehmen“ (`accept="image/*" capture="environment"`) und „Datei wählen“ (`accept="image/*,application/pdf,.txt"`). Auf dem Laptop ist `capture` wirkungslos.

### Pitfall 10: Hochladen ohne Größenbegrenzung
`app._body()` liest `Content-Length` Bytes ohne Obergrenze; ein Foto oder ein beliebiger Körper lädt den Speicher voll. Obergrenze (z. B. 15 MB) und Antwort 413 einführen; fehlende/ungültige `Content-Length` ⇒ 411/400. Dateityp nur über Endung gegen `ALLOWED` prüfen (heutiges Muster) und der Temp-Datei **immer** per `finally` löschen (DATA-03).

### Pitfall 11: `usage.jsonl` und „keine JSONL-Dateien mehr“
Erfolgskriterium 3 sagt „keine Ergebnis-JSON- oder JSONL-Dateien“. `llm.log_usage` schreibt weiterhin `data/usage.jsonl` (Tokens/Kosten, kein Brieftext), ARCHITECTURE.md hält das ausdrücklich so fest. Der Prüftest muss auf `data/results/`, `data/ics/` und `gold/letters.jsonl` zielen und die `isolated`-Fixture bleibt für `llm.USAGE_PATH` zuständig (A3).

### Pitfall 12: FakeLLM kennt nur Gold-Briefe
`FakeLLM.__call__` sucht `next(e for e in self.gold if mask(e["text"])[:40] in content)` und wirft `StopIteration` bei unbekanntem Text; Zweck `ocr` löst `AssertionError` aus. Tests mit XSS-/PII-Briefen brauchen einen **eigenen Gold-Eintrag** (`{"id", "letter_type", "text", "gold": {sender, deadline, action}}`), dessen Felder das `<script>` enthalten. Der Offline-Modus der App (`--offline`) funktioniert ebenfalls nur für die Beispielbriefe; Phase 2 (DEMO-01) erweitert das.

### Pitfall 13: Inline-Skripte und -Stile verhindern eine strenge CSP
Als Härtung `Content-Security-Policy: default-src 'self'` samt `X-Content-Type-Options: nosniff` setzen. Das verlangt: kein Inline-`<script>`, kein `style="…"`-Attribut, keine Fonts/Skripte von fremden Hosts. Das heutige `PAGE` nutzt beides inline; die Vorlagen müssen von Anfang an dafür geschrieben werden.

### Pitfall 14: Kontrast der Präsentationsfarben
Gemessene WCAG-Kontrastverhältnisse [VERIFIED: lokal berechnet, Formel relative Luminanz]: Dunkel #26272B auf Hell #F7F6F2 = 13,8:1; Rot #B3131B auf Hell = 6,42:1; Weiß auf Rot = 6,94:1; Dunkel auf Rosa #F2B8B8 = 8,76:1; **Rot auf Rosa = 4,07:1 (unter 4,5:1 für Fließtext)**; **Rot auf Dunkel = 2,15:1 (unzureichend)**. Konsequenz: Rosa nur als Fläche mit dunklem Text, rote Schrift nur auf Hell/Weiß, kein roter Text auf Dunkel; Fokusring in Rot auf Hell (6,42:1, über den geforderten 3:1 für UI-Komponenten).

### Pitfall 15: Schrift Public Sans nicht von einem CDN laden
Ein Google-Fonts-Link sendet die IP an Dritte (Datenschutzprojekt) und scheitert im Offline-Modus der Demo (DEMO-01). Schrift lokal ausliefern. Public Sans steht unter der SIL Open Font License 1.1, Webfonts liegen im Repository `uswds/public-sans` unter `fonts/webfonts` (Dateiformate dort nicht geprüft) [CITED: github.com/uswds/public-sans]. Lizenztext (`OFL.txt`) mit ausliefern; Beschaffung der Dateien ist eine Ausführungsaufgabe mit Sichtprüfung (A7). Fallback-Schriftstapel `system-ui, "Segoe UI", sans-serif`, damit die Seite ohne Schriftdatei lesbar bleibt.

### Pitfall 16: CSRF auf den lokalen Server
Der Server bindet an `127.0.0.1` (D-22), aber jede im Browser des Nutzers geöffnete Webseite kann Anfragen an `http://127.0.0.1:8000` schicken. „Einfache“ Cross-Origin-POSTs (z. B. `text/plain`-Körper) lösen keinen Preflight aus und würden einen kostenpflichtigen Modellaufruf samt Speicherung auslösen (Antwort nicht lesbar). Billige Gegenmaßnahme: bei jedem `POST` einen eigenen Header (z. B. `X-Lotse: 1`, erzwingt Preflight) verlangen, den `Host`-Header gegen `127.0.0.1:<port>`/`localhost:<port>` prüfen (DNS-Rebinding) und `Origin`, falls vorhanden, gegen dieselbe Menge. [ASSUMED: Standardverhalten der Browser; nicht in dieser Sitzung getestet]

## Code Examples

### Zitierte bestehende Werte (Quelle der Wahrheit, gelesen in dieser Sitzung)
```python
# memory.py:18
DEFAULT_PATH = DATA_DIR / "memory.db"
# memory.py:20-29 (bestehendes Schema der Tabelle, die in lotse.db übernommen wird)
SCHEMA = """CREATE TABLE IF NOT EXISTS corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT,
    letter_type TEXT,
    masked_text TEXT NOT NULL,
    field TEXT NOT NULL,
    wrong TEXT,
    right TEXT,
    created_at TEXT NOT NULL
)"""
# extractor.py:15-16
FIELDS = ("sender", "deadline", "action")
LETTER_TYPES = ["finanzamt", "buergeramt", "krankenkasse", "rundfunkbeitrag", "jobcenter",
                "einwanderung", "other"]
# app.py:30
ALLOWED = {".txt", ".pdf", ".jpg", ".jpeg", ".png", ".webp"}
# pipeline.py:25-26 (entfallen)
RESULTS_DIR = DATA_DIR / "results"
ICS_DIR = DATA_DIR / "ics"
```
Verwendete Routen heute (Z. 69-105 `app.py`): `/`, `/api/info`, `/dashboard`, `/ics/<id>`, `POST /api/process`, `POST /api/correct`, Pilot `/api/residence-route`. [VERIFIED: `app.py` gelesen]

### Idempotenter Import (Entwurf, Verhalten lokal bestätigt)
```python
# import_memory.py
import sqlite3
from pathlib import Path
import db

def import_memory(conn, source_path):
    src = Path(source_path)
    if not src.exists():
        raise SystemExit(f"Keine {src}: nichts zu importieren.")
    ro = sqlite3.connect(src.resolve().as_uri() + "?mode=ro", uri=True)
    ro.row_factory = sqlite3.Row
    rows = ro.execute("SELECT source_id, letter_type, masked_text, field, wrong, right, created_at "
                      "FROM corrections ORDER BY id").fetchall()
    ro.close()
    before = conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]
    with db.tx(conn):                         # alles oder nichts
        for r in rows:
            conn.execute("INSERT OR IGNORE INTO corrections "
                         "(source_id, letter_type, masked_text, field, wrong, right, created_at, origin) "
                         "VALUES (?,?,?,?,?,?,?, 'legacy')", tuple(r))
    after = conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]
    return {"read": len(rows), "inserted": after - before, "skipped": len(rows) - (after - before)}
```
Dazu `--dry-run` (nur zählen). Ausgabe der Zähler als Beleg für „zweiter Lauf ändert nichts“.

### Jinja2-Umgebung (lokal mit 3.1.6 ausgeführt)
```python
from jinja2 import Environment, FileSystemLoader, select_autoescape
env = Environment(loader=FileSystemLoader(HERE / "web" / "templates"),
                  autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
```
Messung: `render(x="<script>alert(1)</script>", y='" onmouseover="x')` ergibt `<p>&lt;script&gt;alert(1)&lt;/script&gt;</p><a title="&#34; onmouseover=&#34;x">z</a>`; `from_string` mit derselben Umgebung escaped ebenfalls (`&lt;b&gt;`). Vorlagen für Fragmente müssen die Endung `.html` tragen (`_result.html`), sonst greift `select_autoescape` nicht. Kein `|safe`, kein `Markup()` auf Brief- oder Modellinhalt (D-21); ein Test sucht in `web/templates` nach `|safe` und `Markup(`.

### Statischer Handler (Entwurf, Whitelist statt `SimpleHTTPRequestHandler`)
```python
STATIC = HERE / "web" / "static"
def serve_static(handler, name):
    path = (STATIC / name).resolve()
    if not path.is_file() or not path.is_relative_to(STATIC.resolve()):   # kein Pfad-Traversal, kein Listing
        return handler._send(404, "not found", "text/plain; charset=utf-8")
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    handler._send(200, path.read_bytes(), ctype, {"Cache-Control": "no-cache"})
```

### Regressionstest Einwilligung (Entwurf)
```python
import pytest
from core import ConsentError

def test_send_refused_means_no_model_call_and_no_row(lotse, fake_llm, sample):
    with pytest.raises(ConsentError):
        lotse.start_letter(sample, send=False, store=True, learn=True)
    assert fake_llm.calls == []
    assert lotse.conn.execute("SELECT COUNT(*) FROM letter").fetchone()[0] == 0

def test_store_refused_keeps_no_text_anywhere(lotse, sample, tmp_db_path):
    r = lotse.start_letter(sample, send=True, store=False, learn=True)
    row = lotse.conn.execute("SELECT * FROM letter WHERE id=?", (r["id"],)).fetchone()
    assert row["masked_text"] is None and row["pred_json"] is None and row["consent_learn"] == 0
    lotse.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    assert b"Finanzamt" not in tmp_db_path.read_bytes()      # Beispielbrief-Inhalt, nie im DB-Abbild

def test_learn_refused_creates_no_correction(lotse, sample):
    r = lotse.start_letter(sample, send=True, store=True, learn=False)
    with pytest.raises(ConsentError):
        lotse.correct_letter(r["id"], "deadline", "2027-01-15")
    assert lotse.conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0
```

### Text-PDF für den `pypdf`-Test ohne zusätzliche Bibliothek (lokal mit pypdf 7.2.0 ausgeführt)
```python
def tiny_pdf(text):
    stream = f"BT /F1 12 Tf 50 750 Td ({text}) Tj ET".encode("latin-1")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = io.BytesIO(); out.write(b"%PDF-1.4\n"); offs = []
    for i, o in enumerate(objs, 1):
        offs.append(out.tell()); out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    x = out.tell(); out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for o in offs: out.write(b"%010d 00000 n \n" % o)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x))
    return out.getvalue()
# Messung: PdfReader(io.BytesIO(tiny_pdf("Finanzamt Berlin-Mitte bittet um Unterlagen bis zum 15.01.2027 einzureichen."))).pages[0].extract_text()
#          == 'Finanzamt Berlin-Mitte bittet um Unterlagen bis zum 15.01.2027 einzureichen.'   (>= MIN_PDF_TEXT = 50, kein Modellaufruf)
```

### Architekturtest „app.py ohne Fachlogik“ (Entwurf)
```python
import ast, re
from pathlib import Path

def test_app_has_no_sql_and_no_domain_imports():
    src = Path("app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
               {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not imported & {"sqlite3", "db", "memory", "extractor", "privacy", "ocr", "explainer", "pipeline", "correct"}
    assert not re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", src)
```

## State of the Art

| Alt | Neu | Wirkung |
|-----|-----|---------|
| `isolation_level` (Legacy-Transaktionssteuerung) | `autocommit`-Attribut seit Python 3.12 (PEP-249-konform, dort als empfohlen genannt) | Für diese Phase bleibt `isolation_level=None` mit eigenen `BEGIN/COMMIT` (D-17, lokal funktionsgeprüft auf 3.14.6); `autocommit=True` wäre gleichwertig und ist die dokumentierte Alternative [CITED: docs.python.org/3/library/sqlite3.html] |
| Inline-HTML-Strings in `app.py` | Jinja2-Vorlagen mit Autoescape | beseitigt die XSS-Klasse „vergessenes Escaping“ |
| Dateien (JSON/JSONL/ICS) als Ergebnisablage | eine SQLite-Datei, `.ics` bei Abruf | keine Divergenz zwischen Kopien |

**Veraltet:** `cgi` für Multipart (ab Python 3.13 entfernt, [ASSUMED]); `executescript` als Transaktionsersatz (siehe Pitfall 1).

## Annahmenprotokoll

| # | Annahme | Abschnitt | Risiko, falls falsch |
|---|---------|-----------|----------------------|
| A1 | Lernen (c) setzt Speichern (b) voraus, weil `corrections.masked_text NOT NULL` den Brieftext hält; ohne (b) wird (c) auf 0 normalisiert und die Oberfläche macht (c) von (b) abhängig | Muster 2/3, Matrix | Team will (c) ohne (b): Korrekturen müssten ohne Text auskommen, Few-Shot-Beispiele entfielen → Datenmodell und D-04 neu klären |
| A2 | Ohne (b) wird trotzdem eine Zeile in `letter` mit Einwilligungsspalten, Kosten und Zeitstempel angelegt, aber ohne Text/Vorhersage/Erklärung (D-03 verlangt gespeicherte Entscheidungen, D-04 „nur anzeigen“) | Muster 3 | Strengere Lesart „gar keine Zeile“: Entscheidungen wären nicht auditierbar; ggf. eigene `consent_log`-Tabelle ohne Brieffelder |
| A3 | `data/usage.jsonl` (Kosten, kein Text) bleibt eine Datei; Erfolgskriterium 3 meint Ergebnis-JSON/JSONL, nicht das Kostenprotokoll | Pitfall 11 | Prüfer liest „keine JSONL“ wörtlich: Kostenlog müsste in die DB (kleine Zusatzmigration) |
| A4 | `data/results/*.json` und `data/ics/*.ics` (6+6 Demo-Läufe ohne Einwilligungsangabe) werden nicht importiert | Runtime State | Team will sie als Beispiele zeigen: Import mit `consent_store=1`-Fiktion wäre eine Datenschutz-Behauptung ohne Grundlage |
| A5 | Zwei Upload-Eingaben („Foto aufnehmen“ / „Datei wählen“) statt einer mit `capture` | Pitfall 9 | Auf Handys fehlt sonst die PDF-/Galerie-Auswahl; Demo läuft am Laptop, geringes Risiko |
| A6 | Lokaler CSRF-/DNS-Rebinding-Schutz per Custom-Header und Host-Prüfung ist nötig | Pitfall 16 | Ohne: fremde Seite kann Modellaufrufe auslösen; Aufwand klein |
| A7 | Public-Sans-Webfonts aus `uswds/public-sans` (`fonts/webfonts`) lokal ausliefern; Format/Dateinamen nicht geprüft | Pitfall 15 | Dateien fehlen oder anderes Format: Systemschrift-Fallback greift, Optik weicht von den Folien ab |
| A8 | `STRICT`-Tabellen und partielle Indizes laufen auf jedem Python ≥ 3.12-Build (nur auf dem Entwicklungsrechner mit SQLite 3.50.4 geprüft) | Stack | Auf einem Rechner mit SQLite < 3.37 scheitert die Migration; mitigierbar durch `STRICT` weglassen |
| A9 | `pypdf`-Untergrenze `>=7.2,<8` statt `>=7.4,<8` (frisches Release, Legitimitäts-Warnung) | Standard Stack | Gering; wer 7.4 will, muss den `checkpoint:human-verify` abarbeiten |
| A10 | `/baseline` als `<iframe>` im Lern-Dashboard | Muster 5 | Optik/Höhe unschön auf dem Handy; Alternative: Link „Baseline v0 öffnen“ |
| A11 | `.ics`-Download nur für gespeicherte Briefe (`store=1`); bei „nur anzeigen“ kein Download | Offene Fragen | Nutzerin ohne (b) bekommt keinen Kalendereintrag; Alternative: `data:`-Link im Fragment |
| A12 | Gestaltung: getrennte Seiten mit Navigation statt Tab-Widget; Fragment-Rendering vom Server | Muster 5 | Rein gestalterisch, UI-Phase (UI-SPEC) kann abweichen |
| A13 | Eine geteilte Verbindung für `Lotse` und `Memory` genügt (Einzel-Thread-Server) | Muster 4 | Bei `ThreadingHTTPServer` (später) Verbindung je Anfrage |

## Open Questions (RESOLVED)

1. **Lernen ohne Speichern (A1)**
   - Bekannt: Das Gedächtnis speichert `masked_text` und braucht ihn für die TF-IDF-Suche; D-04 verbietet Brieftext ohne (b).
   - Unklar: Soll (c) ohne (b) in der Oberfläche überhaupt wählbar sein?
   - Empfehlung: (c) nur aktivierbar, wenn (b) gewählt; im Kern erzwungen und per CHECK abgesichert. Teamfrage vor der Planung kurz bestätigen.

   - **RESOLVED:** D-23 ((c) nur wählbar mit (b), im Kern und per Schema erzwungen).
2. **Zeile bei „nur anzeigen“ (A2)**
   - Empfehlung: Zeile mit Einwilligungsspalten ohne Inhalte (Schema erzwingt NULLs). In der Übersicht erscheinen nur Briefe mit `consent_store = 1`.

   - **RESOLVED:** D-26 (Zeile ohne Inhalte, Übersicht nur `consent_store = 1`).
3. **Kostenprotokoll und Ergebnisdateien (A3, A4)**
   - Empfehlung: `usage.jsonl` bleibt; `data/results` und `data/ics` werden nicht importiert und vor der Demo weggeräumt.

   - **RESOLVED:** A3 durch D-24 (Kostenprotokoll als Tabelle `usage` in `lotse.db`, `usage.jsonl` entfällt; Fehlerfall D-28); A4 durch D-27 (nicht importieren).
4. **`analysis.py --pilot` (liest `RESULTS_DIR`)**
   - Bekannt: Die Korrekturquote über echte Läufe stützt sich auf `corrected` in den Ergebnisdateien; D-04 speichert ohne (c) keine Korrektur mehr.
   - Empfehlung: `pilot_stats()` auf `letter`/`corrections` umstellen (Anzahl Briefe, Anteil mit eingewilligter Korrektur, mittlere Kosten/Sekunden aus `letter`); Kennzahl ausdrücklich nur für eingewilligte Briefe ausweisen. Der Bezug auf `RESULTS_DIR` entfällt, sonst bricht der Import `from pipeline import RESULTS_DIR` in `analysis.py` und `correct.py`.

   - **RESOLVED:** Empfehlung übernommen in den Plänen (`pilot_stats()` auf `letter`/`corrections`), siehe D-24.
5. **„Baseline v0“ ist englisch (D-08)**
   - Bekannt: `viewer.py` erzeugt eine englische Seite (Titel „Behörden-Lotse - evaluation“, „Field accuracy“, …).
   - Empfehlung: Beschriftungen in `viewer.py` ins Deutsche übersetzen (rein textlich, ca. 40 Strings); Schlüssel/Struktur unverändert lassen.

   - **RESOLVED:** D-08/D-11, umgesetzt in Plan 01-09 (`viewer.py` deutsch).
6. **STATE.md-Blocker „drei Einwilligungen oder eine“**
   - STATE.md führt das noch als offen; D-01 legt drei getrennte fest. Der Planer sollte den Blocker beim nächsten State-Update als erledigt vermerken.

   - **RESOLVED:** D-01 (drei getrennte Einwilligungen); Blocker wird in STATE.md als erledigt vermerkt.
7. **Branch `pilot/residence` pushen?** Teamentscheidung, nur auf Wunsch des Nutzers.
   - **RESOLVED:** D-13 (Branch `pilot/residence`, Commit `e12b7d6`, ist am 18.12.2026 angelegt und nach GitHub gepusht).

## Environment Availability

| Abhängigkeit | Benötigt für | Verfügbar | Version | Fallback |
|--------------|--------------|-----------|---------|----------|
| Python (venv) | alles | ✓ | 3.14.6 | — |
| SQLite (stdlib) | Datenbank, `STRICT`, WAL | ✓ | 3.50.4 | `STRICT` weglassen bei < 3.37 |
| pytest | Tests | ✓ | 9.2.0 | — |
| `jinja2` im Projekt-venv | Vorlagen | ✗ (installierbar, PyPI 3.1.6 erreichbar) | — | `pip install -r requirements.txt` nach Checkpoint |
| `pypdf` | PDF-Text | ✓ | 7.2.0 | — |
| git | Branch, Commits | ✓ | Repo vorhanden, `core.autocrlf=true` | — |
| Anthropic-API-Schlüssel / Netz | nur Live-Läufe | nicht benötigt für Tests (FakeLLM) | — | `python app.py --offline` für Beispielbriefe |
| Browser (Laptop; Handy optional) | manuelle Oberflächenprüfung | nicht prüfbar | — | Handy-Prüfung als manueller Check, nicht blockierend (Demo läuft am Laptop) |

**Fehlend ohne Fallback:** keine.
**Fehlend mit Fallback:** `jinja2` (Installation als erste Aufgabe der UI-Welle).

## Validation Architecture

### Test Framework
| Eigenschaft | Wert |
|-------------|------|
| Framework | pytest 9.2.0, Python 3.14.6 [VERIFIED: `pip list`] |
| Konfigurationsdatei | keine (`pytest.ini`/`pyproject.toml` fehlen); Pfad-Setup in `tests/conftest.py` (`sys.path.insert(0, ROOT)`) |
| Schnelllauf | `.venv\Scripts\python.exe -m pytest -q tests/test_db.py tests/test_consent.py tests/test_core.py -x` |
| Volllauf | `.venv\Scripts\python.exe -m pytest -q` (Ist: `15 passed` in ca. 18 s, vor allem wegen des scikit-learn-Imports) |

### Phase Requirements → Test Map

| Req / Kriterium | Verhalten | Testtyp | Automatisierter Befehl | Datei vorhanden? |
|-----------------|-----------|---------|------------------------|------------------|
| FUND-01 / SC1 | Pilotdateien fehlen; keine Pilot-Importe; Branch `pilot/residence` enthält `services.py`; App startet; Suite grün | Unit + Skript | `pytest -q tests/test_pilot_removed.py`; `git show pilot/residence:services.py` | ❌ Wave 0 |
| FUND-02 / SC3 | Nach `start_letter` entstehen keine Dateien außer `lotse.db*` (Verzeichnis-Snapshot vor/nachher), `gold/letters.jsonl` byte-gleich | Integration | `pytest -q tests/test_core.py::test_no_result_files_written` | ❌ Wave 0 |
| FUND-03 / SC3 | Migration von leer ⇒ `user_version == 1`; zweiter Lauf ändert nichts; fehlerhafte Migration rollt inkl. `user_version` zurück; Import: Zeilen, `origin='legacy'`, `created_at` erhalten, zweiter Lauf = 0 neue Zeilen | Unit | `pytest -q tests/test_db.py` | ❌ Wave 0 |
| FUND-04 / SC3 | Erzwungener Fehler zwischen zwei Schreibvorgängen hinterlässt keinen Teilzustand (Trigger-Injektion); Import atomar | Unit | `pytest -q tests/test_db.py::test_failed_save_is_rolled_back` | ❌ Wave 0 |
| FUND-05 / SC2 | Brief mit `<script>`/`"`-Zeichen erscheint als Text (`&lt;script&gt;`) im Ergebnis-Fragment und in der Übersicht; keine `\|safe`/`Markup(` in Vorlagen; kein Inline-Skript | Integration (HTTP gegen `HTTPServer(("127.0.0.1", 0), …)` im Thread) | `pytest -q tests/test_web.py` | ❌ Wave 0 |
| FUND-06 / SC2 | `GET /`, `/uebersicht`, `/lernen` ⇒ 200, `lang="de"`, Navigation mit „Brief hochladen“, „Behördenübersicht“, „Lern-Dashboard“; Leerzustände vorhanden; Fokus-/Kontrast manuell | Integration + manuell | `pytest -q tests/test_web.py::test_three_tabs_in_german` | ❌ Wave 0 |
| FUND-07 / SC5 | `Lotse.start_letter` ohne Server liefert dasselbe Ergebnis wie `POST /api/letters` (Felder außer `id`, `created_at`, `seconds` gleich); `app.py` ohne SQL und Fachlogik-Importe (AST) | Integration + Architektur | `pytest -q tests/test_core.py::test_core_matches_web tests/test_core.py::test_app_has_no_sql_and_no_domain_imports` | ❌ Wave 0 |
| DATA-01 / SC4 | `learn=0` ⇒ keine `corrections`-Zeile, kein Gold-Eintrag; angepasster alter Test | Unit | `pytest -q tests/test_consent.py tests/test_offline.py::test_correction_with_and_without_consent` | ❌ Wave 0 (Test wird umgeschrieben) |
| DATA-02 / SC4 | Einwilligungsmatrix (5 Zeilen/8 Kombinationen), `send=0` ⇒ `llm.calls == []`, serverseitiges Defaulting | Unit | `pytest -q tests/test_consent.py` | ❌ Wave 0 |
| DATA-03 / SC4 | Rohmuster (Name, IBAN, Steuer-ID) in keinem Byte von `lotse.db`/`-wal`; Foto-Bytes nirgends; Temp-Datei gelöscht | Integration | `pytest -q tests/test_consent.py::test_no_unmasked_text_in_db_bytes` | ❌ Wave 0 |
| `ics` (Pitfall 8) | `\r\nATTENDEE:` erzeugt kein neues Feld | Unit | `pytest -q tests/test_offline.py::test_ics_no_injection` | ❌ Wave 0 |
| `pypdf` (D-16) | Text-PDF wird ohne Modellaufruf gelesen | Unit | `pytest -q tests/test_offline.py::test_pdf_text_layer_read_locally` | ❌ Wave 0 |

**Nur manuell (mit Begründung):** Optik gegen die Präsentation (D-07), Tastaturbedienung und sichtbarer Fokus, Handy-Ansicht und Kamera-Upload (D-09), Echt-Lauf mit API-Schlüssel (kostet Geld, nicht reproduzierbar). `human_verify_mode` ist `end-of-phase`: eine gebündelte Sichtprüfung am Phasenende.

### Sampling Rate
- **Pro Task-Commit:** Schnelllauf der berührten Testdateien (unter 30 s).
- **Pro Welle:** Volllauf `pytest -q`.
- **Phasen-Gate:** Volllauf grün, `git show pilot/residence:services.py` erfolgreich, manuelle Sichtprüfung der drei Reiter vor `/gsd-verify-work`.

### Wave 0 Lücken
- [ ] `tests/test_db.py`: Migration, Idempotenz, Rollback, Import (synthetische Alt-DB), Atomarität
- [ ] `tests/test_consent.py`: Matrix, DB-Bytes, Defaulting
- [ ] `tests/test_core.py`: Kern ohne Server, Gleichheit mit Web, keine Dateien, AST-Architekturtest
- [ ] `tests/test_web.py`: Reiter, Escaping, Leerzustände, Eingabeprüfung (Größe, Typ, Header)
- [ ] `tests/test_pilot_removed.py`: Dateien und Referenzen
- [ ] `tests/conftest.py`: Fixtures `lotse` (frische `tmp_path`-DB, FakeLLM, `close()`), Alt-DB-Fabrik, Erweiterung der `isolated`-Fixture um `db`-Pfad; eigener Gold-Eintrag für XSS-/PII-Briefe
- [ ] `tests/test_offline.py`: `test_correction_with_and_without_consent` umschreiben (Pitfall 4), ICS-Injection und PDF-Test ergänzen
- [ ] Installation: `pip install -r requirements.txt` (jinja2) nach `checkpoint:human-verify`

## Security Domain

(`security_enforcement` ist `true`, ASVS-Stufe 1, Blockade bei `high`.)

### Anwendbare ASVS-Kategorien

| ASVS-Kategorie | Gilt | Standardkontrolle |
|----------------|------|-------------------|
| V2 Authentifizierung | nein (lokale Einzelnutzer-Demo, D-22; Zugriffsschutz = v2) | — |
| V3 Sitzungsverwaltung | nein | — |
| V4 Zugriffskontrolle | eingeschränkt | Bindung an `127.0.0.1`; Host-/Origin-Prüfung (Pitfall 16) |
| V5 Eingabevalidierung und Ausgabekodierung | **ja** | Jinja2-Autoescape; Dateityp-Whitelist `ALLOWED`; Größenlimit; Feld-Whitelist `FIELDS`; ID-Format `[0-9a-f]{10}`; parametrisierte SQL-Abfragen |
| V6 Kryptografie | nein | — |
| V7 Fehlerbehandlung | ja (gering) | Fehlermeldungen heute mit `type(exc).__name__` in der Antwort; für lokale Demo vertretbar, in Vorlagen nur escaped anzeigen |
| V8 Datenschutz | **ja** | Einwilligungsmatrix, Schema-CHECKs, nur geschwärzter Text, Temp-Datei-Löschung |
| V12 Dateien/Ressourcen | ja | Upload-Typ/Größe, Temp-Datei in `finally` löschen, statische Auslieferung per Whitelist ohne Pfad-Traversal |
| V13 API | ja | Custom-Header-Pflicht für `POST`, Methoden-/Pfad-Tabelle |
| V14 Konfiguration | ja | CSP `default-src 'self'`, `nosniff`, keine Fremd-CDNs, keine Geheimnisse im Repo (`config.yaml`, `data/` ignoriert) |

### Bekannte Bedrohungsmuster

| Muster | STRIDE | Standardgegenmaßnahme |
|--------|--------|-----------------------|
| Gespeichertes XSS über Brieftext/Modellausgabe in Übersicht und Ergebnis | Tampering / Information Disclosure | Jinja2-Autoescape, kein `\|safe`, strenge CSP, Test mit `<script>` |
| Einwilligung wird umgangen (Client sendet `consent`, Server vertraut) | Repudiation / Information Disclosure | serverseitige Prüfung vor Modellaufruf und Schreiben, CHECK/Trigger im Schema, Default „abgelehnt“ |
| Brieftext trotz Ablehnung in der DB | Information Disclosure | CHECK `consent_store = 1 OR (… IS NULL)`, Byte-Test auf DB und WAL |
| CSRF/DNS-Rebinding gegen `127.0.0.1` | Spoofing / Elevation | Custom-Header, Host-/Origin-Prüfung |
| Pfad-Traversal über Static/ICS/Beispielbrief-Parameter | Tampering | `resolve().is_relative_to()`, `Path(x).name` (bestehendes Muster für `X-Sample`), ID-Regex |
| Speichererschöpfung durch große Uploads | Denial of Service | Größenlimit mit 413 |
| ICS-Feldeinschleusung | Tampering | `\r`/`\n` normalisieren, Test |
| SQL-Injection | Tampering | ausschließlich parametrisierte Abfragen; Test, der `f"…{"`-SQL in `core.py`/`db.py` per grep ausschließt |

## Sources

### Primary (HIGH)
- Lokaler Code und Dateien dieser Sitzung (gelesen): `app.py`, `pipeline.py`, `memory.py`, `correct.py`, `config.py`, `harness.py`, `ics.py`, `ocr.py`, `explainer.py`, `llm.py`, `extractor.py`, `privacy.py`, `viewer.py`, `analysis.py`, `seed_memory.py`, `services.py`, `mcp_server.py`, `requirements*.txt`, `.gitignore`, `tests/conftest.py`, `tests/test_offline.py`, `.planning/config.json`
- Lokale Messungen 2026-12-18 (Python 3.14.6, SQLite 3.50.4, Windows 11): `pytest -q` = `15 passed`; Transaktions-/`user_version`-/`executescript`-/Partial-Index-/`CHECK`-Experimente; Jinja2-3.1.6-Autoescape (Element- und Attributkontext); `pypdf` 7.2.0 auf handgeschriebenem Text-PDF; Read-only-Öffnen von `memory.db` (11 Zeilen); `schtasks`-Abfrage; WCAG-Kontrastberechnung
- PyPI JSON-API (jinja2 3.1.6, markupsafe 3.0.4, pypdf 7.2.0/7.4.1 mit Veröffentlichungsdaten) und `pip index versions jinja2`
- `gsd-tools query package-legitimacy check --ecosystem pypi jinja2 markupsafe pypdf`
- `.planning/research/ARCHITECTURE.md`, `STACK.md`, `PITFALLS.md`, `.planning/codebase/CONCERNS.md`, `TESTING.md`, `REQUIREMENTS.md`, `STATE.md`, `01-CONTEXT.md`

### Secondary (MEDIUM)
- [Python-Dokumentation sqlite3](https://docs.python.org/3/library/sqlite3.html): `autocommit`, `isolation_level`, `executescript` (Abschnitt „Transaction control“ nur teilweise abgerufen)
- [Jinja-Dokumentation: Autoescaping](https://jinja.palletsprojects.com/en/stable/api/#autoescaping): `select_autoescape`-Defaults (der `|safe`-Abschnitt war nicht abgerufen)
- [uswds/public-sans](https://github.com/uswds/public-sans): Lizenz SIL OFL 1.1, Webfonts unter `fonts/webfonts`

### Tertiary (LOW, siehe Annahmenprotokoll)
- Browserverhalten von `capture` auf Handys, CSRF-Verhalten einfacher Cross-Origin-POSTs, Entfernung von `cgi` in Python 3.13, Windows-Dateisperren bei offenen SQLite-Verbindungen (Trainingswissen, nicht in dieser Sitzung geprüft)

## Metadata

**Konfidenz-Aufschlüsselung:**
- Standard Stack: HOCH, Versionen und Verhalten lokal geprüft; drei SUS-Verdikte sind Werkzeug-Artefakte (fehlende PyPI-Downloadzahlen), Checkpoint trotzdem Pflicht
- Architektur: HOCH für Datenbank/Kern/Transaktionen (ausgeführt), MITTEL für Oberflächenaufbau (Gestaltungsempfehlung)
- Pitfalls: HOCH für Einwilligungsfehler, Test-Konflikt, Import und `ics` (am Code belegt), MITTEL für Browser-/Windows-Verhalten (Annahmen)

**Recherchedatum:** 2026-12-18
**Gültig bis:** ca. 2027-01-17 (30 Tage; die Stack-Aussagen sind stabil, Release-Stände von `pypdf` und Paketverdikten vor Installation erneut prüfen)
