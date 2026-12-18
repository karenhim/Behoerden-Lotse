# Stack-Recherche: Quellen-Abruf, Änderungserkennung und Template-UI

**Projekt:** Behörden-Lotse (Repo: Behoerden-Lotse)
**Dimension:** Stack für die NEUEN Fähigkeiten (geplanter Abruf amtlicher Berliner/BAföG-Quellen, Änderungserkennung, mehrseitige deutsche UI). Das bestehende System (`.planning/codebase/STACK.md`) wird nicht neu bewertet.
**Recherchiert:** 2026-12-18
**Gesamt-Konfidenz:** MEDIUM-HIGH (Versionen und Plattformverhalten direkt geprüft; Rechtslage/AGB der Quellen ist eine Teamentscheidung, siehe unten)

**Harte Randbedingung:** Python + Standardbibliothek-`http.server` + SQLite + Anthropic SDK. Kein neues Web-Framework. Eine Template-Bibliothek und ein HTML-Parser sind keine Frameworks und bleiben im Rahmen.

## Kurzempfehlung (Roadmap-relevant)

Nur **zwei neue Pflicht-Abhängigkeiten**: `jinja2` (Templates) und `beautifulsoup4` (HTML-Text). Alles andere (HTTP, robots.txt, Hashing, Diff, Scheduling, Migrationen) kommt aus der Standardbibliothek. `pypdf` ist bereits vorhanden und wird nur angehoben.

| Aufgabe | Empfehlung | Konfidenz |
|---------|------------|-----------|
| HTTP-Abruf | `urllib.request` (stdlib), dünner eigener Wrapper | HIGH |
| HTML zu Text | `beautifulsoup4` 4.15 mit Parser `html.parser` + CSS-Selektor pro Quelle | MEDIUM-HIGH |
| PDF-Text | `pypdf` (bereits da), Version anheben | MEDIUM-HIGH |
| Änderungserkennung | `hashlib.sha256` auf normalisiertem Text + `difflib.unified_diff` | HIGH |
| robots.txt | `urllib.robotparser` zum Parsen, aber robots.txt selbst laden (nicht `.read()`) | HIGH |
| Scheduling | Windows Task Scheduler ruft CLI auf; zusätzlich Button im Dashboard | HIGH |
| DB-Schema | `PRAGMA user_version` + nummerierte `.sql`-Dateien, kein ORM | HIGH |
| Templates | `jinja2` 3.1.6 mit Autoescape, Dateien unter `templates/` | HIGH |

## Empfohlener Stack

### Neue Kernbausteine

| Technologie | Version | Zweck | Warum |
|-------------|---------|-------|-------|
| `jinja2` | `>=3.1.6,<4` (aktuell 3.1.6) | Server-seitige deutsche HTML-Seiten aus Dateien | Schleifen/Bedingungen für die Hierarchie Behörde > Ziel > Meilenstein > Briefkarte nötig; **Autoescape ist Pflicht**, weil Brieftext (auch maskiert) und abgerufener Fremdinhalt ins HTML gelangen. Einzige Zusatz-Abhängigkeit: `markupsafe`. Auf Python 3.14.6 getestet (Rendern + Escaping). |
| `beautifulsoup4` | `>=4.15,<5` (aktuell 4.15.0) | Hauptinhalt aus HTML-Seiten ziehen | Reines Python, kein Binärrad (kein lxml-Build auf Windows nötig), CSS-Selektoren (`select_one("main")`) pro Quelle machen die Extraktion **deterministisch**. Auf Python 3.14.6 getestet. Zieht `soupsieve` nach. |
| `urllib.request` + `urllib.robotparser` | stdlib | Abruf, robots.txt | Abruf ist selten (täglich/wöchentlich, wenige Dutzend URLs), synchron, kein Async nötig. Null neue Abhängigkeiten. |
| `hashlib`, `difflib`, `unicodedata`, `re` | stdlib | Normalisieren, Hashen, Diff | Reicht vollständig; siehe Muster unten. |
| `sqlite3` | stdlib (SQLite 3.50.4 auf Python 3.14.6) | Eine DB für Fälle, Meilensteine, Quellen, Lernereignisse | `STRICT`-Tabellen (ab SQLite 3.37), JSON-Funktionen und WAL sind verfügbar. |
| Windows Task Scheduler | OS | Zeitgesteuerter Abruf | Läuft unabhängig vom Webserver und holt verpasste Läufe nach (siehe unten). |

