---
phase: 01-fundament
reviewed: 2026-12-19T22:16:07Z
depth: standard
files_reviewed: 33
files_reviewed_list:
  - analysis.py
  - app.py
  - core.py
  - correct.py
  - db.py
  - ics.py
  - import_memory.py
  - llm.py
  - memory.py
  - migrations/001_init.sql
  - pipeline.py
  - requirements.txt
  - seed_memory.py
  - viewer.py
  - web/static/app.js
  - web/static/app.css
  - web/templates/_result.html
  - web/templates/base.html
  - web/templates/learn.html
  - web/templates/overview.html
  - web/templates/upload.html
  - tests/conftest.py
  - tests/test_architecture.py
  - tests/test_consent.py
  - tests/test_core.py
  - tests/test_db.py
  - tests/test_design.py
  - tests/test_import.py
  - tests/test_offline.py
  - tests/test_pilot_removed.py
  - tests/test_usage.py
  - tests/test_viewer.py
  - tests/test_web.py
findings:
  critical: 0
  warning: 10
  info: 14
  total: 24
  necessity: 1
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-12-19T22:16:07Z (Erstprüfung 2026-12-19T12:00:00Z auf Stand `0bd3c18`)
**Depth:** standard
**Files Reviewed:** 33
**Status:** issues_found

## Summary

Geprüft wurden Kern, Webschicht, Datenbank, Vorlagen, JavaScript und die Tests. Das Einwilligungsmodell ist im Kern sauber umgesetzt. Drei Schichten sichern es ab: `normalize_consent` verweigert fehlendes Senden vor jedem Modellaufruf. Das Schema (CHECK-Regeln und der Trigger `trg_corrections_need_consent`) erzwingt die Folgen in der Datenbank. `correct_letter` prüft `consent_learn` vor jedem Schreibzugriff. Die Transaktionsgrenzen stimmen: Das Modell wird nie innerhalb von `db.tx` aufgerufen. Jinja2-Autoescape greift bei allen Vorlagen. `app.js` setzt Meldungen nur über `textContent` ein.

Der Host-, Origin- und `X-Lotse`-Wächter ist für Browser-Angriffe tragfähig. Ein fremder Origin wird abgewiesen, und ein fremder Host (DNS-Rebinding) ebenfalls. Der benutzerdefinierte Header erzwingt einen Preflight, den der Server nie beantwortet.

Ein Befund ist kritisch. Die statische Route lässt auf Windows UNC-Pfade durch (`/static///host/share/x.css`). `Path.resolve()` kontaktiert dann den Fremdrechner, und die vorhandenen Traversal-Tests decken das nicht ab. Außerdem gibt es mehrere Logikfehler am Korrekturpfad (stilles Speichern ungültiger Werte, Kalender mit dem alten Datum) und eine Lücke bei der Maskierung im Altbestandsimport.

Der Server ist einfädig ohne Socket-Timeout. Er liest bei frühen Ablehnungen den Request-Body nicht, was unter Windows zu Verbindungsabbrüchen führen kann. Außerdem gibt es einige schwache oder umgebungsabhängige Tests.

Nicht geprüft wurden `ocr.py`, `extractor.py`, `explainer.py`, `harness.py`, `sweep.py` und `reflection.py`. Sie liegen außerhalb des Review-Umfangs und wurden nur zur Klärung von Aufrufen gelesen. Die Fallow-Strukturbefunde lagen nicht vor.

**Stand nach der inkrementellen Prüfung:** CR-01 ist behoben (siehe unten). Es gibt keinen offenen kritischen Befund mehr. Neu hinzugekommen sind WR-10, IN-13 und IN-14. Die Zähler im Frontmatter nennen nur offene Befunde: 0 kritisch, 10 Warnungen, 14 Hinweise.

## Inkrementelle Prüfung (Lückenschluss 01-10/01-11)

**Umfang:** `app.py` und `tests/test_design.py`, jeweils vollständig gelesen. Schwerpunkt war der Diff `git diff 0bd3c18 HEAD -- app.py tests/test_design.py`. Er umfasst die Commits `fef7e53` und `cc1c223` (Plan 01-10, CR-01). Plan 01-11 hat nur Daten importiert und Planungsdateien geändert (`78eb4b2`, `b3ac04f`: nur `.planning/ROADMAP.md`, `.planning/STATE.md`, SUMMARY). Quellcode hat er nicht verändert.
**diff_base:** `0bd3c187c80730eee630db864b4f01ace664da69`
**Frischer Testlauf:** `python -m pytest -q tests/test_design.py` → `27 passed in 12.53s`.

**Hinweis zu Zeilennummern:** Die Zeilenangaben der älteren Befunde zu `app.py` beziehen sich auf den Stand `0bd3c18`. Ab Zeile 168 hat sich der Code um 10 Zeilen nach unten verschoben: `_create_letter` steht jetzt bei 210-249, `main` bei 269-301. Die Befundtexte sind unverändert übernommen.

