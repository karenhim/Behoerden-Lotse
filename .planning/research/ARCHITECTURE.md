# Architektur: Behörden-Lotse (Berlin, BAföG)

**Domäne:** Lokale Python-Web-App, die einen Brief über Behörde und Ziel in einen quellengestützten BAföG-Fahrplan einordnet, mit geplantem Quellenabruf und Lernschleife
**Recherchiert:** 2026-12-18
**Konfidenz:** HOCH für alles, was aus dem vorhandenen Code folgt (gelesen: `app.py`, `pipeline.py`, `memory.py`, `correct.py`, `harness.py`, `reflection.py`, `sweep.py`, `extractor.py`, `llm.py`, `ocr.py`, `tests/conftest.py`). MITTEL für Fachliches zu Berliner Stellen und zum Terminplaner unter Windows. Dafür wurde kein Web-Zugriff genutzt, das gehört in die Phasenrecherche.

## Kernaussagen

1. **Eine Datei, `data/lotse.db`, ersetzt `data/results/*.json`, `data/ics/`, `gold/letters.jsonl` (als Schreibziel) und die getrennte `memory.db`.** `memory.py` behält seine API und läuft auf derselben Datei weiter, damit `sweep.py`, `reflection.py` und die 15 Tests nicht neu geschrieben werden müssen.
2. **Ein neues Modul `core.py` ist die einzige Stelle mit Anwendungslogik und Transaktionen.** `app.py` (HTTP), `mcp_server.py` (später) und CLI-Skripte sind dünne Adapter darüber. Das ist die MCP-Naht, und sie ist billig, weil `pipeline.process` dieses Muster schon vorlebt.
3. **Der Lernfluss ist eine Folge von Checkpoints, die nacheinander bestätigt werden** (Zusammenfassung → Behörde → Ziel → Meilenstein). Jeder Vorschlag hängt von der bestätigten Antwort davor ab. Jede aufgelöste Zeile der Tabelle `checkpoint` ist ein Lernereignis. Das ersetzt Triple-Write (SQLite + JSONL + JSON) durch **eine Transaktion**.
4. **Der Quellenabruf ist ein eigenes Skript (`fetch_sources.py`) ohne LLM und ohne Import von `core.py`.** Es teilt mit der App nur die Datenbank. Das Skript schreibt `pending`-Schnappschüsse, das Team gibt sie im Lern-Dashboard frei. Erst freigegebene Schnappschüsse zählen für Prüfungen.
5. **Die Prüfung gegen die Quelle ist deterministisch.** Jeder Schritt der Vorlage hat ein `source_quote`. Der Code prüft, ob das Zitat im freigegebenen Schnappschuss vorkommt. Das LLM wählt nur eine ID aus einer Enum-Liste und wird nie als Quelle benutzt.
6. **Reihenfolge:** Schema und Seeds zuerst. Dann laufen drei Stränge parallel: A) Web-Shell und Brief-Fluss, B) Fetcher und Freigabe, C) Inhalte (Behördenliste, Vorlage, Gold-Briefe). Der Demo-Schnitt ist A plus gelesene Seeds aus C. Strang B kann als Erstes gestrichen werden, ist aber der stärkste Beleg für „automatisiert“.

---

## Empfohlene Architektur

### Systemüberblick

```
 Browser (web/*.html|js|css)        Claude Desktop (später)        Terminplaner / Start-Nachholung
        |                                   |                                   |
        v                                   v                                   v
 +-------------+                    +---------------+                  +------------------+
 |  app.py     |                    | mcp_server.py |                  | fetch_sources.py |
 |  HTTP-      |                    |  (FastMCP)    |                  |  (CLI, kein LLM) |
 |  Adapter    |                    |  Adapter      |                  +--------+---------+
 +------+------+                    +-------+-------+                           |
        |        gleiche Funktionen         |                                   |
        +----------------+------------------+                                   |
                         v                                                      v
                  +--------------+                                      +--------------+
                  |   core.py    |  Use-Cases, Transaktionsgrenze       |  sources.py  |
                  +--+--+--+--+--+                                      | (Normalisieren, Diff, 
                     |  |  |  |                                         |  Freigabe, Zitat-Check)
        +------------+  |  |  +-----------------+                       +------+-------+
        v               v  v                    v                              |
 +-------------+  +---------+ +-----------+ +------------+                     |
 | pipeline.py |  |match.py | |learning.py| | catalog.py |                     |
 | analyze()   |  |Vorschl. | |Checkpoint,| | Seed laden,|                     |
 | ocr/privacy |  |Ziel,    | |Einwilligung| | Behörden-  |                     |
 | extractor/  |  |Meilenst.| |Statistik  | | Alias      |                     |
 | explainer   |  +----+----+ +-----+-----+ +-----+------+                     |
 +------+------+       |            |             |                            |
        |              +------------+-------------+----------------------------+
        v                           v
   llm.py (Anthropic)         db.py  (Verbindung, WAL, Schema, Migration, tx())
   memory.py (liest/schreibt        |
   `corrections` in lotse.db)       v
                              data/lotse.db   (+ data/snapshots/ für PDF-Rohdaten)

 Dateien bleiben Dateien:  seed/*.json (Git, Review)   gold/*.jsonl (Git)
                           traces/, runs/ (Evaluationsausgabe, reproduzierbar)
                           data/usage.jsonl (Kostenlog, append-only)
```

**Regel für die Abhängigkeitsrichtung:** `db` ← `catalog`, `sources`, `learning` ← `match` ← `core` ← `app` / `mcp_server` / CLI. Nichts importiert nach rechts oder oben. `fetch_sources.py` importiert nur `sources` und `db`. Ein Test prüft das per `grep` auf Importe, denn so wird die MCP-Naht nicht still unterlaufen.

### Komponentengrenzen

