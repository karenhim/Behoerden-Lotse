# Phase 1: Fundament - Musterkarte (Pattern Map)

**Erfasst:** 2026-12-18
**Analysierte Dateien:** 27 (neu oder geändert)
**Analoga gefunden:** 19 / 27 (8 ohne Analog, siehe unten; Entwürfe stehen in 01-RESEARCH.md)

Alle genannten Analoga sind git-verfolgt (`git ls-files` geprüft: `app.py`, `pipeline.py`, `memory.py`, `correct.py`, `ics.py`, `analysis.py`, `viewer.py`, `config.py`, `tests/conftest.py`, `tests/test_offline.py`). Nicht verfolgt und daher **keine** Analoga: `services.py`, `mcp_server.py`, `requirements-mcp.txt`. Ein Spiegel- oder Installationspfad kommt nicht vor.

## Dateiklassifikation

| Neue/geänderte Datei | Rolle | Datenfluss | Nächstes Analog | Qualität |
|---|---|---|---|---|
| `db.py` (neu) | utility (Verbindung, Migration) | CRUD / Transaktion | `memory.py` (Z. 32-38, sqlite3-Setup) | Rolle teilweise |
| `migrations/001_init.sql` (neu) | migration | CRUD | `memory.py` `SCHEMA` (Z. 20-29) | exakt für `corrections` |
| `core.py` (neu) | service | request-response + CRUD | `pipeline.process` + `correct.apply_correction` | Rolle |
| `import_memory.py` (neu) | utility (Einmal-Skript, CLI) | batch | `seed_memory.py` (CLI-Muster), `memory.py` | Rolle |
| `pipeline.py` (geändert: `analyze`) | service | transform | sich selbst (`process`, Z. 29-63) | exakt |
| `memory.py` (geändert) | model/store | CRUD + Suche | sich selbst | exakt |
| `correct.py` (geändert) | CLI über core | request-response | sich selbst (Z. 28-52, 55-72) | exakt |
| `ics.py` (geändert: `_escape`) | utility | transform | sich selbst (Z. 7-9) | exakt |
| `analysis.py` (geändert: `pilot_stats`) | utility | batch | sich selbst (Z. 88-100) | exakt |
| `viewer.py` (Beschriftungen DE) | utility | transform | sich selbst | exakt |
| `app.py` (umgebaut) | controller/route | request-response | sich selbst (Handler Z. 47-144, `main` Z. 380-409) | exakt |
| `web/templates/base.html`, `upload.html`, `overview.html`, `learn.html`, `_result.html`, `_consent.html` | component (Vorlage) | request-response | Inline `PAGE` in `app.py` (Z. 147-378) | Rolle (Inhalt wird übernommen, Technik ersetzt) |
| `web/static/app.css`, `app.js` | component | event-driven | `<style>`/`<script>` in `PAGE` (Z. 150-~290, 300-378) | Rolle |
| `web/static/fonts/*` + `OFL.txt` | config/asset | file-I/O | kein Analog | keins |
| `requirements.txt` (geändert) | config | - | sich selbst | exakt |
| `README.md` (neu schreiben, DE) | doku | - | alter Stand (`git show HEAD:README.md`) | Rolle |
| `.planning/research/MCP.md` (neu) | doku | - | `git show pilot/residence:README.md`, `mcp_server.py` | Quelle |
| `tests/conftest.py` (erweitert) | test (Fixtures) | - | sich selbst (Z. 13-66) | exakt |
| `tests/test_offline.py` (1 Test umschreiben, 2 neu) | test | - | sich selbst (Z. 160-175) | exakt |
| `tests/test_db.py` | test | CRUD | `test_memory_search...` (Z. 84-93) | Rolle |
| `tests/test_consent.py` | test | CRUD | `test_correction_with_and_without_consent` (Z. 160-175) | Rolle |
| `tests/test_core.py` | test | request-response | `test_sweep_and_summary` (Z. 123-132, FakeLLM + `isolated`) | Rolle |
| `tests/test_web.py` | test | request-response | kein Analog (kein HTTP-Test heute) | keins |
| `tests/test_pilot_removed.py` | test | file-I/O | kein Analog | keins |
| Pilot-Entfernung (`services.py`, `mcp_server.py`, `requirements-mcp.txt`, Pilot in `app.py`/README) | git-Ablauf | - | RESEARCH.md Abschnitt "Pilot sichern und entfernen" | Ablauf |
| `.gitignore` (prüfen: `data/` deckt `lotse.db*` ab) | config | - | sich selbst | exakt |