**Gegenprüfung CR-01:** Ich habe sie adversarial auf Windows 11 (10.0.26300) mit Python 3.14.6 durchgeführt. Dabei lief der echte `Handler._static` mit einem Rekorder auf `Path.resolve/stat/is_file/read_bytes`. Pfade außerhalb von `STATIC` waren blockiert, damit kein echter SMB-Zugriff entsteht. Für die Pfadbildung habe ich zusätzlich `ntpath.abspath` (`GetFullPathNameW`) beobachtet.

| Eingabe nach `/static/` | Ergebnis |
|---|---|
| `//host/share/x.css`, `%5c%5chost%5cshare`, `//?/C:/…` | lexikalisch abgelehnt (führendes `/`), kein Dateisystemaufruf |
| `C:/…`, `x:y`, `app.css::$DATA` | lexikalisch abgelehnt (`:`), kein Aufruf |
| `..`, `%2e%2e`, `..%5c`, `fonts/../..` | lexikalisch abgelehnt, kein Aufruf |
| `/static/` (leer), `//x.css` | abgelehnt, kein Aufruf |
| `%252e%252e` (doppelt kodiert) | nur einmal `unquote`, wird zu literalem `%2e%2e`, also harmlos |
| `.. /.. /requirements.txt`, `..\t/…`, `.. ./…` | erreicht `resolve()`. Windows lässt `.. ` als Namen stehen, das Ergebnis bleibt **innerhalb** `STATIC` (`…\static\.. \requirements.txt`), Antwort 404 |
| `...`, `.../app.css`, `. /app.css`, `app.css.`, `app.css `, `APP.CSS`, `app.css/` | erreicht `resolve()`. Windows kürzt Punkte und Leerzeichen am Segmentende. Das Ergebnis liegt innerhalb `STATIC`, `.../app.css` liefert **200** (siehe WR-10) |
| `. . /x` | `resolve()` gibt `\\?\C:\…\static\x` zurück. `is_relative_to` ist False, also 404. Die zweite Linie ist hier tragend |
| `NUL`, `fonts/NUL` | erreicht `resolve()`. `GetFullPathNameW` bildet ihn auf `\\.\NUL` ab, `_getfinalpathname` öffnet also das Gerät (siehe WR-10). Antwort 404 |
| `a%00.css`, 5000 Zeichen langer Name | erreicht `resolve()`/`is_file()`. Keine Ausnahme, Antwort 404 |

**Ergebnis:** Kein Pfad unter `/static` verlässt `web/static`. Kein Pfad erreicht mehr einen UNC- oder Netzwerkpfad, ein Laufwerk oder einen Datenstrom. Der ursprüngliche Angriff (SMB/NTLM über `//host/share`) ist geschlossen. CR-01 gilt damit als behoben. Die Zusage in Docstring und SUMMARY, abgelehnte Pfade würden „ohne Berührung des Dateisystems“ abgewiesen, gilt aber nur für die geprüften Muster. Windows-spezifische Namensnormalisierung und reservierte Gerätenamen erreichen `resolve()` weiterhin. Das steht als WR-10 unten.

## Critical Issues

### CR-01: Statische Route lässt UNC-Pfade durch (Windows), `resolve()` kontaktiert Fremdrechner

**Status: behoben in fef7e53/cc1c223 (01-10), erneut geprüft** am 2026-12-19T22:16:07Z. Die lexikalische Prüfung lehnt `//host/share`, `\\host\share`, Laufwerks- und Datenstrompfade sowie `.`/`..`-Segmente vor jedem Dateisystemzugriff ab. `is_relative_to` bleibt als zweite Linie und greift nachweislich (Fall `. . /x`). Eine Restlücke bei Windows-Namensnormalisierung und Gerätenamen wird als WR-10 geführt. Sie führt nicht aus `STATIC` heraus und nicht ins Netz.

**File:** `app.py:168-180`
**Issue:** `_static` entfernt das Präfix `/static/` und setzt den Rest in `STATIC / rel` ein. Beginnt `rel` mit `//` oder `\\` (das Backslash wird zuvor zu `/` umgewandelt), ist der Pfad auf Windows absolut. Die Anfrage `GET /static///angreifer/freigabe/x.css` ergibt `rel = "//angreifer/freigabe/x.css"`. Ich habe am Windows-Pfadmodell geprüft: `PureWindowsPath('C:/x/web/static') / '//angreifer/share/x.css'` ergibt `\\angreifer\share\x.css`, und das Basisverzeichnis fällt komplett weg. Danach ruft der Code `.resolve()` auf, bevor der Container-Check (`is_relative_to`) greift. `resolve()` öffnet den UNC-Pfad und baut damit eine SMB-Verbindung zum Fremdrechner auf. Unter Windows kann das einen NTLM-Anmeldeversuch auslösen und damit Hashes des angemeldeten Nutzers preisgeben.