| Komponente | Verantwortung | Spricht mit | Neu / geändert |
|---|---|---|---|
| `app.py` | HTTP-Routing (Tabelle statt `if`-Kette), Eingabe prüfen, Temp-Upload anlegen und löschen, `CoreError` auf 4xx abbilden, statische Dateien aus `web/` ausliefern (Allowlist, kein Pfad-Traversal). **Keine Fachlogik, kein SQL.** | `core` | geändert; 190 Zeilen HTML/JS raus, Pilot raus |
| `web/` | `index.html`, `app.js`, `style.css`, deutsche Texte, drei Tabs. Keine Build-Pipeline, nur ES-Module oder ein Skript je Tab. | `app.py` per JSON | neu |
| `core.py` | Use-Cases als Funktionen oder Methoden einer Klasse `Lotse(conn, llm)`: `start_letter`, `resolve_checkpoint`, `overview`, `tick_milestone`, `report_wrong_mapping`, `dashboard`, `list_pending_sources`, `review_snapshot`. Gibt nur JSON-fähige `dict`/`list` zurück, wirft `CoreError(code, msg)`. Besitzt **alle** Schreib-Transaktionen. | `pipeline`, `match`, `learning`, `catalog`, `sources`, `db` | neu |
| `pipeline.py` | `analyze(path, harness, llm, memory, lang)`: lesen → maskieren → extrahieren → erklären. **Kein Dateischreiben, kein Kalender.** `process()` bleibt als Alt-Wrapper für CLI und Tests und schreibt noch Dateien, bis die Tests migriert sind. | `ocr`, `privacy`, `extractor`, `explainer`, `memory` | geändert (Aufteilung) |
| `match.py` | Schlägt Behörde, Ziel und Meilenstein vor. Gibt `{value, proposed_by, confidence, evidence}` zurück. Alias-Treffer zuerst, LLM nur als Fallback, dann Meilenstein-Auswahl. Nutzt Enum-Schemas aus dem Katalog. | `catalog`, `llm`, `sources` (Zitat-Check) | neu |
| `catalog.py` | Seeds idempotent laden (`seed/*.json` → Tabellen), Alias-Normalisierung, Abfragen auf Behörde / Zieltyp / Vorlage, Instanziierung der Meilensteine für ein neues Ziel. | `db` | neu |
| `learning.py` | **Einzige** Stelle für Einwilligung und Lernereignisse: `open_checkpoint`, `resolve_checkpoint` (setzt Ergebnis, schreibt `corrections` bei Korrektur, löscht Zeilen ohne Einwilligung), `accuracy(...)`, `history(...)`, `export_gold_candidates()`. | `db`, `memory` | neu |
| `memory.py` | Unverändert nach außen (`add`, `all`, `count`, `search`, `Memory(path)`), zusätzlich `Memory(conn=...)`. Tabelle `corrections` liegt in `lotse.db`. | `db` | geändert (klein) |
| `correct.py` | Wird zum dünnen CLI über `learning.resolve_checkpoint`. Der alte Pfad `apply_correction(result, ...)` bleibt, bis `tests/test_offline.py` umgezogen ist, ruft aber die Einwilligungsprüfung zuerst auf (Bugfix). | `learning` | geändert |
| `sources.py` | Quellenlogik **ohne Netz**: Text normalisieren (HTML → Text per `html.parser`, PDF per `pypdf`), Hash, Unified Diff, `record_fetch`, `approve(snapshot_id)`, `reject(...)`, `quote_present(template, snapshot)`, `stale_steps()`. | `db` | neu |
| `fetch_sources.py` | CLI. Für jede fällige Quelle: Allowlist, `robots.txt`, bedingtes GET (ETag / If-Modified-Since), Größenlimit, Timeout, ein Aufruf pro Quelle, identifizierender User-Agent. Schreibt über `sources.record_fetch`. Optionen: `--if-due`, `--now`, `--source ID`, `--fixture DIR` (Demo und Tests, kein Netz). | `sources`, `db` | neu |
| `db.py` | `connect()` (WAL, `foreign_keys=ON`, `busy_timeout=5000`, `row_factory`), `tx(conn)` als Kontextmanager, `PRAGMA user_version`-Migrationen als Liste von SQL-Schritten. | SQLite | neu |
| `ics.py` | `make_ics` bleibt. Die Datei wird **bei Abruf aus der Karte erzeugt** (`GET /ics/<card_id>`), nicht beim Upload gespeichert. Das behebt „Kalendereintrag behält das alte Datum nach Korrektur“. | `core` | geändert (Aufruf) |
| `viewer.py`, `sweep.py`, `grader.py`, `reflection.py`, `harness.py`, `analysis.py`, `compare.py` | Evaluationsstrang. Bleibt Dateien (`traces/`, `runs/`). Das Lern-Dashboard verlinkt die statische Seite weiter (`/eval`). | `llm`, `memory`, `gold/` | unverändert bis Phase 4 |
| `services.py`, Residenz-Teile in `app.py`, `requirements-mcp.txt` | **Entfernen.** Vorher als Branch sichern (siehe Build-Reihenfolge, Schritt 0). | | entfällt |
| `mcp_server.py` | Später: schmaler FastMCP-Adapter auf `core`. | `core` | später neu |

### Dateistruktur

```
BriefBuddy/
├── app.py  core.py  db.py  catalog.py  match.py  learning.py  sources.py  fetch_sources.py
├── pipeline.py  ocr.py  privacy.py  extractor.py  explainer.py  llm.py  memory.py  correct.py ...
├── web/              # index.html, app.js (oder views/*.js je Tab), style.css
├── seed/             # behoerden.json, bafoeg_berlin.json (Zieltyp + Vorlage), sources.json, allowed_domains.json
├── gold/             # letters.jsonl (alt), bafoeg_berlin.jsonl (neu: Behörde/Ziel/Meilenstein + split dev|holdout)
├── data/             # lotse.db, snapshots/, usage.jsonl  (git-ignoriert)
└── tests/            # + test_db.py, test_core_flow.py, test_sources.py, test_consent.py
```

Die flache Struktur bleibt bewusst (Konvention des Repos). Neun neue Module sind kein Grund für ein Paket. Wenn es zehn werden, ist `lotse/` als Paket vertretbar, aber nicht vor dem 05.01.

---

## Datenmodell (eine SQLite-Datei)