### Bestehende Bibliotheken, die angepasst werden

| Bibliothek | Aktuell in `requirements.txt` | Empfehlung | Hinweis |
|------------|-------------------------------|------------|---------|
| `pypdf` | `>=5.0` | `>=7.4,<8` (aktuell 7.4.1, 2026-12-17) | `PdfReader(...).pages[i].extract_text()` bleibt die API. Bestehende Tests laufen lassen; wegen großer Versionssprünge (5 auf 7) bewusst anheben und prüfen. |
| `anthropic` | `>=1.0` | Untergrenze auf die tatsächlich getestete Version setzen (aktuell 2.22.0) | Siehe Fallstrick „httpx2“. |
| `pytest` | `>=8.0` | unverändert | aktuell 9.2.0; keine Eile. |
| `pyyaml` | `>=6.0` | unverändert | Quellen-Allowlist kann in `config.yaml` bzw. eigener `sources.yaml` liegen. |

### Entwicklungswerkzeuge

| Werkzeug | Zweck | Hinweis |
|----------|-------|---------|
| `pytest` + gespeicherte HTML/PDF-Fixtures (`tests/fixtures/sources/`) | Offline-Tests für Extraktion, Normalisierung, Diff | Kein Netz in Tests; `fetch`-Funktion wird wie das Fake-Modell injiziert (gleiches Muster wie `tests/conftest.py`). |
| `requirements.lock` (`pip freeze`) | Reproduzierbarkeit für die Demo | Es gibt keine Lockdatei; vor dem 05.01. einmal einfrieren. |

## Entscheidungen im Detail

### 1. HTTP-Abruf: `urllib` statt `requests`/`httpx`

**Empfehlung:** `urllib.request` mit eigenem Opener, ca. 60-80 Zeilen in `sources/fetch.py`.

Begründung:
- Last ist minimal (täglich/wöchentlich, einstellige bis niedrige zweistellige URL-Zahl). Verbindungspools, HTTP/2, Async bringen nichts.
- Anforderungen sind mit stdlib erfüllbar: eigener `User-Agent`, `timeout`, `If-None-Match`/`If-Modified-Since` (ETag/Last-Modified aus der DB), Größenlimit durch `resp.read(MAX+1)`, `Accept-Encoding: identity` (vermeidet manuelles gzip), **Redirects manuell** (Handler, der 3xx nicht folgt; Schleife prüft jeden Hop gegen die Allowlist, max. 3-5 Hops).
- `requests` (2.34.2) wäre eine zusätzliche Abhängigkeit ohne Gewinn. `httpx` ist kein Argument mehr: Das aktuelle `anthropic` 2.22.0 hängt von **`httpx2`** ab (nicht `httpx`); „zufällig schon installiert“ stimmt also für `httpx` nicht mehr, und `httpx2` ist ein junges Paket, auf das sich der Abruf nicht stützen sollte.
- Windows-Zertifikate: `ssl.create_default_context()` nutzt den Windows-Speicher. `truststore`/`certifi` nicht nötig.

Wrapper-Pflichten (Pitfalls siehe PITFALLS.md): Allowlist-Prüfung **vor** jedem Request und nach jedem Redirect, nur `https`, Timeout 20-30 s, Größenlimit (z. B. 5 MB HTML / 20 MB PDF), Ergebnis als Datensatz `{status, final_url, etag, last_modified, content_type, body|None, fehler}` statt Exceptions nach oben.