## Musterzuweisungen

### `db.py` (utility, Transaktion)

**Analog:** `memory.py` Z. 32-38 (Verbindung öffnen, `row_factory`), ergänzt um den Entwurf Muster 1 aus 01-RESEARCH.md (lokal verifiziert).

**Bestehender Verbindungsaufbau** (`memory.py` Z. 33-38), zu ersetzen durch `db.connect`:
```python
def __init__(self, path=DEFAULT_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    self.db = sqlite3.connect(path)
    self.db.row_factory = sqlite3.Row
    self.db.execute(SCHEMA)
```
**Zu übernehmen:** `mkdir(parents=True, exist_ok=True)` und `sqlite3.Row` bleiben. Neu: `isolation_level=None`, `PRAGMA journal_mode=WAL / foreign_keys=ON / busy_timeout=5000`, `tx()` mit `BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK`, `migrate()` mit `BEGIN IMMEDIATE; <sql>; PRAGMA user_version=N; COMMIT;` und `ROLLBACK`, falls `conn.in_transaction` (RESEARCH Muster 1 und Pitfall 1). Pfadkonstante weiter aus `config.DATA_DIR` (`config.py` Z. 11: `DATA_DIR = HERE / "data"`), also `DB_PATH = DATA_DIR / "lotse.db"`.

---

### `migrations/001_init.sql` (migration)

**Analog:** `memory.py` Z. 20-29 (Tabelle `corrections`, Spaltennamen unverändert lassen, da `extractor.examples_block` und `reflection` sie lesen):
```sql
CREATE TABLE IF NOT EXISTS corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT, letter_type TEXT, masked_text TEXT NOT NULL,
    field TEXT NOT NULL, wrong TEXT, right TEXT, created_at TEXT NOT NULL)
```
**Ergänzen** (RESEARCH Muster 3): `origin TEXT NOT NULL DEFAULT 'user'`, `letter_id` (nullable FK), `UNIQUE INDEX ux_corrections_source_field ON corrections(source_id, field)`, Trigger `trg_corrections_need_consent`, Tabelle `letter` mit CHECK-Constraints (`consent_send = 1`, `consent_learn = 0 OR consent_store = 1`, NULL-Regel ohne `consent_store`). Keine eigene `BEGIN/COMMIT` in der Datei (der Runner umschließt sie).

---

### `core.py` (service, einzige Transaktionsstelle)

**Analoga:** `pipeline.process` (Z. 29-63) für den Ablauf, `correct.apply_correction` (Z. 28-52) für die Korrekturlogik.

**Ablauf, der in `core.start_letter` einfließt** (`pipeline.py` Z. 29-34, 36-52): Lesen/Schwärzen/Extrahieren/Erklären bleibt in `pipeline.analyze` (ohne Schreiben), danach Ergebnis-Dict bauen:
```python
started = time.time()
masked = mask(read_letter(path, llm))
pred, info = extract(masked, harness, llm, memory)
explanation, explain_usage = explain(masked, pred, llm, language)
usage = info["usage"] + [explain_usage]
result = {"id": uuid.uuid4().hex[:10], "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
          "harness_version": harness.version, "letter_type": pred["letter_type"],
          "prediction": {f: pred[f] for f in FIELDS}, "confidence": pred["confidence"], ...
          "tokens": sum(u["input_tokens"] + u["output_tokens"] for u in usage),
          "cost_eur": round(sum(u["cost_eur"] for u in usage), 6)}
```
**Zu entfernen** (D-18, `pipeline.py` Z. 25-26, 53-62): `RESULTS_DIR`, `ICS_DIR`, `ICS_DIR.mkdir`, `ics_path.write_text`, `RESULTS_DIR ... write_text`; `result["ics"]` wird zu einem Flag/Link, die `.ics` entsteht bei Abruf über `make_ics(...)` aus gespeicherten Werten (`pipeline.py` Z. 56-57 liefert Summary/Description: `f"Deadline: {pred['action']}"`, `f"{pred['sender']}\n{explanation['text']}"`).