Der Wächter hilft hier nicht. Eine fremde Webseite kann per `<img>` oder `<link>` einen No-CORS-GET an `http://127.0.0.1:8000/static///...` auslösen. Dabei fehlt der `Origin`-Header, und der `Host` stimmt, also lässt `_guard` die Anfrage durch (GET braucht kein `X-Lotse`). Die Windows-Plattform ist die Zielplattform des Projekts. Die Pfadbildung habe ich verifiziert; einen echten SMB-Aufruf habe ich nicht ausgelöst. Die vier Traversal-Fälle in `tests/test_design.py:26-37` decken `//`-Präfixe nicht ab.

**Fix:** Den Pfad vor jedem Dateisystemzugriff als relativ erzwingen und `resolve()` erst danach aufrufen.
```python
def _static(self, rel):
    rel = rel.replace("\\", "/")
    parts = [p for p in rel.split("/") if p]
    if (not parts or rel.startswith("/") or ":" in rel
            or any(p in (".", "..") for p in parts)):
        return self._json({"error": "Nicht gefunden"}, 404)
    try:
        target = (STATIC / Path(*parts)).resolve()
        ...
```
Zusätzlich einen Test mit `"/static///host/share/x.css"`, `"/static//x.css"` und `"/static/C:/Windows/win.ini"` aufnehmen.

## Warnings

### WR-01: Ungültige oder leere Korrekturwerte werden stillschweigend als "keine Frist" bzw. Leerwert gespeichert

**File:** `core.py:125-127` (mit `grader.normalize_date`), `app.py:254-256`, `web/static/app.js:109`
**Issue:** `normalize_date` gibt für jeden nicht erkannten Wert `None` zurück (zum Beispiel "15. Januar 2027", "31.12." oder einen Tippfehler). `correct_letter` behandelt `None` als gültige Korrektur und speichert `right = None` ("keine Frist"). Der Nutzer sieht trotzdem "Gespeichert im Korrektur-Gedächtnis." Das Korrektur-Gedächtnis lernt dann genau die falsche Aussage, nämlich dass der Brief keine Frist hat, und das Lern-Dashboard zeigt "nachher: leer". Nur die explizite Eingabe "none" oder "null" sollte `None` ergeben. Für `sender` und `action` wird ein leerer oder nur aus Leerzeichen bestehender Wert nach `strip()` als `""` gespeichert. Das HTML-Attribut `required` ist keine serverseitige Prüfung, und die JSON-Route nimmt `" "` an. Der Test `test_correction_route` prüft nur den Erfolgsfall und den kaputten JSON-Fall, nicht diesen Fall.
**Fix:**
```python
value = str(value).strip()
if not value:
    raise CoreError("Der richtige Wert darf nicht leer sein.")
if field == "deadline":
    right = normalize_date(value)
    if right is None and value.lower() not in ("none", "null", "keine"):
        raise CoreError("Bitte die Frist als TT.MM.JJJJ oder JJJJ-MM-TT angeben.")
else:
    right = value
```
Tests für ungültiges Datum und leeren Wert ergänzen.

### WR-02: Korrektur wirkt sich nicht auf Kalenderdatei und Übersicht aus

**File:** `core.py:138-151` (`ics_for`), `core.py:158-168` (`overview`)
**Issue:** `correct_letter` schreibt die Korrektur nur in `corrections` und setzt `corrected_at`. `pred_json` bleibt unverändert. `ics_for` und `overview` lesen weiter `pred_json`. Korrigiert eine Person eine falsche Frist (genau der Zweck des Formulars), liefert der Kalender-Download weiter das bekannte falsche Datum. Die Übersicht zeigt "Korrigiert: ja" neben dem alten Wert. Bei Fristen ist das ein fachlicher Fehler mit realem Schaden, denn die Person verlässt sich auf den Kalender. Hat der Brief zuvor keine Frist erkannt, die Person korrigiert aber auf ein Datum, bleibt `/ics/<id>` weiterhin 404.
**Fix:** Entweder die Korrektur nach `pred_json` zurückschreiben (innerhalb derselben Transaktion) oder `ics_for` und `overview` die jüngste Nutzerkorrektur aus `corrections` (`origin = 'user'`, `letter_id = ?`) überlagern lassen. Die Entscheidung dokumentieren und testen.

### WR-03: Altbestandsimport maskiert `right`/`wrong` nicht (DATA-03-Lücke)