Leitlinien: Katalog-IDs sind lesbare Slugs (`TEXT`), Instanzen haben `INTEGER`-Schlüssel, nur `letter.id` bleibt der bestehende 10-stellige Hex-String. Zeitstempel als ISO-Text wie im Bestand. Kein `user_id`: Ein Ziel **ist** der Fall. Falls später Mehrbenutzer kommen, wird `goal.user_id` die einzige neue Spalte, weil alles Weitere an `goal` hängt.

```sql
-- ===== Katalog (Seed, idempotent per ON CONFLICT DO UPDATE aus seed/*.json) =====
CREATE TABLE behoerde (
  id TEXT PRIMARY KEY,                       -- 'studierendenwerk-berlin', 'nicht-in-der-liste'
  name TEXT NOT NULL,
  jurisdiction TEXT NOT NULL DEFAULT 'Berlin',
  url TEXT,
  is_fallback INTEGER NOT NULL DEFAULT 0     -- 1 = "Nicht in der Liste"
);
CREATE TABLE behoerde_alias (
  id INTEGER PRIMARY KEY,
  behoerde_id TEXT NOT NULL REFERENCES behoerde(id) ON DELETE CASCADE,
  alias TEXT NOT NULL,
  alias_norm TEXT NOT NULL UNIQUE            -- casefold, ohne Satzzeichen/Mehrfach-Leerzeichen
);
CREATE TABLE goal_type (
  id TEXT PRIMARY KEY,                       -- 'bafoeg-berlin'
  title TEXT NOT NULL,
  behoerde_id TEXT NOT NULL REFERENCES behoerde(id)   -- zuständige Stelle
);

-- ===== Quellen =====
CREATE TABLE allowed_domain (domain TEXT PRIMARY KEY, note TEXT);
CREATE TABLE source (
  id INTEGER PRIMARY KEY,
  url TEXT NOT NULL UNIQUE,
  title TEXT,
  kind TEXT NOT NULL CHECK (kind IN ('html','pdf')),
  interval_days INTEGER NOT NULL DEFAULT 7,
  active INTEGER NOT NULL DEFAULT 1,
  last_checked_at TEXT, last_status TEXT,    -- 'ok' | 'unchanged' | 'blocked_robots' | 'http_404' | 'error:...'
  fail_count INTEGER NOT NULL DEFAULT 0,
  etag TEXT, last_modified TEXT
);
CREATE TABLE source_snapshot (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL REFERENCES source(id) ON DELETE CASCADE,
  fetched_at TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  text TEXT NOT NULL,                        -- normalisierter Text; hierauf laufen Zitat-Checks
  raw_path TEXT,                             -- PDF-Original unter data/snapshots/<hash>.pdf
  diff_text TEXT,                            -- Diff gegen den letzten freigegebenen Schnappschuss
  status TEXT NOT NULL CHECK (status IN ('pending','approved','rejected','superseded')),
  reviewed_at TEXT, review_note TEXT,
  UNIQUE (source_id, content_hash)           -- derselbe Inhalt wird nie doppelt angelegt
);
-- "aktuell" = jüngster Schnappschuss mit status='approved' (View v_source_current, kein Zeiger, kein Zyklus)

-- ===== Vorlage (kuratiert; Änderung nur per Seed-Review oder Dashboard-Freigabe) =====
CREATE TABLE milestone_template (
  id TEXT PRIMARY KEY,                       -- 'bafoeg-antrag-stellen'
  goal_type_id TEXT NOT NULL REFERENCES goal_type(id),
  position INTEGER NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  deadline_hint TEXT,                        -- Freitext aus der Quelle, KEIN berechnetes Datum
  source_id INTEGER NOT NULL REFERENCES source(id),
  source_quote TEXT NOT NULL,                -- wörtliches Zitat, Anker für die Prüfung
  UNIQUE (goal_type_id, position)
);

-- ===== Fall =====
CREATE TABLE goal (                          -- Ziel = Fall
  id INTEGER PRIMARY KEY,
  goal_type_id TEXT NOT NULL REFERENCES goal_type(id),
  behoerde_id TEXT NOT NULL REFERENCES behoerde(id),
  title TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','done','archived')),
  created_at TEXT NOT NULL
);
CREATE TABLE milestone (                     -- Kopie der Vorlage je Ziel; Titel als Schnappschuss
  id INTEGER PRIMARY KEY,
  goal_id INTEGER NOT NULL REFERENCES goal(id) ON DELETE CASCADE,
  template_id TEXT NOT NULL REFERENCES milestone_template(id),
  position INTEGER NOT NULL,
  title TEXT NOT NULL,
  done_at TEXT,                              -- NULL = offen; Abhaken und Rückgängig = setzen / leeren
  UNIQUE (goal_id, template_id)
);

-- ===== Brief (KI-Lauf, Arbeitskopie) und Briefkarte (Besitz der Nutzerin) =====
CREATE TABLE letter (
  id TEXT PRIMARY KEY,                       -- 10 Hex wie bisher
  created_at TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('proposed','confirmed','abandoned')),
  consent_learning INTEGER NOT NULL CHECK (consent_learning IN (0,1)),   -- beim Upload gewählt
  harness_version TEXT NOT NULL,
  letter_type TEXT,
  masked_text TEXT,                          -- Arbeitskopie; wird bei Bestätigung ohne Einwilligung auf NULL gesetzt
  pred_json TEXT NOT NULL, conf_json TEXT NOT NULL,
  explanation_text TEXT, explanation_label TEXT,
  examples_json TEXT, over_token_cap INTEGER,
  tokens INTEGER, cost_eur REAL, seconds REAL
);
CREATE TABLE card (                          -- Briefkarte; überlebt das Löschen des Lern-Materials
  id INTEGER PRIMARY KEY,
  letter_id TEXT REFERENCES letter(id) ON DELETE SET NULL,
  goal_id INTEGER REFERENCES goal(id),       -- NULL = "Nicht zugeordnet" (Behörde nicht in der Liste)
  milestone_id INTEGER REFERENCES milestone(id),
  sender TEXT NOT NULL, deadline TEXT, action TEXT NOT NULL,   -- BESTÄTIGTE Werte
  explanation_text TEXT,
  todo_done_at TEXT,
  created_at TEXT NOT NULL
);

-- ===== Lernschleife =====
CREATE TABLE checkpoint (                    -- aufgelöste Zeile mit Einwilligung = Lernereignis
  id INTEGER PRIMARY KEY,
  letter_id TEXT NOT NULL REFERENCES letter(id) ON DELETE CASCADE,
  checkpoint TEXT NOT NULL CHECK (checkpoint IN ('summary','behoerde','ziel','meilenstein')),
  field TEXT NOT NULL DEFAULT '',            -- 'sender'|'deadline'|'action' bei summary, sonst ''
  seq INTEGER NOT NULL DEFAULT 1,            -- 1 = erste Antwort; >1 = spätere Meldung "falsche Zuordnung"
  proposed_value TEXT,                       -- ID oder Wert; Ziel: 'goal:<id>' | 'new:<goal_type_id>'
  proposed_by TEXT NOT NULL CHECK (proposed_by IN ('llm','alias','rule')),
  producer_version TEXT NOT NULL,            -- harness-Version bzw. 'match-v0' (Prompt/Regelstand)
  confidence REAL,
  evidence_json TEXT,                        -- {url, retrieved_at, quote, snapshot_id, quote_ok}
  snapshot_id INTEGER REFERENCES source_snapshot(id),
  proposed_at TEXT NOT NULL,
  final_value TEXT, outcome TEXT CHECK (outcome IN ('confirmed','corrected')),
  resolved_at TEXT,
  UNIQUE (letter_id, checkpoint, field, seq)
);
CREATE INDEX idx_checkpoint_stats ON checkpoint(checkpoint, producer_version, seq, outcome);

CREATE TABLE corrections (...);              -- unverändert aus memory.py, plus optional checkpoint_id;
                                             -- Abruf-Index für Few-Shot, wird nur bei outcome='corrected' + Einwilligung befüllt
```