Konfidenz: HIGH.

### 2. HTML zu Text: BeautifulSoup + Selektor pro Quelle (nicht trafilatura)

**Empfehlung:** `beautifulsoup4` mit `html.parser`. In der Allowlist steht pro Quelle ein CSS-Selektor für den Hauptinhalt (z. B. `main`, `#content`) und optional Selektoren zum Entfernen (`nav`, `footer`, `.breadcrumb`, Cookie-Banner).

Begründung:
- Für Änderungserkennung zählt **Reproduzierbarkeit**, nicht „schönster Artikeltext“. Heuristische Extraktoren (trafilatura) können bei kleinen Seitenänderungen andere Blöcke wählen und erzeugen dann Scheinänderungen.
- Die Quellen sind wenige, bekannte amtliche Seiten (service.berlin.de, berlin.de, stw.berlin, bafög.de, BMBF/BMFTR). Ein Selektor je Seite ist überschaubar und im Team prüfbar.
- `trafilatura` 2.4.0 zieht `lxml`, `courlan`, `htmldate`, `urllib3`, `charset_normalizer`, `certifi` nach: schwer, viele Binärräder, für diese Aufgabe überdimensioniert.
- `selectolax` (1.0.2) ist schnell, aber Geschwindigkeit ist hier irrelevant; ein Binärrad mehr ohne Nutzen. `lxml` (6.2.1) dito.

**Wichtig (getestet):** `soup.get_text("\n", strip=True)` zerreißt Inline-Tags in eigene Zeilen („Antrag bis / 15. / Mai“). Stattdessen blockweise extrahieren (`p, li, h1-h6, td, th, dt, dd`), je Block `" ".join(block.stripped_strings)`, Blöcke mit Zeilenumbruch verbinden. Dann ist der Diff lesbar.

Konfidenz: MEDIUM-HIGH. Selektoren je Quelle müssen am echten Seitenaufbau geprüft werden (Phase-Aufgabe, nicht Stack-Frage).

### 3. PDF-Text: `pypdf`

- Bereits im Projekt (`ocr.py` Zeile 52-54), keine neue Abhängigkeit. Für digitale PDFs von Behörden/Ministerien ausreichend.
- Hash auf **extrahiertem, normalisiertem Text**, nie auf den PDF-Bytes (Metadaten wie Erstellzeit ändern die Bytes ohne inhaltliche Änderung).
- Leerer Text (gescanntes PDF) als eigener Status `kein_text` markieren, nicht als „leer = unverändert“. Kein OCR im Abrufpfad (Kosten/Komplexität); das Team sieht die Markierung im Dashboard.
- Größenlimit und Seitenlimit setzen, `extract_text` im geplanten Lauf (eigener Prozess) ausführen, damit defekte PDFs nur den Lauf, nicht den Webserver treffen.
- Nicht nötig: `pdfminer.six`, `pymupdf` (2.2, AGPL/Lizenzfrage und Binärrad).

Konfidenz: MEDIUM-HIGH (pypdf-Sprung 5 auf 7: Tests laufen lassen).

### 4. Änderungserkennung: Hash auf normalisiertem Text + `difflib`

Zweistufig:
1. **Billiger Abbruch:** Antwort `304 Not Modified` (ETag/Last-Modified) oder identischer Roh-Hash: nichts weiter tun, nur `zuletzt_geprüft` setzen.
2. **Entscheidung über Normaltext:** `unicodedata.normalize("NFKC")`, Leerraum zusammenfassen, Zeilen trimmen, pro Quelle konfigurierbare Ignorier-Muster (`re`, z. B. „Stand: …“, Zähler, Datum im Footer). `sha256` über das Ergebnis. Nur wenn sich dieser Hash ändert, entsteht ein **Änderungsvorschlag**.
3. **Anzeige für das Team:** `difflib.unified_diff(alt.splitlines(), neu.splitlines(), lineterm="", n=2)`, im Template mit Klassen für `+`/`-` einfärben (Autoescape bleibt an). `difflib.HtmlDiff` nicht verwenden (Tabellen-HTML, schwer zu stylen, am Autoescape vorbei).
4. **Speichern:** Jeder Abruf-Snapshot (Hash, normalisierter Text, Zeit, Status) in der DB; Vorschlagsstatus `offen | übernommen | verworfen`. Das Meilenstein-Template ändert sich **nur** nach Teambestätigung (Projektentscheidung).