**File:** `core.py:243-247`
**Issue:** `correct_letter` maskiert getippte Korrekturen mit `privacy.mask` (Kommentar "DATA-03"). `import_legacy` kopiert `right` und `wrong` aus der alten `memory.db` unverändert. Das alte `correct.py` (Stand `67b477e`, `git show 67b477e:correct.py`) speicherte `right = value` ohne Maskierung. Alte Nutzerkorrekturen können also Klartext-Namen oder IBANs enthalten, die jetzt in `lotse.db` landen und als Beispiele an das Modell gehen (`Memory.search` liefert sie an den Extraktions-Prompt). Der Test `test_import_copies_rows_as_legacy` kennt nur harmlose Werte.
**Fix:** Beim Import `right`, `wrong` und `masked_text` durch `privacy.mask` führen (idempotent genug für bereits Maskiertes) und einen Test mit einer IBAN im alten `right` ergänzen:
```python
payload = [(r[0], r[1], mask(r[2]), r[3],
            mask(r[4]) if r[4] else r[4], mask(r[5]) if r[5] else r[5], r[6]) for r in rows]
```

### WR-04: Frühe Ablehnungen lesen den Request-Body nicht, die Verbindung wird mit ungelesenen Daten geschlossen

**File:** `app.py:200-239`, `app.py:103-126`; `web/static/app.js:70-80`
**Issue:** Einwilligung (400), Dateityp (400), Content-Length (411/400/413) und Gäste-Wächter (403) antworten, ohne den Body zu lesen. Der Server nutzt HTTP/1.0 und schließt danach den Socket. Schließt TCP mit ungelesenen Empfangsdaten, sendet der Stack unter Windows (und teils anderswo) ein RST. Der Browser kann dann die bereits gesendete Antwort verwerfen und meldet fetch-Fehler statt der deutschen Meldung. Der häufigste Fall ist, dass die Person das Häkchen "Senden" vergisst und ein mehrere MB großes Foto gewählt hat. `app.js:73` verlässt sich bewusst darauf, dass der Server die Einwilligungsmeldung zeigt, und sendet den Body trotzdem. Das fängt nur das generische "Der Lotse ist nicht erreichbar" auf. Die Tests nutzen winzige Bodies (`SAMPLE` ist klein) und sehen das Problem deshalb nie.
**Fix:** Im JavaScript vor dem `fetch` prüfen: Ist `send` nicht angehakt, die Meldung lokal anzeigen und gar nichts senden (der Server bleibt zusätzlich verbindlich). Serverseitig bei Ablehnung bis zu einem Limit den Body verwerfen oder `Connection: close` mit gezieltem `rfile.read(min(length, N))` kombinieren. Einen Test mit mehreren MB Body und früher Ablehnung ergänzen.

### WR-05: Einfädiger Server ohne Socket-Timeout, ein leerer Socket blockiert die ganze App

**File:** `app.py:56`, `app.py:287`
**Issue:** `HTTPServer` bedient eine Verbindung nach der anderen. Die Handler-Klasse setzt kein `timeout` (`StreamRequestHandler.timeout = None`). Browser öffnen spekulativ Vorverbindungen (preconnect) und senden dann nichts. Ein solcher Socket lässt `serve_forever` in `rfile.readline()` hängen. Alle weiteren Anfragen, auch die zur Seite selbst, bleiben stecken. Gleiches gilt für einen Upload, dessen Body langsam oder gar nicht eintrifft (`self.rfile.read(length)` in `app.py:126`). Das ist keine Performance-Frage, sondern ein Verfügbarkeitsfehler: Die App friert scheinbar ein.
**Fix:** Mindestens `timeout = 30` als Klassenattribut von `Handler` setzen, die Zeitüberschreitung in `handle` abfangen und `ThreadingHTTPServer` erwägen. Bei Threads müsste die SQLite-Verbindung dann per Sperre geschützt werden, weil `check_same_thread=False` gesetzt ist.
```python
class Handler(BaseHTTPRequestHandler):
    timeout = 30
```

### WR-06: Produktionscode importiert aus dem Testverzeichnis

**File:** `app.py:270-276`
**Issue:** `--offline` fügt `tests/` in den `sys.path` ein und importiert `FakeLLM` aus `conftest`. `conftest` importiert `pytest` zur Importzeit. Die App funktioniert im Offline-Modus damit nur, wenn pytest installiert ist. Die Abhängigkeit ist über `requirements.txt` versteckt gedeckt (`pytest>=8.0` steht dort als Laufzeitabhängigkeit). Außerdem sitzen Testdoppel und Produktionspfad in derselben Datei, und die Antwort für Nicht-Goldbriefe bricht mit `StopIteration` ab (siehe IN-12).
**Fix:** `FakeLLM` in ein eigenes Modul (z. B. `offline_llm.py`) auslagern, das weder pytest noch `tests/` braucht. `conftest` und `app` importieren es von dort. Danach `pytest` aus den Laufzeitabhängigkeiten in eine Entwicklungsdatei verschieben.

### WR-07: Browser wird geöffnet, bevor der Server gebunden ist