**Korrekturlogik (Fehler, nicht kopieren):** `correct.py` Z. 28-36 markiert `corrected = True` und hängt `corrections` an **vor** `if not consent: return`. In `core.correct_letter` zuerst `consent_learn` prüfen (`ConsentError`), dann schreiben, alles in einem `with db.tx(conn)`. Wertnormalisierung weiter übernehmen:
```python
right = normalize_date(value) if field == "deadline" else value
wrong = result["prediction"][field]
```
**Gold-Schreiben entfällt** (D-20): Z. 41-50 von `correct.py` nicht übernehmen.

**Fehler-/Einwilligungsmuster:** `ConsentError`-Klasse und `_consent()` nach RESEARCH Muster 2 (Default `False`, `learn` erzwingt `store`). LLM-Aufruf immer vor `db.tx`.

---

### `pipeline.py` (service, transform)

Eigene Datei ist das Analog. Änderungen: `process` umbenennen/aufteilen in `analyze(path, harness, llm, memory, language)` (Z. 29-52 ohne Z. 53-62); `RESULTS_DIR`/`ICS_DIR` und `import json` (falls nur dafür) entfernen. `format_card` und `main` (Z. 66-98) bleiben für das CLI; `Memory()` in `main` (Z. 97) wird auf den neuen Pfad/Kern umgestellt. Achtung: `analysis.py` Z. 18 und `correct.py` Z. 21 importieren `RESULTS_DIR` aus `pipeline`; beide Importe müssen im selben Plan angepasst werden, sonst bricht die Suite.

---

### `memory.py` (store, CRUD + TF-IDF)

Eigene Datei ist das Analog. Öffentliche API unverändert (`add`, `all`, `count`, `search`, Z. 40-62). Änderungen (D-19, RESEARCH Muster 4):
- `DEFAULT_PATH = DATA_DIR / "lotse.db"` (Z. 18), Konstruktor akzeptiert Pfad **oder** Verbindung und nutzt `db.connect`.
- `add()` ohne `self.db.commit()` (Z. 47), `INSERT ... ON CONFLICT(source_id, field) DO UPDATE SET wrong=excluded.wrong, right=excluded.right`.
- `close()` ergänzen. `SCHEMA`-Konstante (Z. 20-29) entfällt (Migration übernimmt).
- Der Aufrufstil im Test bleibt gültig: `Memory(tmp_path / "m.db")` (`tests/test_offline.py` Z. 85, 125, 143, 155, 163).

---

### `import_memory.py` (utility, batch)

**Analog (CLI-Gerüst):** `seed_memory.py` und `correct.py` Z. 55-76 (argparse mit `description=__doc__`, `RawDescriptionHelpFormatter`, `main()` + `if __name__ == "__main__"`):
```python
parser = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
...
if __name__ == "__main__":
    main()
```
**Kerninhalt:** Entwurf "Idempotenter Import" aus RESEARCH (Abschnitt Code Examples): read-only öffnen über `src.resolve().as_uri() + "?mode=ro"`, `with db.tx(conn)`, `INSERT OR IGNORE ... 'legacy'`, `created_at` aus der Quelle, `--dry-run`. Hinweis: Die Quelle hat **11 Korrekturen aus 8 Briefen** (nicht 12).

---

### `ics.py` (utility, transform)

Z. 7-9 `_escape`: vor den anderen `replace`-Aufrufen `\r\n` und `\r` zu `\n` normalisieren (Pitfall 8), z. B. `(text or "").replace("\r\n", "\n").replace("\r", "\n")` als erste Stufe. Test ergänzen nach dem Muster von `tests/test_offline.py` Z. 113-118 (`make_ics(...)`, `assert ... in ics`). Titel „Behörden-Lotse“ (`PRODID`) bleibt; der `UID`-Suffix `@briefbuddy` (Z. 19) kann bleiben (Repo-Name, D-14).

---

### `app.py` (controller, request-response)

**Analog:** eigene Datei. Beibehalten:

**Imports/Konstanten** (Z. 12-33), Pilot-Import `from services import residence_route` (Z. 26) entfernen; neu: `from jinja2 ...` nur über ein kleines Rendermodul, **keine** Importe von `sqlite3`, `db`, `memory`, `extractor`, `privacy`, `ocr`, `pipeline`, `correct` (AST-Test aus RESEARCH).