Optional später: kurze deutsche Zusammenfassung der Änderung über den vorhandenen `llm.py` (keine neue Abhängigkeit), klar als KI-Entwurf markiert. Nicht für v1-Slice.

Konfidenz: HIGH.

### 5. robots.txt: `urllib.robotparser` zum Parsen, eigenes Laden

**Gemessen am 2026-12-18:**
- `service.berlin.de/robots.txt` antwortet **403** (auch mit eigenem User-Agent), Seiten selbst liefern 200. `RobotFileParser.read()` wertet 401/403 als **`disallow_all = True`**; die Standardbibliothek würde die zentrale Berliner Quelle also komplett sperren. Nach RFC 9309 gilt ein 4xx auf robots.txt dagegen als „nicht vorhanden“ (Zugriff erlaubt), 5xx als „alles gesperrt“.
- `www.berlin.de` verlangt in der robots.txt ausdrücklich: eindeutiger, identifizierender `User-Agent` und vollständige Einhaltung des Robots Exclusion Protocol; Kontakt `webmaster@berlinonline.net`; Sperrung jederzeit möglich.
- `www.bmbf.de` / `bmftr.bund.de`: `Crawl-delay: 30`, `Disallow: /DE/Service/`.
- `bafög.de` (IDN, Punycode `www.xn--bafg-7qa.de`): `Disallow` u. a. `/bafoeg/de/services/`. Der Abruf mit dem Unicode-Hostnamen (`bafög.de`) scheitert mit HTTP 400, **Punycode-Host in der Allowlist verwenden**.
- Python 3.14.6: `robotparser` versteht `*` und `$` in Pfaden (getestet), `crawl_delay()` und `site_maps()` funktionieren. Ältere Python-Versionen nicht verlässlich, deshalb Python >= 3.12 festlegen und im Test absichern.

**Vorgehen:** robots.txt mit dem eigenen Wrapper laden (gleicher User-Agent), Statuscode selbst auswerten (2xx: `rp.parse(zeilen)`; 4xx: erlaubt, aber im Quellenstatus vermerken; 5xx/Netzfehler: heute nicht abrufen), pro Host cachen (24 h), `Crawl-delay` respektieren (Minimum z. B. 5 s zwischen Anfragen je Host).

**Offene Teamentscheidung (nicht technisch lösbar):** service.berlin.de mit 403 auf robots.txt. RFC-konform erlaubt, aber die Berlin-AGB sprechen von „fully compliant“. Empfehlung: Seitenzahl klein halten, Frequenz niedrig, identifizierender User-Agent mit Kontaktadresse, und `webmaster@berlinonline.net` kurz anschreiben; Entscheidung dokumentieren. Alternativ diese Quelle nur manuell pflegen (Kopie speichern, Team prüft). Konfidenz der Rechtseinschätzung: LOW (keine Rechtsberatung).

User-Agent-Vorschlag: `BehoerdenLotse-Capstone/0.1 (+Kontakt-E-Mail des Teams; HTW Berlin Studienprojekt)`. Keine persönlichen Daten außer einer Team-Kontaktadresse.

Konfidenz technisch: HIGH. Konfidenz Rechtsrahmen: LOW.

### 6. Scheduling unter Windows: Task Scheduler plus Button