**File:** `app.py:281-287`
**Issue:** `webbrowser.open(url)` läuft vor `HTTPServer((...))`. Der Socket wird erst im Konstruktor gebunden. Der Browser kann die Seite vor dem Bind anfordern und zeigt "Verbindung abgelehnt". Bei einem belegten Port (`OSError: Address already in use`) hat der Browser außerdem schon eine fremde oder tote Seite geöffnet, bevor der Fehler auftritt.
**Fix:** Den Server zuerst anlegen, dann den Browser öffnen, dann `serve_forever`:
```python
server = HTTPServer(("127.0.0.1", args.port), Handler)
if not args.no_open:
    webbrowser.open(url)
try:
    server.serve_forever()
```
Die Teststelle `test_server_binds_localhost` sucht den Text `HTTPServer(("127.0.0.1"` und bleibt dabei grün.

### WR-08: `test_photo_bytes_never_stored` prüft nichts

**File:** `tests/test_consent.py:96-105`
**Issue:** Der Test ersetzt `pipeline.read_letter` durch eine Lambda, die direkt `PII` liefert. Die Foto-Bytes (`FOTO-MARKER-7f3a`) erreichen daher weder `ocr` noch das Modell noch die Datenbank. Die Zusicherung `b"FOTO-MARKER-7f3a" not in db_bytes` ist trivial wahr und würde auch bei einem Fehler grün bleiben, der Bilddaten ablegt. Der Test gibt eine Sicherheit vor, die er nicht liefert.
**Fix:** `read_letter` nicht ersetzen. Stattdessen das echte `ocr.read_letter` mit einem Fake-LLM laufen lassen, das die Bildantwort liefert, oder `_image_block` und `Image.open` auf ein echtes kleines Bild anwenden. Dann prüfen, dass die Roh-Bytes weder in `lotse.db` noch im WAL vorkommen.

### WR-09: `test_pilot_branch_preserved` hängt vom lokalen Git-Zustand ab

**File:** `tests/test_pilot_removed.py:41-45`, `:56-60`
**Issue:** Der Test ruft `git cat-file -e pilot/residence:<datei>` auf. In einem frischen Klon, einem CI-Lauf oder einem Worktree ohne diesen lokalen Zweig scheitert er, ohne dass der Code fehlerhaft wäre. `test_mcp_notes_exist` liest `.planning/research/MCP.md`, also ein Planungsartefakt, das in einem Release-Archiv fehlen kann. Beide Tests prüfen Repository-Zustand, nicht Verhalten, und machen die Suite umgebungsabhängig.
**Fix:** Mit `pytest.skip` abfangen, wenn `git` oder der Zweig fehlt, oder die Tests in ein Prüfskript für Maintainer auslagern.

### WR-10: Windows-Namensnormalisierung und Gerätenamen umgehen die lexikalische Prüfung in `_static` (neu, 01-10)

**File:** `app.py:174-182`
**Issue:** Die neue Segmentprüfung vergleicht nur exakt mit `"."` und `".."` und lehnt `:` ab. Windows normalisiert Pfadsegmente aber selbst, und zwar erst in `resolve()`:

1. **Reservierte Gerätenamen:** Ein Segment `NUL` (auch `fonts/NUL`) passiert die Prüfung. Auf dieser Maschine (Windows 11, 10.0.26300) bildet `GetFullPathNameW` `C:\…\web\static\fonts\NUL` auf `\\.\NUL` ab. Das ist mit `ntpath.abspath` belegt. `Path.resolve()` ruft `_getfinalpathname` auf, also `CreateFileW`, und öffnet damit das Gerät `\Device\Null`, bevor eine Ablehnung greift. Unter Windows 10 gilt dasselbe auch für `CON`, `AUX`, `PRN`, `COM1`-`COM9` und `LPT1`-`LPT9`, dort sogar mit Endung (`COM1.css`). Das Öffnen eines COM-Ports, etwa eines virtuellen Bluetooth-Ports, kann blockieren. Auf dem einfädigen Server (WR-05) würde das die ganze App anhalten. Das letzte Szenario habe ich nicht ausgelöst, es ist ein abgeleitetes Risiko. Der Plan hat Gerätenamen als T-01-44 bewusst akzeptiert. Der Docstring („rejected before any file system access“) und die SUMMARY („kein einziger Dateisystemaufruf“) behaupten aber mehr, als der Code leistet. Auslösen kann das jede fremde Webseite per `<img src="http://127.0.0.1:8000/static/fonts/NUL">`, denn GET braucht kein `X-Lotse`.
2. **Punkte und Leerzeichen am Segmentende:** `/static/./app.css` endet absichtlich mit 404 (Testfall in `tests/test_design.py:96`). `/static/.../app.css`, `/static/. /app.css`, `/static/app.css.` und `/static/app.css%20` liefern dagegen **200** mit `app.css`. Das habe ich mit dem echten `Handler._static` nachgeprüft. Windows kürzt `...` und `. ` zu `.`. Aus `STATIC` heraus führt keiner dieser Fälle: `.. /.. /requirements.txt` bleibt literal innerhalb `STATIC`, und `is_relative_to` fängt den Rest ab (`. . /x` ergibt `\\?\…`, Antwort 404). Die Prüfung ist trotzdem nicht so dicht, wie sie wirkt. Ihre Wirksamkeit hängt vom Verhalten der Windows-Version ab und nicht vom Code.