**Bewusst nicht in der Datenbank (v1):** `gold/*.jsonl` (Git-geprüfte Eingabe, Held-out-Split per Feld `split`), `traces/` und `runs/` (reproduzierbare Ausgabe der Evaluation, `runs.jsonl` ist schon in Git), `data/usage.jsonl` (Kostenlog, append-only, speist die Wochenwarnung). Erst Phase 4 bringt `eval_run` als Tabelle, wenn das Dashboard Versionen vergleicht. Das entspricht der Vorgabe „eine Datenbank für Fälle, Meilensteine, Quellen und Lernereignisse“ und vermeidet eine zweite große Migration vor der Demo.

### Entscheidungen im Schema

| Entscheidung | Begründung |
|---|---|
| `letter` (KI-Lauf) und `card` (bestätigt) sind getrennt | Vorhersage bleibt unverändert und messbar. Die Karte trägt die bestätigten Werte. Löschung von Lern-Material (Datenschutz) zerstört nicht das Board. Das behebt auch „Original bleibt nach Korrektur stehen“. |
| `checkpoint` ist Vorschlag und Ereignis in einer Zeile | Offener Vorschlag = `outcome IS NULL`. Es gibt keine zweite Ereignistabelle, die divergieren kann. Wiederholtes Speichern trifft `UNIQUE` und ist idempotent (behebt doppelte Memory-Einträge). |
| `seq` | Die Erstantwort bleibt für „Trefferquote beim ersten Versuch“ erhalten. Eine spätere „Zuordnung melden“-Aktion ergänzt `seq=2`, statt die Historie zu überschreiben. |
| Vorlage kopiert in `milestone` | Spätere Vorlagenänderungen schreiben keine alten Fälle um. Die Karte verweist auf die Instanz. |
| Aktueller Schnappschuss ist abgeleitet | Kein Zeiger, der von `source` zu `source_snapshot` und zurück zeigt. Es gibt keine Inkonsistenz zwischen „aktuell“ und „freigegeben“. |
| `deadline_hint` ist Text | Das System berechnet keine Fristen für Vorlagenschritte. Fristen kommen nur aus dem Brief und stehen als bestätigter Wert auf der Karte. |
| „Nicht in der Liste“ ist eine Zeile in `behoerde` mit `is_fallback=1` | Dieselbe Auswahl-UI und dieselbe Genauigkeitsstatistik. Die Karte hat dann `goal_id = NULL` und erscheint unter „Nicht zugeordnet“. |

### Schlüsselabfragen

```sql
-- Trefferquote beim ersten Versuch je Checkpoint und Regelstand (nur eingewilligte Briefe)
SELECT c.checkpoint, c.producer_version, COUNT(*) AS n,
       ROUND(AVG(c.outcome = 'confirmed'), 3) AS first_try_accuracy
FROM checkpoint c JOIN letter l ON l.id = c.letter_id
WHERE c.seq = 1 AND c.outcome IS NOT NULL AND l.consent_learning = 1
GROUP BY c.checkpoint, c.producer_version;

-- Vorlagenschritte, deren Zitat im freigegebenen Schnappschuss fehlt ("Quelle geändert - Schritt prüfen")
SELECT t.id, t.title FROM milestone_template t
JOIN v_source_current s ON s.source_id = t.source_id
WHERE instr(s.text, t.source_quote) = 0;     -- Text und Zitat vorher gleich normalisiert (sources.normalize)
```

Die Live-Quote ist ein **schwaches Signal** (Durchwinken zählt als „richtig“, Nicht-Melden ist nicht richtig). Das Dashboard zeigt sie getrennt und beschriftet von der **starken** Zahl aus dem beschrifteten Berlin-BAföG-Gold-Set mit Held-out-Split (Phase 4).

---

## Datenfluss

### 1. Brief → Karte (Kernfluss, Richtung explizit)