**Empfehlung:** Der Abruf ist ein eigenes CLI-Kommando (`python -m sources.run --due`), das die DB öffnet, fällige Quellen abruft und endet. Zwei Auslöser, **gleiche Funktion**:

1. **Windows Task Scheduler** (täglich, früh morgens). Wichtig ist „verpasste Läufe nachholen“ (`StartWhenAvailable`), weil Laptops schlafen. Das geht nicht mit `schtasks /Create`-Schaltern, sondern per PowerShell:
   ```powershell
   $a = New-ScheduledTaskAction -Execute "C:\Pfad\.venv\Scripts\python.exe" -Argument "-m sources.run --due" -WorkingDirectory "C:\Pfad\BriefBuddy"
   $t = New-ScheduledTaskTrigger -Daily -At 06:30
   $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
   Register-ScheduledTask -TaskName "BehoerdenLotse-Quellen" -Action $a -Trigger $t -Settings $s
   ```
2. **Button „Jetzt prüfen“ im Lern-Dashboard** startet dasselbe als Hintergrund-Thread bzw. Unterprozess (`subprocess.Popen`). Entspricht der Nutzerforderung „beides“ (automatisch und per Hand).

Warum nicht im Serverprozess: `HTTPServer` ist einthreadig, ein hängender Abruf würde die UI blockieren; der Server läuft nicht ständig; ein Absturz beim PDF-Parsen darf die Demo nicht treffen. Der Lauf schreibt in SQLite, die UI liest nur gespeicherte Kopien (Projektregel: kein Live-Abruf während einer Anfrage).

SQLite bei zwei Prozessen: `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, kurze Transaktionen, **eine Verbindung pro Thread/Request**.

Optional und billig: `ThreadingHTTPServer` (stdlib) statt `HTTPServer`, falls der Button einen Thread startet; dann ebenfalls Verbindung pro Request.

Konfidenz: HIGH.

### 7. SQLite-Schema und Migrationen ohne ORM

**Empfehlung:** Ordner `migrations/` mit `001_init.sql`, `002_...sql`; kleiner Runner (ca. 30 Zeilen) in `db.py`:
- Aktuelle Version über `PRAGMA user_version`.
- Fehlende Dateien in Reihenfolge anwenden, je Datei in **einer Transaktion** (`BEGIN IMMEDIATE` … `PRAGMA user_version = N` … `COMMIT`); DDL ist in SQLite transaktional.
- Achtung: `executescript()` committet vorher implizit. Verbindung mit `isolation_level=None` öffnen und Transaktionen selbst steuern, oder die Datei mit `executescript("BEGIN; ... COMMIT;")` ausführen.
- Pflicht-PRAGMAs je Verbindung: `foreign_keys=ON`, `journal_mode=WAL`, `busy_timeout=5000`. `sqlite3.Row` als `row_factory`.
- Tabellen `STRICT`, Zeitstempel als ISO-8601-Text (UTC), JSON-Felder als `TEXT` mit `json_valid`-CHECK.
- Bestehende Daten (`data/memory.db`, JSONL, JSON) per einmaligem Import-Skript in die eine DB überführen; alte Dateien erst nach Prüfung entfernen (Projektentscheidung „eine Datenbank“).

Nicht nötig: Alembic/SQLAlchemy (ORM-Konfiguration für etwa 8-10 Tabellen ist Overhead), `yoyo-migrations`.

Konfidenz: HIGH.

### 8. Templates: Jinja2 statt `string.Template`

| Kriterium | `string.Template` | `jinja2` |
|-----------|-------------------|----------|
| Schleifen/Bedingungen | nein (nur `$var`) | ja |
| Autoescape | nein, manuell `html.escape` an jeder Stelle | ja, standardmäßig für `.html` |
| Vererbung (Layout, 3 Tabs) | nein | `{% extends %}`/`{% block %}` |
| Abhängigkeit | keine | `jinja2` + `markupsafe` |

Die Hierarchie Behörde > Ziel > Meilenstein > Briefkarte und die Diff-Ansicht brauchen Schleifen; inhaltlich fremder Text (Brief, Behördenseite) muss sicher escaped werden. Mit `string.Template` entsteht entweder viel Python-HTML wie heute in `app.py`/`viewer.py` oder eine XSS-Lücke durch vergessenes `html.escape`.

Konfiguration:
```python
from jinja2 import Environment, FileSystemLoader, select_autoescape
env = Environment(
    loader=FileSystemLoader("templates"),
    autoescape=select_autoescape(["html"]),   # Pflicht
    trim_blocks=True, lstrip_blocks=True,
)
```
- Layout `base.html` mit Navigation für die drei Tabs; Seiten `upload.html`, `uebersicht.html`, `dashboard.html`. Datumsformat und Zahlenformat (`dd.mm.yyyy`, Dezimalkomma) als eigene Filter, kein `babel`.
- Statische Dateien (`static/app.css`, kleines `app.js` für „Bestätigen/Korrigieren“ per `fetch` auf bestehende JSON-Endpunkte) mit eigener Route in `app.py`: Pfad normalisieren, Zugriff nur unterhalb von `static/` (Path-Traversal verhindern), Typen über `mimetypes`. Kein `SimpleHTTPRequestHandler` (Verzeichnislisting).
- Tests: Templates im Test rendern und auf escaped Eingaben (`<script>`) prüfen.

Wenn das Team null neue Abhängigkeiten will, bleibt als Ausweg: statische HTML-Dateien plus JavaScript, das JSON rendert (`textContent`, nie `innerHTML`). Das ist bei Hierarchie-Ansicht und Dashboard aufwändiger zu testen; deshalb nicht empfohlen.

Konfidenz: HIGH.

## Installation

```bash
# requirements.txt: ergänzen bzw. anheben
jinja2>=3.1.6,<4
beautifulsoup4>=4.15,<5
pypdf>=7.4,<8