**Fix:** Eine positive Liste für Segmente statt einer Sperrliste verwenden und reservierte Namen ausdrücklich abweisen (`ntpath.isreserved` gibt es ab Python 3.13 auf allen Plattformen; `os.path.isreserved` dagegen nur unter Windows):
```python
SEGMENT = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*")

def _static(self, rel):
    rel = rel.replace("\\", "/")
    parts = rel.split("/")
    if (not rel or any(not SEGMENT.fullmatch(p) or p.endswith(".") for p in parts)
            or ntpath.isreserved("\\".join(parts))):  # import ntpath
        return self._json({"error": "Nicht gefunden"}, 404)
    ...
```
`SEGMENT` lehnt leere Segmente ab, ebenso führende Punkte, `:`, Leerzeichen, `?`, `*` und NUL. Der zusätzliche Test für `p.endswith(".")` fängt Fälle wie `app.css.` ab. Testfälle `"/static/fonts/NUL"`, `"/static/.../app.css"`, `"/static/. /app.css"`, `"/static/app.css."` und `"/static/COM1.css"` in `test_static_rejects_before_filesystem_access` aufnehmen. Sie müssen 404 und null Aufrufe ergeben. Den Docstring an das tatsächliche Verhalten anpassen.

## Info

### IN-01: Überflüssiger Fehlerfang um `Path.is_file()` (necessity)

**File:** `app.py:216-219`
**Category:** necessity
**Issue:** `try: found = path.suffix == ".txt" and path.is_file() / except (OSError, ValueError)` fängt Fehler, die `Path.is_file()` bereits selbst abfängt. Ich habe unter Python 3.14.6 `Path("a\x00.txt").is_file()` geprüft: Das Ergebnis ist `False`, es gibt keine Ausnahme. `pathlib` schluckt `ValueError` und die üblichen `OSError`-Fälle. Der Pfad stammt außerdem aus `Path(...).name`, kann also keinen Verzeichnisanteil haben. Das ist eine Einschätzung auf Basis des Standardbibliotheksverhaltens, nicht aus dem Repository belegbar, daher Info.
**Fix:** Den `try`-Block entfernen und `found = path.suffix == ".txt" and path.is_file()` schreiben.

### IN-02: `LETTER_ID` lässt einen angehängten Zeilenumbruch zu

**File:** `app.py:35`, `app.py:160`, `app.py:242`
**Issue:** `re.match(r"^[0-9a-f]{10}$")` akzeptiert `"0123456789\n"`, weil `$` vor einem abschließenden Zeilenumbruch greift. Über `unquote` in `do_GET` ist das auf `/ics/` erreichbar (`%0A`). Es endet derzeit in 404, weil die Datenbank diese ID nicht kennt. Die Prüfung ist aber nur durch diesen Zufall dicht, und `Content-Disposition` wird aus der ungeprüften ID gebaut.
**Fix:** `LETTER_ID.fullmatch(letter_id)` verwenden oder das Muster mit `\Z` abschließen.

### IN-03: `.ics` hat bei jedem Abruf eine neue UID und ungefaltete Zeilen

**File:** `ics.py:20`, `ics.py:24-29`
**Issue:** `UID:{uuid.uuid4()}` ändert sich bei jedem Download. Wer die Datei zweimal importiert, hat zwei Termine. Außerdem faltet `make_ics` keine Zeilen über 75 Oktette (RFC 5545 §3.1). Lange Beschreibungen mit Absender und Erklärungstext werden von strengen Clients abgelehnt oder abgeschnitten.
**Fix:** UID aus der Brief-ID ableiten (`f"{letter_id}@behoerden-lotse"`, Parameter ergänzen) und Zeilen falten.

### IN-04: Toter Zustand und doppelte Pfadkonstante

**File:** `app.py:49`, `app.py:275`, `app.py:36` mit `viewer.py:20`
**Issue:** `STATE["offline"]` wird gesetzt, aber nirgends gelesen (Suche im Repo ergibt nur die Zuweisung). Eine Offline-Kennzeichnung in der Oberfläche fehlt deshalb: Wer mit `--offline` startet, sieht unter Umständen vorbereitete Antworten und hält sie für echte Analyse. `BASELINE_PATH` (`app.py`) und `OUT` (`viewer.py`) benennen dieselbe Datei und können auseinanderlaufen.
**Fix:** Entweder einen sichtbaren Offline-Hinweis rendern oder den Schlüssel entfernen. Die Pfadkonstante aus `viewer.OUT` ableiten, ohne dass `app` das schwere `sweep` importiert (kleine gemeinsame Konstante in `config`).

### IN-05: Idempotenz des Imports und Fehlerbehandlung für fremde Dateien