**Handler-Gerüst** (Z. 47-65), unverändert übernehmbar, `_body()` bekommt Größenlimit (Pitfall 10):
```python
def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
    data = body if isinstance(body, bytes) else body.encode("utf-8")
    self.send_response(status)
    self.send_header("Content-Type", ctype)
    self.send_header("Content-Length", str(len(data)))
    for k, v in (extra or {}).items():
        self.send_header(k, v)
    self.end_headers()
    self.wfile.write(data)
```
Hier die Header `Content-Security-Policy: default-src 'self'` und `X-Content-Type-Options: nosniff` ergänzen.

**Upload mit Temp-Datei** (Z. 119-129), Muster behalten (Endungs-Whitelist `ALLOWED`, `finally: os.unlink(tmp)`; DATA-03):
```python
suffix = Path(name).suffix.lower()
if suffix not in ALLOWED:
    return self._json({"error": f"unsupported file type {suffix}"}, 400)
fd, tmp = tempfile.mkstemp(suffix=suffix)
try:
    with os.fdopen(fd, "wb") as fh:
        fh.write(self._body())
    return self._json(run_letter(tmp, lang, use_memory))
finally:
    os.unlink(tmp)  # the original letter is never kept
```
Ersetzen: `run_letter` ruft `core.Lotse.start_letter(tmp, send=..., store=..., learn=...)`; Einwilligungen aus Query-Parametern, fehlend = `0`; Antwort ist das `_result.html`-Fragment, Fehler (`ConsentError` → 4xx) bleiben JSON.

**Fehlerumschlag** (Z. 99-107, `do_POST`): `try/except Exception → JSON 500` bleibt; `ConsentError`/Validierung vorher auf 400/403 abbilden.

**Pfad-Sicherheit** (Z. 92 `Path(unquote(self.path[5:])).name`, Z. 114 `Path(sample).name`): Muster für `/ics/<id>` und statische Dateien beibehalten, zusätzlich ID-Regex `[0-9a-f]{10}` und `resolve().is_relative_to()` (RESEARCH "Statischer Handler").

**`/dashboard`-Route** (Z. 80-90): Dateilesen bei jedem Abruf bleibt (`dash.read_text`), aber unter `/baseline`; den `.replace("<body>", back, 1)`-Block mit Inline-`style` entfernen (verletzt CSP).

**Start** (Z. 380-409): argparse-Optionen und `HTTPServer(("127.0.0.1", args.port), Handler)` (D-22) bleiben; `STATE["memory"] = Memory()` (Z. 385) wird zum Kern mit einer Verbindung; `--offline` mit `FakeLLM(load_gold())` (Z. 386-391) bleibt.

---

### `web/templates/*.html` und `web/static/app.js|css` (component)

**Analog:** `PAGE` in `app.py` (Z. 147-378) als Inhalts- und Layoutvorlage; Technik wird ersetzt:
- `<html lang="de">`, `<meta name="viewport">` (Z. 148-149) beibehalten; Titel „Behörden-Lotse“.
- CSS-Variablen-Idee (Z. 151-152) übernehmen, Werte laut D-07: Dunkel `#26272B`, Hell `#F7F6F2`, Akzent `#B3131B`, Rosa `#F2B8B8`; roter Text nur auf Hell/Weiß, Rosa nur als Fläche mit dunklem Text (Pitfall 14).
- JS-Verhalten aus Z. 300-378 (Dropzone, `fetch` mit `X-Filename`/`X-Lang`, Spinner) nach `app.js`; **das clientseitige `esc()` und das Bauen von HTML per Template-Literal (Z. 336-366) entfallen**, stattdessen setzt `app.js` das Server-Fragment per `innerHTML`.
- Kein Inline-`<script>`, kein `style="..."`-Attribut (der heutige `PAGE` nutzt beides, z. B. Z. 351, 362).
- Jinja2-Umgebung genau nach RESEARCH: `Environment(loader=FileSystemLoader(HERE/"web"/"templates"), autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)`; Fragmentdatei `_result.html` (Endung `.html` ist Pflicht), kein `|safe`.
- Bedienelemente: drei Einwilligungs-Checkboxen ohne `checked`; (c) deaktiviert, bis (b) gewählt (A1); Upload-Eingaben „Foto aufnehmen“ (`accept="image/*" capture="environment"`) und „Datei wählen“.
- Navigation `<nav aria-label="Hauptnavigation">`, `aria-current="page"`, Leerzustände je Reiter (D-06); `/lernen` bindet `<iframe src="/baseline" title="Baseline v0">`.