# bestehende Zeilen bleiben (anthropic, pyyaml, pillow, scikit-learn, numpy, pytest)
pip install -r requirements.txt
pip freeze > requirements.lock     # vor der Demo einfrieren
```

Mindest-Python: **3.12** (Entwicklungsrechner: 3.14.6; `STRICT`, robotparser-Wildcards, `sqlite3`-Verhalten wie getestet). In `README`/`requirements` festhalten, bisher ist die Version nicht gepinnt.

## Betrachtete Alternativen

| Empfohlen | Alternative | Wann die Alternative besser wäre |
|-----------|-------------|----------------------------------|
| `urllib` | `requests` 2.34.2 | Wenn Cookies/Sessions, Retry-Adapter oder viele Hosts nötig werden; hier nicht. |
| `urllib` | `httpx` 0.29.0 / `httpx2` 2.18.1 | Bei Async oder HTTP/2-Bedarf; hier nicht. |
| `beautifulsoup4` + Selektor | `trafilatura` 2.4.0 | Wenn Hunderte unbekannte Seiten ohne manuelle Selektoren verarbeitet werden müssten (Crawler). Hier: wenige Allowlist-Seiten. |
| `beautifulsoup4` | `selectolax` 1.0.2 / `lxml` 6.2.1 | Bei Tausenden Seiten pro Lauf (Performance). |
| `pypdf` | `pdfminer.six`, `pymupdf` 2.2 | Wenn Tabellen-/Layout-Extraktion wichtig wird; `pymupdf` wegen Lizenz und Größe nur nach Prüfung. |
| Task Scheduler | `apscheduler`, `schedule`, `threading.Timer` im Server | Nur bei späterem Dauerbetrieb auf einem Server; dann cron/systemd bzw. Container-Cron statt Bibliothek. |
| nummerierte `.sql`-Migrationen | Alembic/SQLAlchemy | Wenn ein ORM aus anderen Gründen eingeführt wird. |
| `jinja2` | `string.Template`, `mako`, `chameleon` | `string.Template` nur für reine Textbausteine ohne Schleifen (z. B. E-Mail). |

## Was NICHT verwenden

| Vermeiden | Warum | Stattdessen |
|-----------|-------|-------------|
| `RobotFileParser.read()` | Wertet 403 als „alles gesperrt“, sendet Standard-User-Agent `Python-urllib`; führt bei `service.berlin.de` zu falschem Ergebnis und gegen AGB (kein identifizierender UA) | Selbst laden, `parse()` aufrufen, Status nach RFC 9309 auswerten |
| TLS-Prüfung abschalten (`verify=False`, `ssl._create_unverified_context`) | `www.studierendenwerk-berlin.de` liefert aktuell ein selbstsigniertes Zertifikat und leitet (301) nach `https://www.stw.berlin/` weiter | Allowlist auf `www.stw.berlin`; TLS-Fehler als Quellenstatus „Fehler“ melden, nie umgehen |
| Unicode-Host `bafög.de` | Abruf liefert HTTP 400 | Punycode `www.xn--bafg-7qa.de` |
| Abruf in der Request-Schleife des Webservers | Einthreadig; Hänger blockiert UI; Demo-Risiko | Eigenständiger Lauf, UI liest gespeicherte Kopien |
| Byte-Hash von HTML/PDF | Eingebettete Zeitstempel, Tokens, PDF-Metadaten erzeugen Scheinänderungen | Hash auf normalisiertem Text |
| `difflib.HtmlDiff` | Eigenes Tabellen-HTML, Escaping nicht über Jinja2 | `unified_diff` + eigenes Template |
| `string.Template`/`f"<div>{text}</div>"` mit Fremdtext | Keine Escape-Garantie (XSS durch Brief- oder Webinhalt) | Jinja2 mit Autoescape |
| Redirects automatisch folgen | Allowlist wird umgangen (z. B. Umleitung auf Drittdomain) | Manuelle Hop-Schleife mit Allowlist-Prüfung |
| Scraping-Frameworks (Scrapy), Headless-Browser (Playwright/Selenium) | Überdimensioniert, bricht Randbedingung „kein Framework“; Quellen sind statisches HTML/PDF | `urllib` + `beautifulsoup4` |
| Cloud-/Vektor-Dienste für Änderungsvergleich | Kosten, Komplexität, kein Mehrwert gegenüber Diff | `difflib` |
| `mcp>=1.12,<2` weiterverwenden | `mcp` ist inzwischen bei 2.3.0; nur relevant für das spätere MCP-Ziel, nicht für diesen Slice | Bei Wiederaufnahme von MCP neu prüfen (Pilot wird entfernt) |