```
Browser                    app.py                 core.py                     DB / Außenwelt
  | POST /api/letters       |                       |                             |
  |  Datei + Einwilligung ->| Temp-Datei, Typ prüfen|                             |
  |                         |--- start_letter ----->| pipeline.analyze  --> LLM (OCR/Extraktion/Erklärung), KEIN DB-Lock
  |                         |                       | tx: INSERT letter(state=proposed, masked_text)
  |                         |                       |     INSERT checkpoint x3 (summary: sender/deadline/action)
  |<-- Vorschlag + Erklärung (Temp-Datei gelöscht) ---|
  |
  | POST /api/letters/{id}/checkpoints/summary  {sender, deadline, action}  (bestätigt oder korrigiert)
  |                         |--- resolve ---------->| tx: UPDATE checkpoint (outcome, final_value)
  |                         |                       |     + INSERT corrections NUR bei Korrektur UND Einwilligung
  |                         |                       | match.propose_behoerde(final sender): Alias-Treffer, sonst LLM-Enum
  |                         |                       | tx: INSERT checkpoint(behoerde)
  |<-- Behörden-Vorschlag --|                       |
  |
  | POST .../behoerde {value}                       | resolve; match.propose_goal(behoerde, letter_type)
  |                         |                       |   offenes Ziel dieser Behörde -> 'goal:<id>' sonst 'new:bafoeg-berlin'
  | POST .../ziel {value}   |                       | resolve; bei 'new:' in DERSELBEN tx: INSERT goal + Meilensteine aus Vorlage
  |                         |                       | match.propose_milestone: LLM wählt template_id aus Enum, Code hängt
  |                         |                       |   {url, retrieved_at, quote} an und setzt quote_ok per Zitat-Check
  | POST .../meilenstein    |                       | resolve; tx: INSERT card(bestätigte Werte, goal, milestone); state=confirmed
  |                         |                       |   ohne Einwilligung: masked_text=NULL, checkpoint-Zeilen löschen
  |<-- Karte ---------------|                       |
  | GET /api/overview ----->|--- overview --------->| SQL-Joins: behoerde -> goal -> milestone -> card
```

Eigenschaften, die der Fluss erzwingt:
- **Vorschläge werden serverseitig gespeichert.** Der Client sendet nie „der Vorschlag war X“, sondern nur die endgültige Antwort. Daraus berechnet der Server `confirmed` oder `corrected`. Das verhindert gefälschte Lernereignisse.
- **Bedingte Vorschläge.** Der Meilenstein-Vorschlag nutzt das bestätigte Ziel, nicht das vorgeschlagene. Die Quote je Checkpoint ist deshalb „bei richtigem Vorlauf“. Das Dashboard beschriftet das so.
- **Kein LLM-Aufruf innerhalb einer Schreibtransaktion.** Erst rechnen, dann kurz schreiben. Das hält die Sperre kurz, wenn parallel der Fetcher schreibt.
- **Einwilligung wird einmal geprüft**, in `learning.resolve_checkpoint`, und im selben Aufruf angewendet. Unit-Test: Einwilligung 0 ergibt 0 Zeilen in `checkpoint` und `corrections`, `letter.masked_text IS NULL`, Karte vorhanden.
- **Abbruch:** `letter.state='proposed'` älter als 24 Stunden wird von einem Aufräumschritt beim Serverstart auf `abandoned` gesetzt und `masked_text` geleert.

### 2. Quelle → Vorlage (geplant, ohne Nutzerpfad)

```
Terminplaner (täglich/wöchentlich)  oder  app.py beim Start: Popen("fetch_sources.py --if-due")
        |
        v
fetch_sources.py: fällige Quellen (last_checked_at + interval_days)
   -> Domain in allowed_domain?  -> robots.txt erlaubt?  -> GET (ETag/If-Modified-Since, Timeout, Größenlimit)
   -> sources.normalize (HTML/PDF -> Text) -> Hash
        gleich wie jüngster Schnappschuss?  ja: nur last_checked_at, status 'unchanged'
        nein: INSERT source_snapshot(status='pending', diff_text=Diff zum letzten freigegebenen)
   -> Fehler: last_status + fail_count erhöhen, KEIN Schnappschuss, App läuft mit der alten Kopie weiter

Lern-Dashboard: Liste "Wartet auf Freigabe" (Quelle, Datum, Diff)
   -> Team: Freigeben  -> status='approved' (alter approved -> 'superseded'), Zitat-Check läuft über alle Schritte
                          -> betroffene Schritte erscheinen als "Quelle geändert - Schritt prüfen"
   -> Team: Verwerfen  -> status='rejected'
Vorlagentext selbst ändert nur das Team (Seed-Datei per Pull Request oder spätere Bearbeitungsmaske).
```

Das erfüllt „Team gibt Quelländerungen frei, bevor die Vorlage sich ändert“, ohne dass die KI Schritte erfindet. Die Freigabe ändert die **Referenz**, nicht automatisch den Schritttext.

### 3. Dashboard-Lesepfad

`core.dashboard()` liefert drei Blöcke aus der DB: (a) Ereignisverlauf (aufgelöste `checkpoint`, neueste zuerst, seitenweise), (b) Trefferquote je Checkpoint und `producer_version` (Abfrage oben), (c) Quellenstatus plus offene Freigaben. Der Regelversionsvergleich auf dem Gold-Set bleibt bis Phase 4 die statische Seite aus `viewer.py` unter `/eval`.

---

## Muster, denen zu folgen ist

### Muster 1: Use-Case-Funktionen mit expliziter Verbindung (die MCP-Naht)

**Was:** Jede Fähigkeit ist `fn(ctx, **params) -> dict`, `ctx` hält `conn` und `llm`. Kein Zugriff auf HTTP-Header, `STATE`, `print` oder `input`.
**Wann:** Immer in `core.py`. Der globale `app.STATE` (LLM, Memory, Harness) wird zu einem `Lotse`-Objekt, das `app.py` und später `mcp_server.py` je einmal bauen.
**Beispiel:**
```python
# core.py
class Lotse:
    def __init__(self, conn, llm, harness="v0"): ...
    def overview(self) -> dict: ...                       # Lesen: sicher für MCP
    def start_letter(self, path, *, consent, lang) -> dict: ...   # erzeugt nur Vorschläge
    def resolve_checkpoint(self, letter_id, name, final) -> dict: ...  # ändert Daten: braucht Bestätigung

# app.py
ROUTES = {("GET", "/api/overview"): lambda h, m: h.lotse.overview(), ...}
```
Die Trennung „vorschlagen“ und „bestätigen“ entspricht dem späteren MCP-Verhalten: Vorschlags- und Lesewerkzeuge sind harmlos, schreibende Werkzeuge verlangen eine ausdrückliche Nutzerbestätigung.