**File:** `core.py:220-228`, `core.py:243-248`
**Issue:** (a) Das Unique-Index `(source_id, field)` greift bei `source_id IS NULL` nicht, weil NULL-Werte in SQLite verschieden sind. Das alte Schema erlaubt NULL. Ein zweiter Lauf fügt solche Zeilen erneut ein, entgegen der Zusage "ein zweiter Lauf ändert nichts". Der Dry-Run zählt sie konsistent als neu, deckt das also nicht auf. (b) Nur `OperationalError` wird abgefangen. Ist die Quelle keine SQLite-Datei, wirft `execute` `sqlite3.DatabaseError` ("file is not a database"), und das CLI zeigt einen Traceback. Ein `NOT NULL`-Verstoß (`created_at`) rollt zwar alles zurück, endet aber ebenfalls im Traceback.
**Fix:** Zeilen ohne `source_id` mit einer festen Ersatz-ID (zum Beispiel `legacy-<rowid>`) importieren oder nach `(masked_text, field, right)` deduplizieren. `sqlite3.DatabaseError` und `IntegrityError` in `CoreError` mit klarer Meldung umwandeln.

### IN-06: GET-Routen ohne Ausnahmebehandlung, 500-Antworten geben Ausnahmetext preis

**File:** `app.py:128-147`, `app.py:197-198`
**Issue:** `do_POST` fängt alle Ausnahmen. `do_GET` nicht. Ein Fehler in `overview()` oder `dashboard()` (zum Beispiel beschädigtes `pred_json`) bricht den Handler ab, `socketserver` schließt die Verbindung ohne Antwort, und der Browser zeigt "Verbindung zurückgesetzt". Umgekehrt gibt `do_POST` bei Ausnahmen `f"{type(exc).__name__}: {exc}"` an den Client zurück. Bei Modellfehlern kann `exc` Teile der Modellantwort oder des Briefinhalts enthalten. Lokal ist das tolerabel, im Widerspruch zum Datenschutzanspruch aber unnötig.
**Fix:** Einen gemeinsamen Wrapper für beide Methoden einführen, der intern protokolliert und dem Client eine feste Meldung liefert. Details nur auf dem Server ausgeben.

### IN-07: Keine `frame-ancestors`-Einschränkung und kein `no-store` für Briefseiten

**File:** `app.py:41-45`
**Issue:** `default-src 'self'` schränkt das Einbetten in fremde Seiten nicht ein. `frame-ancestors` fällt nicht auf `default-src` zurück. Eine fremde Seite kann die App also in einem unsichtbaren iframe einbetten (Clickjacking auf Einwilligungsfelder). Den Upload selbst kann sie nicht auslösen, aber Vorschläge für Häkchen sind möglich. Antworten mit Briefinhalt (`/uebersicht`, `/ics/`, Ergebnisfragment) tragen kein `Cache-Control: no-store`, bleiben also im Browser-Cache.
**Fix:** `frame-ancestors 'none'` in den Standard-CSP-Wert aufnehmen (die Baseline-Ausnahme `frame-ancestors 'self'` bleibt) und `Cache-Control: no-store` für alle nicht-statischen Antworten setzen. Die Tests, die `== "default-src 'self'"` prüfen, entsprechend anpassen.

### IN-08: Unbekanntes Modell ergibt stillschweigend Kosten 0

**File:** `llm.py:25-28`
**Issue:** `cost_eur` gibt `0.0` zurück, wenn `resp.model` nicht in `prices_usd_per_mtok` steht. Liefert die API einen datierten Modellnamen oder einen Fallback, den die Konfiguration nicht kennt, werden Kosten ohne Hinweis untererfasst, und `budget_warning` meldet zu niedrige Werte.
**Fix:** Bei unbekanntem Modell eine Warnung ausgeben oder einen Präfix-Abgleich (`startswith`) versuchen.

### IN-09: Kleinigkeiten in CLI und Hinweistexten

**File:** `pipeline.py:65`, `pipeline.py:68-69`, `pipeline.py:82-83`
**Issue:** Die Kalenderadresse ist mit `http://localhost:8000/ics/` fest verdrahtet, auch wenn die App auf einem anderen Port läuft und die CLI gar keinen Server startet. Der Korrekturhinweis nennt `python correct.py <id> ...` ohne `--db`, obwohl der Brief in einer mit `--db` angegebenen Datei liegt. `--learn` ohne `--store` wird ohne Meldung verworfen, obwohl der Hilfetext darauf hinweist. Das ist für eine Einwilligungsfunktion verwirrend.
**Fix:** Den Hinweis aus dem tatsächlichen Port und `--db` bauen, und bei `--learn` ohne `--store` eine Warnung ausgeben.

### IN-10: Viewer: nicht maskierter Wert und Ersetzungsreihenfolge