## Stack-Muster nach Variante

**Wenn der Abruf nur für die Demo am 05.01. laufen muss:**
- Quellen einmal manuell mit dem CLI abrufen, Kopien speichern, Task Scheduler erst danach einrichten.
- Weil Live-Fehler (Netz, Sperre, TLS) die Demo nicht gefährden dürfen; die UI liest nur Kopien.

**Wenn eine Quelle nicht abrufbar ist (robots/TLS/403):**
- Quelle als `manuell` führen: Team lädt Datei/Text hoch oder fügt Text ein, Pipeline (Normalisieren, Hash, Diff, Freigabe) bleibt identisch.
- Weil Datenmodell und Dashboard dadurch nicht vom Abrufweg abhängen.

**Wenn später Dauerbetrieb/Mehrbenutzer kommt:**
- Dann neu bewerten: Hosting-Cron, Postgres, Authentifizierung. Nicht Teil von v1 (lokale Einzelnutzer-Demo).

## Versionskompatibilität

| Paket | Kompatibel mit | Hinweis |
|-------|----------------|---------|
| `jinja2` 3.1.6 | Python 3.14.6, `markupsafe` 3.0.4 | Test: Autoescape escaped `<script>`; Schleifen rendern |
| `beautifulsoup4` 4.15.0 | `soupsieve` 4.1.5 (hier installiert), Python 3.14.6 | Parser `html.parser` ohne `lxml` |
| `pypdf` 7.4.1 | Python 3.14.6; hängt nur von `typing_extensions` (Python <3.11) ab | Import getestet; `extract_text` gegen Projekt-PDFs testen |
| `anthropic` 2.22.0 | `httpx2`, `pydantic`, `anyio` | Neue transitive HTTP-Bibliothek; keine Kollision mit `urllib`-Abruf |
| SQLite 3.50.4 (Python 3.14.6) | `STRICT`, WAL, `json_valid` | Ältere Python-Builds mit SQLite < 3.37 kennen `STRICT` nicht |