### Muster 2: Eine Transaktion pro fachlicher Aktion

**Was:** `with db.tx(conn):` umschließt alle Schreibvorgänge einer Aktion (Auflösen + Korrektur-Index + Karte + Aufräumen). `ROLLBACK` bei Ausnahme.
**Wann:** Jede Funktion in `core`, die schreibt. Behebt die Triple-Write-Divergenz strukturell.

### Muster 3: Seeds sind Code

**Was:** `seed/*.json` liegt in Git, `catalog.load_seed()` läuft bei jedem Start idempotent (`INSERT … ON CONFLICT DO UPDATE`, keine Löschung fremder Zeilen). Behörden, Aliasse, Zieltyp, Vorlagenschritte (mit `source_quote`) und Quellen sind dadurch prüfbar und diffbar.
**Wann:** Für alles Kuratierte. Die Laufzeitdatenbank darf **nie** die einzige Kopie eines kuratierten Inhalts sein.

### Muster 4: Deterministisch zuerst, LLM mit Enum als Fallback

**Was:** Behörde über `alias_norm` (exakter Treffer, dann Teilstring-Treffer auf Absenderzeile). Nur ohne Treffer fragt das LLM mit einem Schema, dessen `enum` genau die Behörden-IDs plus `nicht-in-der-liste` enthält. Meilenstein: Enum der Vorlagen-IDs plus `keiner`.
**Warum:** Günstiger, vorhersagbar, testbar mit dem vorhandenen `FakeLLM` (Purpose `match` ergänzen). Das LLM kann keine ID erfinden.

### Muster 5: Quelle gespeichert prüfen, nie live

**Was:** Alle Prüfungen laufen gegen `source_snapshot.text` (freigegeben). Netz gibt es nur im Fetcher.
**Warum:** Schnell, offline demo-fähig, kein Zufall zur Laufzeit. Das erfüllt „KI prüft gegen Web-Quelle“ ohne den Antwortpfad zu verlangsamen.

---

## Anti-Muster

| Anti-Muster | Warum schlecht | Stattdessen |
|---|---|---|
| Fachlogik oder SQL in `app.py`-Handlern | Muss für MCP neu geschrieben werden und divergiert | Handler ruft nur `core` |
| LLM-Aufruf innerhalb einer offenen Transaktion | Hält die Schreibsperre Sekunden. Der Fetcher läuft in `database is locked` | Erst LLM, dann kurze `tx` |
| Zweite Wahrheit nach der Migration (JSON-Ergebnisse oder `gold/letters.jsonl` werden weiter beschrieben) | Genau das Problem der Triple-Writes bleibt | Alte Schreibpfade im selben Schritt entfernen, Gold-Kandidaten per `export_gold_candidates()` erzeugen und von Menschen übernehmen lassen |
| Client schickt „Vorschlag war X“ zurück | Lernereignisse fälschbar, Stand nicht nachprüfbar | Vorschlag liegt in `checkpoint`, Client sendet nur `final` |
| Fetcher importiert `core` oder ruft das LLM | Kopplung, Kosten, Demo-Risiko | Fetcher kennt nur `sources` und `db`; Textänderung wird als Diff gezeigt, nicht interpretiert |
| Quelländerung automatisch in die Vorlage übernehmen | Erfundene Schritte oder Fristen, kein Lernsignal | `pending` → Freigabe → Zitat-Check → Schritt prüfen |
| Meilensteine frei per LLM planen | Keine Quelle, nicht prüfbar | Nur Auswahl aus der kuratierten Vorlage |
| Zwei Schreibprozesse ohne WAL und `busy_timeout` | Zufällige Sperrfehler vor der Jury | `db.connect()` setzt beides, es gibt keine andere Art, die Datei zu öffnen |
| Maskierter Text ohne Einwilligung dauerhaft gespeichert | Verstößt gegen die Projektregel (Datenschutz) | `masked_text` ist Arbeitskopie und wird bei Bestätigung geleert |
| Neue Abhängigkeit für `html → text` (zum Beispiel ein Crawler-Framework) | Verstößt gegen „kein neues Framework“, mehr Angriffsfläche | `urllib` + `html.parser` + vorhandenes `pypdf`; Abwägung gehört in STACK.md |

---

## MCP-Anbindung (Vorbereitung, nicht v1-Umfang)

Drei Wege, die Web-App und MCP zu verbinden, bewertet für dieses Repo:

| Variante | Prinzip | Bewertung |
|---|---|---|
| **A. MCP-Prozess importiert `core` und öffnet dieselbe `lotse.db`** | `mcp_server.py` baut `Lotse(db.connect(), llm)` und registriert Funktionen als Werkzeuge. Zwei Prozesse, eine Datei, WAL. | **Empfohlen für lokal (stdio, Claude Desktop).** Keine doppelte Logik, App muss nicht laufen. Voraussetzung: die Regeln in `db.connect()` und die Abhängigkeitsrichtung oben. |
| B. MCP-Prozess ruft die JSON-API der Web-App (HTTP-Client) | App bleibt einziger Schreiber | Sinnvoll erst bei Deployment oder Mehrbenutzer. Nachteil: App muss laufen, Auth wird nötig. Als Fallback dokumentieren. |
| C. MCP und App in einem Prozess (FastMCP-HTTP unter `/mcp` in derselben Anwendung) | Ein Prozess, ein Server | Passt nicht zu `http.server` ohne Framework. Würde den Serverstapel ändern, nicht empfohlen. |