---

### `analysis.py` (utility, batch)

Z. 88-100 `pilot_stats()` liest `RESULTS_DIR.glob("*.json")`; umstellen auf Abfrage `letter`/`corrections` (Anzahl, Anteil mit eingewilligter Korrektur, Mittelwerte `cost_eur`, `seconds`). Die Rückgabeschlüssel (`results`, `corrected`, `correction_rate`, `eur_per_letter`, `seconds_per_letter`) beibehalten. Z. 18 (`from pipeline import RESULTS_DIR`) entfernen.

---

### `correct.py` (CLI über core)

Z. 14-26 (Docstring, Importe, `CONSENT_TEXT`) und Z. 55-76 (`main`) als Gerüst; Docstring ist englisch, auf Deutsch umstellen (Oberfläche/Doku deutsch). `apply_correction` wird dünn oder entfällt (Logik in `core`); falls die Signatur bleibt, muss `tests/test_offline.py` entsprechend angepasst werden. Z. 21 (`RESULTS_DIR`) entfernen, Brief über Kern per ID laden; **keine Rückfrage** mehr nach Einwilligung, sie liegt am Brief (D-03).

---

### Tests

**`tests/conftest.py`** (Z. 53-66) Erweiterung nach demselben Muster:
```python
@pytest.fixture
def isolated(tmp_path, monkeypatch):
    import harness, llm, reflection, sweep
    monkeypatch.setattr(harness, "HARNESS_DIR", tmp_path / "harnesses")
    ...
    monkeypatch.setattr(llm, "USAGE_PATH", tmp_path / "usage.jsonl")
    return tmp_path
```
Neue Fixture `lotse` (frische `tmp_path`-DB, `FakeLLM(load_gold())`, `yield` + `close()`); `FakeLLM` (Z. 13-50) zeichnet `calls` auf (Beleg für "`send=0` ⇒ `llm.calls == []`"). Bekannte Falle: `FakeLLM` wirft `StopIteration` bei unbekanntem Text (Z. 34) und `AssertionError` für `ocr` (Z. 47); XSS-/PII-Briefe brauchen einen eigenen Gold-Eintrag oder `monkeypatch` auf `ocr.read_letter`.

**`tests/test_offline.py` Z. 160-175** (`test_correction_with_and_without_consent`) kodiert das verbotene Gold-Schreiben (Z. 173-175, `entry["id"] == "user-abc"`). Umschreiben: Memory-Zeile ja, Gold-Datei unverändert (Hash vorher/nachher), ohne Einwilligung nichts. Die 14 übrigen Tests bleiben unverändert; `Memory(tmp_path / "m.db")`-Aufrufe (Z. 85, 125, 143, 155, 163) müssen weiter laufen.

**`tests/test_db.py`/`test_consent.py`/`test_core.py`:** Aufbau wie `test_memory_search_finds_similar_and_excludes_source` (Z. 84-93, `tmp_path`, direkte API-Aufrufe, einfache `assert`s) und `test_sweep_and_summary` (Z. 123-132, Fixtures `isolated`, `fake_llm_cls`). Die Testentwürfe (Matrix, DB-Bytes, Rollback per Trigger, AST-Architekturtest) stehen fertig in 01-RESEARCH.md ("Regressionstest Einwilligung", "Architekturtest").

**`tests/test_offline.py` neu:** `test_ics_no_injection` (nach Z. 113-118), `test_pdf_text_layer_read_locally` mit `tiny_pdf` aus RESEARCH (kein bestehender Test berührt `pypdf`).

---

### Pilot-Entfernung (Git-Ablauf, FUND-01)