## Konfidenz je Empfehlung

| Bereich | Konfidenz | Grund |
|---------|-----------|-------|
| urllib als HTTP-Client | HIGH | Anforderungen klein, stdlib-Fähigkeiten bekannt |
| BeautifulSoup + Selektor | MEDIUM-HIGH | Robust, aber Selektoren je Seite müssen im Phase-Aufbau verifiziert werden |
| pypdf anheben | MEDIUM-HIGH | Version bestätigt; Verhalten nach Sprung 5 auf 7 nur durch Tests belegbar |
| robotparser-Strategie | HIGH | 403-Verhalten und Wildcard-Verhalten direkt gemessen |
| Rechtsrahmen für Abruf | LOW | AGB-Auslegung nicht prüfbar; Teamentscheidung, ggf. Rückfrage bei Betreiber |
| Task Scheduler + CLI | HIGH | Standardmuster; Cmdlets/Optionen bekannt, aber im Zielrechner einmal testen |
| SQLite-Migrationen | HIGH | Standard-Muster, `executescript`-Falle bekannt |
| Jinja2 | HIGH | Escaping/Loops auf Zielversion getestet |

## Quellen

- PyPI JSON-API, abgerufen 2026-12-18: `anthropic` 2.22.0 (abhängig von `httpx2`), `pypdf` 7.4.1, `trafilatura` 2.4.0 (inkl. Abhängigkeiten), `beautifulsoup4` 4.15.0, `selectolax` 1.0.2, `lxml` 6.2.1, `httpx` 0.29.0, `httpx2` 2.18.1, `requests` 2.34.2, `jinja2` 3.1.6, `pytest` 9.2.0, `pymupdf` 2.2, `mcp` 2.3.0 (HIGH, Primärquelle)
- Lokale Tests auf Python 3.14.6 (Windows 11): Jinja2-Autoescape, BeautifulSoup-Textextraktion, `urllib.robotparser`-Wildcards und `disallow_all` bei 403, SQLite-Version 3.50.4 (HIGH, selbst gemessen)
- `https://www.berlin.de/robots.txt` (AGB für automatische Abrufe, Kontakt), `https://service.berlin.de/robots.txt` (403), `https://www.bmbf.de/robots.txt` (Crawl-delay 30), `https://www.xn--bafg-7qa.de/robots.txt`, `https://www.stw.berlin/robots.txt`, Weiterleitung `studierendenwerk-berlin.de` nach `stw.berlin` (alle 2026-12-18, HIGH als Momentaufnahme; können sich ändern, beim Abruf-Lauf erneut prüfen)
- RFC 9309 (Robots Exclusion Protocol), Behandlung von 4xx/5xx bei robots.txt (aus Wissen, nicht neu abgerufen; MEDIUM)
- Windows-PowerShell-Cmdlets `New-ScheduledTaskAction/Trigger/SettingsSet`, `Register-ScheduledTask` (aus Wissen, nicht auf dem Zielrechner ausgeführt; MEDIUM)

---
*Stack-Recherche: 2026-12-18*