**File:** `viewer.py:208-210`, `viewer.py:26`
**Issue:** `__GAIN__` wird ohne die `</`-Ersetzung eingesetzt (`json.dumps(learning_gain(runs))`), während `__RUNS__` und `__RULES__` sie bekommen. `GAIN.version` stammt aus den Läufen und könnte `</script>` enthalten. Das ist im Sandbox-Frame begrenzt, aber inkonsistent. Außerdem ersetzt die Kette `.replace` nacheinander: Enthält ein Notizfeld in `runs.jsonl` den Text `__RULES__`, wird er im nächsten Schritt ersetzt. Die Variable `l` in `load_runs` ist mehrdeutig (E741).
**Fix:** Alle drei Werte durch dieselbe Hilfsfunktion `safe_json` führen und in einem Schritt (`re.sub` mit Dict) einsetzen.

### IN-11: Rest eines entfernten Attributs in Tests

**File:** `tests/test_usage.py:48-52`
**Issue:** Das `autouse`-Fixture setzt `llm.USAGE_PATH` mit `raising=False`. Das Attribut existiert nicht mehr (`test_usage_file_path_removed` prüft das). Die Zeile ist toter Code, der die Absicht verdeckt.
**Fix:** Zeile entfernen.

### IN-12: Offline-Modus bricht bei Briefen außerhalb des Goldsets mit `StopIteration` ab

**File:** `tests/conftest.py:33` (genutzt über `app.py:273`)
**Issue:** `next(e for e in self.gold if ...)` hat keinen Standardwert. Lädt eine Person im Offline-Modus einen eigenen Brief hoch, endet das in einer `StopIteration`. `do_POST` zeigt "StopIteration: " ohne Erklärung an. Einen Hinweis wie "Im Offline-Modus nur Beispielbriefe" gibt es nicht.
**Fix:** Im Offline-Modus Uploads außerhalb der Beispiele mit einer deutschen Fehlermeldung ablehnen oder `next(..., None)` verwenden und eine klare Ausnahme auslösen.

### IN-13: Traversal-Tests zielen auf eine Endung, die der Typfilter ohnehin sperrt; die zweite Linie `is_relative_to` ist ungetestet (neu, 01-10)

**File:** `tests/test_design.py:30-39`, `tests/test_design.py:98-101`; `app.py:183`
**Issue:** Alle Traversal-Fälle zielen auf `app.py`. `.py` steht nicht in `STATIC_TYPES`, deshalb gäbe `_static` auch ohne Segmentprüfung und ohne `is_relative_to` 404 zurück. Die Zusicherung `b"import" not in body` beweist also nichts über die Eindämmung. Ein echtes Ziel gäbe es: `requirements.txt` im Projektwurzelverzeichnis hat die erlaubte Endung `.txt`. Die Docstring-Zusage „the is_relative_to check stays as a second line“ ist durch keinen Test abgesichert. Würde jemand die Zeile entfernen, bliebe die Suite grün. Dass diese Linie tragend ist, zeigt der Fall `. . /x`: `resolve()` liefert dort `\\?\C:\…`, und nur `is_relative_to` weist ihn ab.
**Fix:** In `test_static_unknown_suffix_is_404` (oder einem neuen Test) `STATIC` auf ein Unterverzeichnis von `tmp_path` setzen und daneben eine `geheim.txt` anlegen. Dann prüfen, dass `/static/../geheim.txt` und eine Junction/ein Symlink in `STATIC`, der auf `geheim.txt` zeigt, 404 liefern. Der Symlink-Fall prüft gezielt die zweite Linie.

### IN-14: Der Test-Rekorder erkennt Geräteabbildung nicht und deckt nur vier `Path`-Methoden ab (neu, 01-10)

**File:** `tests/test_design.py:55-77`
**Issue:** `_record_fs_calls` bewertet `inside` rein lexikalisch über `os.path.normpath`. `…\static\fonts\NUL` zählt daher als „innen“, obwohl Windows den Pfad auf `\\.\NUL` abbildet (siehe WR-10). Der Rekorder lässt den Aufruf durch und meldet ihn nicht als außen. Außerdem ersetzt er nur `Path.resolve/stat/is_file/read_bytes`. Ein späterer Umbau auf `os.path.realpath`, `open()` oder `Path.exists()` würde unbemerkt am Rekorder vorbeilaufen. Dann wäre auch das Blockieren von Außenpfaden wirkungslos, das der Docstring zusichert („never reaches the original method“). Der Rekorder taugt für den aktuellen Code, ist aber an dessen genaue Aufrufe gebunden.
**Fix:** Im Rekorder zusätzlich `ntpath.isreserved` (ab 3.13, plattformunabhängig) prüfen und solche Pfade als außen werten. Ergänzend `os.stat` und `builtins.open` für die Dauer der Anfrage überwachen. Oder, einfacher: mit WR-10 eine positive Segmentliste einführen und den Rekorder auf „kein Aufruf bei Ablehnung“ beschränken, wie es heute schon geschieht.

---

_Reviewed: 2026-12-19T22:16:07Z (inkrementell; Erstprüfung 2026-12-19T12:00:00Z)_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