Kein Code-Analog; Ablauf wörtlich aus 01-RESEARCH.md ("Pilot sichern und entfernen"): `git switch -c pilot/residence`, **nur explizit** `git add README.md app.py ics.py viewer.py services.py mcp_server.py requirements-mcp.txt` (nie `-A`, sonst landen `.codex/`, `.claude/` im Commit), `MCP.md` auf Deutsch schreiben **vor** dem README-Umschreiben, `git checkout pilot/residence -- ics.py viewer.py` (nur Umbenennung), Entfernung als eigener Commit auf `main`. Commit-Stil im Repo: `docs(phase-1): ...`, `docs(01): ...` (siehe `git log`), Anhang `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Gemeinsame Muster

### Einwilligung (alle schreibenden Pfade: `core.py`, `app.py`, `correct.py`, `import_memory.py`)
**Quelle:** RESEARCH Muster 2 und 3. Defaults immer abgelehnt; Server liest fehlende Parameter als `0`; `send=0` ⇒ `ConsentError` vor Modellaufruf und vor jeder Zeile; (c) setzt (b) voraus; zusätzlich CHECK/Trigger im Schema.

### Eine Transaktion pro Speichervorgang
**Quelle:** `db.tx` (RESEARCH Muster 1). Gilt für `core.start_letter`, `core.correct_letter`, Import. LLM-Aufrufe nie innerhalb von `tx`. `Memory.add` committet nicht selbst.

### Pfade und Zeitstempel
**Quelle:** `config.py` Z. 11 (`DATA_DIR`), `pipeline.py` Z. 38 (`time.strftime("%Y-%m-%dT%H:%M:%S")`, derselbe Stil in `memory.py` Z. 46 und `correct.py` Z. 33). Beibehalten, damit `reflection.recent_corrections` (filtert nach `created_at`) weiter funktioniert.

### Fehlerantwort im Server
**Quelle:** `app.py` Z. 99-107 (Fehler als JSON `{"error": ...}`, 4xx/5xx statt hängender Oberfläche). In Vorlagen nur escaped anzeigen.

### Eingabe- und Pfadvalidierung
**Quelle:** `app.py` Z. 92, 114, 120-122 (`Path(...).name`, Endungs-Whitelist, `FIELDS`-Whitelist Z. 134). Ergänzen: Größenlimit (413), ID-Regex, `Host`/`Origin`/`X-Lotse`-Prüfung für POST.

### Python-Stil
**Quelle:** `.planning/codebase/CONVENTIONS.md` (nicht erneut ausgewertet); sichtbar im Code: Modul-Docstring mit Aufrufbeispielen, argparse mit `description=__doc__`, keine Typannotationen, `encoding="utf-8"` bei jedem Dateizugriff, `ensure_ascii=False`. Neue Module gleich.

### Arbeitsweise laut `.claude/CLAUDE.md`
Test zuerst (`superpowers:test-driven-development`), jede Aufgabe mit `<automated>`-Kommando und `<fails_when>`, Abschlussbehauptung nur mit frisch ausgeführtem Prüfbefehl; Code englisch, Texte deutsch.

## Kein Analog gefunden

| Datei | Rolle | Datenfluss | Grund |
|---|---|---|---|
| `web/static/fonts/*`, `OFL.txt` | Asset | file-I/O | Keine Assets im Repo; Bezug aus `uswds/public-sans`, Format ungeprüft (A7) |
| `tests/test_web.py` | test | request-response | Kein HTTP-Test heute; Entwurf: `HTTPServer(("127.0.0.1", 0), Handler)` im Thread |
| `tests/test_pilot_removed.py` | test | file-I/O | Neuartig; Entwurf in RESEARCH Test Map |
| `migrations/` Runner-Test (Rollback inkl. `user_version`) | test | CRUD | Kein DB-Migrationscode heute |
| `.planning/research/MCP.md` | doku | - | Quelle ist der Branch `pilot/residence`, nicht das Hauptverzeichnis |
| `services.py`, `mcp_server.py`, `requirements-mcp.txt` | - | - | werden entfernt (untracked); kein Vorbild |
| Static-Handler in `app.py` | controller | file-I/O | Kein statisches Ausliefern heute; Entwurf in RESEARCH "Statischer Handler" |
| CSP/CSRF-Header | middleware | request-response | Kein Header-Schutz heute; Entwurf Pitfall 13/16 |

## Metadaten

**Suchbereich:** Wurzelverzeichnis (flaches Layout, 21 `.py`-Dateien, 2129 Zeilen), `tests/`, `gold/`, `.gitignore`
**Gelesen:** `app.py` (Z. 1-170, 300-409), `pipeline.py`, `memory.py`, `correct.py`, `ics.py`, `tests/conftest.py`, `tests/test_offline.py`, Teile von `analysis.py`, `config.py`, `viewer.py`
**Hinweis Zeilenangaben:** Sie beziehen sich auf den Arbeitsbaum vom 2026-12-18 (`app.py` enthält noch den Pilot; die Zeilen verschieben sich nach der Pilot-Entfernung).
**Erfassungsdatum:** 2026-12-18