Der vorhandene Pilot (`mcp_server.py`, `stateless_http=True, json_response=True`, Port 8001) zeigt, dass FastMCP mit einer reinen Funktion funktioniert (Variante A in klein). Genau dieser Nachweis gehört in die Präsentation, ohne den Pilot im Produkt zu behalten. Erste MCP-Werkzeuge danach: lesend `overview`, `next_steps(goal_id)`, `source_status`. Schreibend nur `start_letter` (Vorschläge) und nie `resolve_checkpoint` ohne sichtbare Nutzerbestätigung.

---

## Skalierung

| Aspekt | 1 Nutzer, lokal (v1) | Team von 4, ein Rechner/Server | öffentlich, Mehrbenutzer |
|---|---|---|---|
| Webserver | Einzel-Thread `HTTPServer`. Ein LLM-Aufruf (etwa 5 bis 15 s) blockiert andere Anfragen; die UI zeigt Fortschritt | `ThreadingHTTPServer` plus Verbindung je Anfrage (`db.connect()` ist billig) | WSGI-Server, Auth, Postgres. Eigener Meilenstein |
| SQLite | WAL, ein Schreiber App, einer Fetcher | gleich, `busy_timeout` reicht | Wechsel nötig; Schema vermeidet SQLite-Eigenheiten außer `instr` und `ON CONFLICT` |
| Quellenabruf | wöchentlich, <20 URLs, seriell | gleich | Warteschlange, Rate-Limit je Domain |
| Datenschutz | `masked_text` nur mit Einwilligung | zusätzlich Zugriffskonzept für den Dashboard-Verlauf | Konten, Aufbewahrungsfristen, Löschung auf Anfrage |
| Kosten | etwa 0,03 Cent je Brief heute; Matching ergänzt einen kleinen Aufruf (nur Meilenstein, Behörde oft ohne LLM) | | |

---

## Build-Reihenfolge

Heute ist 2026-12-18, die Präsentation ist am 2027-01-05. Dazwischen liegen Feiertage. Daher gilt: **Demo-Freeze am 2027-01-02**, danach nur noch Fehlerbehebung und Folien. Die Zeitangaben sind Aufwandsschätzungen aus dem Codeumfang (Annahme: etwa 8 bis 10 echte Arbeitstage für ein 4er-Team).

| Schritt | Inhalt | Hängt ab von | Ergebnis / Abnahme |
|---|---|---|---|
| **0. Sichern und Schnitt** (0,25 d) | Pilot auf Branch `pilot/residence` sichern (uncommitted Dateien committen und Branch anlegen, **bevor** gelöscht wird; für die MCP-Folie nützlich). Danach `services.py`, Residenz-Teile in `app.py`, README-Abschnitt entfernen. | | Arbeitsbaum sauber, 15 Tests grün |
| **1. `db.py` + Schema + Seeds laden** (1 d) | `connect()`, `tx()`, Migration v1 mit obigem DDL, `catalog.load_seed()`, `Memory` auf `lotse.db` (Import der alten `memory.db`), Tests `test_db.py`. | 0 | Ein Skript baut die DB aus dem Nichts; `Memory`-Tests unverändert grün |
| **2a. Web-Shell** (1 d, Strang A) | HTML/JS/CSS nach `web/`, `app.py` mit Routing-Tabelle und statischem Handler, drei Tabs auf Deutsch (Brief hochladen, Behördenübersicht, Lern-Dashboard), `/api/info` weiter. Noch alter Brief-Pfad dahinter. | 0 | Alte Demo läuft im neuen Gerüst |
| **2b. Inhalte** (laufend, Strang C, Nicht-Code) | `seed/behoerden.json` (Berlin, Aliasse), `seed/bafoeg_berlin.json` (Zieltyp, 5 bis 8 Schritte mit URL + Zitat), `seed/sources.json`, `allowed_domains.json`, 8 bis 12 synthetische BAföG-Briefe mit Gold (Behörde/Ziel/Meilenstein). Jeder Eintrag von einer zweiten Person gegengelesen. | 1 (Format) | Seeds laden fehlerfrei; Gold-Datei existiert |
| **3. `pipeline.analyze` + `learning` + `core.start_letter/resolve`** (2 d, Strang A) | Aufteilung der Pipeline, `letter` und `checkpoint` schreiben, Einwilligung an **einer** Stelle, Karte beim letzten Checkpoint, ICS bei Abruf. Tests: Einwilligung 0/1, Idempotenz beim Wiederholen, Korrekturdatum im Kalender. | 1, 2a | **Behebt Einwilligungs-Bug und Triple-Write.** CLI `correct.py` läuft über denselben Pfad |
| **4. `match.py` Behörde + Ziel + Übersicht** (1,5 d, Strang A) | Alias-Treffer, „Nicht in der Liste“, Ziel-Vorschlag, Instanziierung der Meilensteine, `core.overview`, Tab „Behördenübersicht“ mit Baum Behörde → Ziel → Meilenstein → Karte. | 2b, 3 | **Demo-Schnitt steht:** Upload → Bestätigen → Behörde → Ziel → Karte, Meilensteine mit Quelle und Abrufdatum sichtbar |
| **5. Lern-Dashboard v0** (1 d, A) | `learning.history`, `accuracy`, Tab mit Verlauf und Quote je Checkpoint (aus echten Läufen der Team-Tests), Link `/eval` | 3 | Beleg für die Folien: erste Zahlen |
| **6. Fetcher + Freigabe** (1,5 d, Strang B, parallel ab Schritt 1) | `sources.py`, `fetch_sources.py` (`--fixture` zuerst), Terminplaner-Aufruf, Tab-Teil „Wartet auf Freigabe“ mit Diff, Zitat-Check. **Zuerst streichbar**, falls Zeit knapp; dann Folie zeigt Fixture-Lauf. | 1 | Ein echter Lauf gegen 2 bis 3 Berliner Quellen; ein vorbereiteter geänderter Schnappschuss für die Demo |
| **7. Meilenstein-Vorschlag + Abhaken** (1,5 d) | `match.propose_milestone` mit Enum und Zitat-Check, `tick_milestone` mit Rückgängig, Vierter Checkpoint im Stepper | 4, 6 (oder Seed-Schnappschuss) | Nach der Demo oder als Bonus |
| **8. Lernbelege** (nach 05.01) | Gold-Set Berlin mit Held-out, Regelversionsvergleich im Dashboard (`eval_run`), Migration von `traces`/`runs` | 3, 2b | Phase 4 der Roadmap |
| **9. MCP-Adapter** (nach 05.01) | `mcp_server.py` auf `core` (Variante A), erst lesende Werkzeuge | 3, 4 | |

**Parallelisierung für GSD (Wellen):**
- Welle 1: Schritt 0, dann 1 (blockiert alles andere, daher zuerst und klein halten).
- Welle 2 (parallel): 2a Web-Shell, 2b Inhalte, 6 Fetcher. Sie berühren getrennte Dateien (`web/`+`app.py`, `seed/`+`gold/`, `sources.py`+`fetch_sources.py`).
- Welle 3: 3, dann 4 (beide ändern `core.py`, nicht parallel).
- Welle 4: 5 und 7.

**Roadmap-Zuordnung (passt zur vorhandenen 4-Phasen-Skizze):** Phase 1 = Schritte 0, 1, 2a. Phase 2 = Schritte 3, 4 (Demo-Schnitt) mit Inhalten aus 2b. Phase 3 = Schritte 6, 7. Phase 4 = Schritte 5 (ausgebaut), 8, danach 9. Für den 05.01 nötig: Phasen 1 und 2, Schritt 5 in kleiner Form, Schritt 6 wenn möglich.

### Forschungs-/Klärungsbedarf je Phase

- **Phase 1:** Keine Recherche. Eine Prüfung: unterstützt die installierte Python-`sqlite3`-Version `ON CONFLICT DO UPDATE` (ab 3.24) und WAL. Das ist bei aktuellem Python der Normalfall, aber vor dem Schema-Schritt einmal mit `sqlite3.sqlite_version` bestätigen.
- **Phase 2:** Fachlich klären, welche Berliner Stelle für welche Hochschule BAföG bearbeitet (Annahme: Amt für Ausbildungsförderung beim Studierendenwerk Berlin, **nicht verifiziert**) und welche Absenderbezeichnungen in echten Bescheiden stehen (Alias-Liste).
- **Phase 3:** Nutzungsbedingungen und `robots.txt` der gewählten Quellen prüfen (Allowlist), ob PDF-Quellen Text-Layer haben, und wie der Windows-Terminplaner nach Standby nachholt (Einstellung „so bald wie möglich nach verpasstem Start“, Versionsdetail nicht geprüft). Die App-Start-Nachholung (`--if-due`) ist die Absicherung.
- **Phase 4:** Größe des Gold-Sets und Held-out-Anteil entscheiden; Umgang mit schwachen Labels (Durchwinken).

---

## Offene Punkte und Risiken für die Architektur

1. **`LETTER_TYPES` kennt kein `bafoeg`.** Eine Änderung am Extraktions-Schema oder Basis-Prompt verändert die Vergleichbarkeit mit Baseline v0 (92 % mit Memory). Empfehlung: für den Demo-Schnitt nicht anfassen, Behörde läuft über den Absender-Alias. Eine Erweiterung kommt als `harness v1` mit erneutem Sweep.
2. **Gold-Kandidaten aus Nutzerkorrekturen.** Heute übernimmt `correct.py` die nicht korrigierten Felder als „Gold“ (CONCERNS). Neu: nur Export zur menschlichen Prüfung, nie automatisch in `gold/`.
3. **Maskierung findet nach der Vision-OCR statt** (CONCERNS). Architektur ändert daran nichts. Hinweis in den Folien unter „Grenzen“. Bei Fotos geht der Originalinhalt an das gehostete Modell, bevor maskiert wird.
4. **Einwilligung pro Brief beim Upload** ist die einfachste konsistente Lösung. Nachträgliche Einwilligung ist nicht vorgesehen, weil `masked_text` nach Bestätigung bereits geleert ist. Das ist eine Produktentscheidung, die das Team bestätigen sollte.
5. **Einzel-Thread-Server.** Ein laufender LLM-Aufruf blockiert den Fetcher nicht (eigener Prozess), aber andere Browser-Anfragen. Für die Demo mit einer Person akzeptabel. Bei Teamtests auf einem geteilten Rechner `ThreadingHTTPServer` mit Verbindung je Anfrage einplanen (kleiner Eingriff dank `db.connect()`).
6. **`FakeLLM` und `--offline`.** Der Offline-Modus liefert nur Antworten für `gold/samples`. Damit die Demo ohne API-Schlüssel und Netz sicher läuft, müssen BAföG-Beispielbriefe in `gold/samples` und im Fake-Pfad (`purpose="match"`) ergänzt werden. Das ist Pflicht für die Demo-Absicherung.
7. **Demo-Risiko Quelle.** Nie live abrufen vor der Jury. Ein vorbereiteter `pending`-Schnappschuss (per `--fixture`) zeigt den Freigabeablauf deterministisch.

---

## Quellen

- Codebasis (gelesen, HOCH): `.planning/PROJECT.md`, `.planning/codebase/ARCHITECTURE.md`, `STRUCTURE.md`, `CONCERNS.md`, `.planning/feedback/2026-12-18-new-workflow.md`, `app.py`, `pipeline.py`, `memory.py`, `correct.py`, `harness.py`, `reflection.py`, `sweep.py`, `extractor.py`, `llm.py`, `ocr.py`, `privacy.py`, `config.py`, `seed_memory.py`, `mcp_server.py`, `services.py`, `tests/conftest.py`.
- Nicht extern recherchiert (kein Web-Zugriff in diesem Lauf): SQLite-WAL- und UPSERT-Verhalten, FastMCP-Details und Windows-Terminplaner-Optionen sind Fachwissen mit MITTLERER Konfidenz. Die Berliner Zuständigkeiten sind ungeprüft und gehören in die Phasenrecherche.
