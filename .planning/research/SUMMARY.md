# Project Research Summary

**Projekt:** Behörden-Lotse (Repo: Behoerden-Lotse)
**Domäne:** Lokale Python-Web-App (Berlin, BAföG): Brief → Behörde → Ziel → Meilenstein, mit geplantem Quellenabruf und Bestätigungs-Lernschleife
**Recherchiert:** 2026-12-18
**Konfidenz:** MEDIUM-HIGH (Technik und Fachprozess gut belegt; Rechtsrahmen und Datenlage für Lernbelege schwach)

Detaildokumente: `STACK.md`, `FEATURES.md`, `ARCHITECTURE.md`, `PITFALLS.md` im selben Ordner.

## Executive Summary

Der Behörden-Lotse ist ein Brief-Erklärer mit drei Eigenschaften, die ein normaler Chat nicht liefert: ein persistenter Fall (Behörde > Ziel > Meilenstein > Briefkarte), Meilensteine aus einer **kuratierten, quellenbelegten** Berliner BAföG-Vorlage (URL, Abrufdatum, wörtliches Zitat) und **messbares Lernen** aus Bestätigungen und Korrekturen. Wettbewerber (xPlainly, BüroClear, Bureaucracy Buddy) sind breite Brief-Erklärer ohne Quellenzitat und ohne Fortschrittspfad. Das ist unsere Lücke, aber "nicht gefunden" ist kein Beweis; Formulierung in der Präsentation vorsichtig halten. Jedes Feature, das nicht auf diese drei Punkte einzahlt (Antwortentwürfe, Chat, Mehrsprachigkeit, Betragsberechnung), wird bewusst nicht gebaut.

Empfohlener Ansatz: bestehende Python-/`http.server`-/SQLite-/Anthropic-Basis behalten, **eine** Datenbank (`data/lotse.db`), eine zentrale Anwendungsschicht `core.py` (einzige Stelle mit Fachlogik und Transaktionen; `app.py` und später ein MCP-Server sind dünne Adapter), Lernfluss als Folge bestätigter Checkpoints (Zusammenfassung → Behörde → Ziel → Meilenstein), und ein **separater Abrufprozess** (`fetch_sources.py`, ohne LLM) mit Allowlist, robots.txt-Prüfung, Hash auf normalisiertem Text, Diff und **Team-Freigabe**. Das LLM wählt nur IDs aus Enum-Listen; die Quellenprüfung ist deterministisch (Zitat als Teilstring im freigegebenen Snapshot). Nur zwei neue Pflicht-Abhängigkeiten: `jinja2` und `beautifulsoup4`.

Hauptrisiken: (1) 18 Tage bis zur Präsentation am 2027-01-05 mit vier Strängen gleichzeitig, also zuerst eine dünne Ende-zu-Ende-Scheibe, Demo-Freeze 2027-01-02, Demo ohne Netz lauffähig; (2) Lernbelege auf 12 erfundenen Briefen sind statistisch schwach und leckanfällig, also Test-Set einfrieren, n und Intervall zeigen, Ergebnis als "Indiz" benennen; (3) der Consent-Bug in `correct.py` und die Maskierung nach der Vision-OCR sind echte Datenschutzlücken, die vor jedem Lernereignis behoben bzw. offen benannt werden müssen; (4) automatischer Abruf berührt Bot-Regeln und Nutzungsbedingungen (Berlin), Rechtsgrundlage bleibt Teamentscheidung; (5) die Ausgabe darf nie in individuelle Rechtsbewertung (RDG) kippen.

## Key Findings

### Recommended Stack (STACK.md)

Randbedingung: kein neues Web-Framework. Alles außer Templates und HTML-Parsing kommt aus der Standardbibliothek. Mindest-Python 3.12 (Entwicklungsrechner 3.14.6).

**Core technologies:**
- `jinja2` >=3.1.6,<4: serverseitige deutsche Seiten, **Autoescape Pflicht** (Brief- und Fremdtext landet im HTML), Layout-Vererbung für die drei Tabs.
- `beautifulsoup4` >=4.15,<5 mit `html.parser`: Hauptinhalt per CSS-Selektor **je Quelle** (deterministisch, kein Binärrad). Blockweise statt `get_text("\n")` extrahieren, sonst zerreißen Inline-Tags den Diff. Nicht `trafilatura` (heuristisch, Scheinänderungen).
- `urllib.request` + eigener Wrapper (60-80 Zeilen): Allowlist vor jedem Request und nach **jedem** Redirect (manuelle Hop-Schleife), nur https, Timeout, Größenlimit, ETag/If-Modified-Since, identifizierender User-Agent mit Team-Kontakt. TLS nie abschalten.
- `urllib.robotparser` nur zum Parsen; robots.txt **selbst laden** und Status nach RFC 9309 auswerten (`read()` wertet 403 als "alles gesperrt", `service.berlin.de` liefert 403).
- `hashlib` + `difflib.unified_diff`: Hash auf normalisiertem Text (nie auf Bytes), Diff im eigenen Template.
- `pypdf` anheben auf >=7.4,<8 (Sprung 5 auf 7: Tests laufen lassen); leerer Text = Status `kein_text`, kein OCR im Abrufpfad.
- SQLite (WAL, `busy_timeout`, `foreign_keys`, STRICT) mit `PRAGMA user_version` und nummerierten `.sql`-Migrationen, kein ORM.
- Windows Task Scheduler (`StartWhenAvailable`) **plus** Button "Jetzt prüfen", beide rufen dieselbe CLI-Funktion.
- `anthropic` hängt inzwischen an `httpx2`; nicht auf transitive HTTP-Bibliotheken stützen. `requirements.lock` vor der Demo einfrieren.

### Expected Features (FEATURES.md)

**Must have (table stakes):**
- Brief hochladen/lesen, Zusammenfassung in einfachem Deutsch (KI-gekennzeichnet), Absender/Frist/Handlung mit Konfidenz, `.ics` (vorhanden).
- Behörde aus fester Berliner Liste (3 bis 5 Einträge inkl. "Nicht in der Liste"), Ziel, Meilenstein; jeweils Bestätigen/Korrigieren.
- Behördenübersicht Behörde → Ziel → Meilenstein → Karte (Hauptansicht der Demo).
- BAföG-Berlin-Vorlage M1 bis M8 mit URL, Abrufdatum und Zitat je Schritt; "nächster Schritt" verweist auf BAföG Digital/Upload-Portal, **nie** auf E-Mail.
- Meilenstein abhaken mit Rückgängig (nur der Nutzer hakt ab).
- Consent-Bug beheben, ehrliche Datenschutz-Kommunikation.

**Should have (Differenzierer):**
- KI-Vorschlag aus der Vorlage (Enum, "weiß nicht" erlaubt) mit Ein-Klick-Bestätigung.
- Lernereignis pro Bestätigung/Korrektur (nur mit Einwilligung); Lern-Dashboard mit Erst-Versuch-Trefferquote je Checkpoint, n offen ausgewiesen.
- Geplanter Quellenabruf (HTML + PDF), Änderungsmarkierung, Team-Freigabe, Quellenstatus je Meilenstein.

**Defer (v2+):** abgeleitete Fristen aus Bescheid, Regelversions-Vergleich über mehrere Versionen, Mehrsprachigkeit, Antwort-/Widerspruchsentwürfe, Betragsberechnung, Push-Erinnerungen/Konten, weitere Städte, MCP-Adapter, Seitenaufgaben-Zweige, Scraping von `bafoeg-digital.de`.

**Demo-Slice 05.01.:** M2 bis M7 aktiv, M1 als Hinweis, M8 nur Anzeige. Beträge und Daten (603 €, 7.236 €, Jahr 2024) **nicht** als Konstanten, sondern als zitierte Werte mit Stand-Datum führen (Seiten enthalten bereits veraltete Beispieldaten).

### Architecture Approach (ARCHITECTURE.md)

Flache Modulstruktur (kein Paket vor dem 05.01), Abhängigkeitsrichtung `db` ← `catalog`/`sources`/`learning` ← `match` ← `core` ← `app`/`mcp_server`/CLI, per Test abgesichert. Tabellen: Katalog (`behoerde`, `behoerde_alias`, `goal_type`), Quellen (`source`, `source_snapshot` mit Status pending/approved/rejected/superseded), Vorlage (`milestone_template` mit `source_quote`), Fall (`goal`, `milestone`), `letter` (KI-Lauf) getrennt von `card` (bestätigte Werte), `checkpoint` (Vorschlag und Lernereignis in einer Zeile, `seq` erhält den Erstversuch). Der Client sendet nur den Endwert; der Server hält den Vorschlag (keine gefälschten Lernereignisse). Seeds (`seed/*.json`) sind Code in Git. Kein LLM-Aufruf innerhalb einer Schreibtransaktion.

**Major components:**
1. `core.py` — Use-Cases (`start_letter`, `resolve_checkpoint`, `overview`, `tick_milestone`, `dashboard`, `review_snapshot`), alle Transaktionen; die MCP-Naht.
2. `pipeline.py` / `match.py` / `catalog.py` — Analyse ohne Dateischreiben; deterministisch zuerst (Alias), LLM nur als Enum-Fallback.
3. `learning.py` — einzige Stelle für Einwilligung und Lernereignisse (behebt Consent-Bug und Triple-Write strukturell).
4. `sources.py` + `fetch_sources.py` — Normalisieren, Hash, Diff, Freigabe, Zitat-Check; Abruf als eigener Prozess, `--fixture` für Demo und Tests.
5. `db.py` — Verbindung (WAL, busy_timeout), `tx()`, Migrationen.
6. `app.py` + Oberfläche — Routing-Tabelle, drei Tabs (Brief hochladen, Behördenübersicht, Lern-Dashboard), keine Fachlogik.

**MCP-Anbindung (Frage des Teams):** Variante A empfohlen: `mcp_server.py` importiert `core`, öffnet dieselbe `lotse.db` (zwei Prozesse, WAL, stdio, Claude Desktop). Variante B (MCP ruft JSON-API der App) erst bei Mehrbenutzer; Variante C (ein Prozess) passt nicht zu `http.server`. Der vorhandene Pilot belegt, dass FastMCP mit einer reinen Funktion läuft; das gehört als Machbarkeitsnachweis in die Präsentation. Lesende Tools zuerst (`overview`, `next_steps`, `source_status`); schreibend nur Vorschläge, nie `resolve_checkpoint` ohne sichtbare Bestätigung. Nicht Teil von v1.

### Critical Pitfalls (PITFALLS.md)

1. **Bot-Regeln und Nutzungsbedingungen der Berliner Seiten** — identifizierender User-Agent, robots.txt vor jedem Abruf, niedrige Frequenz, gesperrte Pfade (`service.berlin.de` PDF-Exporte) nie abrufen, Status `blocked`, Fallback "manueller Import". Rechtsrahmen LOW; Betreiber (`webmaster@berlinonline.net`) ggf. anschreiben.
2. **Halluzinierte Fristen/Schritte** — Pflichtfeld `evidence_quote`, programmatischer Teilstring-Check, `null` als gültiger Wert, Datumsarithmetik in Python, Vorlage kuratiert (Modell schlägt nie Schritte vor, nur Diffs).
3. **Datenschutz/Einwilligung** — Consent-Bug mit Regressionstest in Phase 1; Scan geht unmaskiert an den Modellanbieter (Maskierung erst nach Vision-OCR): vor dem Senden Hinweis, in der Präsentation unter "Grenzen" nennen; Demo nur mit erfundenen Briefen; "maskiert (Heuristik)", nie "anonymisiert".
4. **Lernbelege schwach** — Test-Set vor Phase 2 einfrieren (Split nach Briefklasse, nicht zufällig), Reflexions-Gate pro Checkpoint, Wilson-Intervall und n zeigen, Live-Quote als "Zustimmungsrate" von der Gold-Set-Genauigkeit trennen, Negativbeispiele ("Nicht in der Liste", nicht zuordenbar).
5. **RDG-Grenze und KI-Kennzeichnung** — Ausgabe gibt nur wieder, was Brief/Quelle sagt; keine Bewertung, kein "legen Sie Widerspruch ein"; Provokations-Briefe im Test; jede KI-Karte trägt das Label (Test über alle Templates). Zusätzlich: Prompt-Injection, XSS (Jinja2-Autoescape), Redirect-SSRF, ICS-Injection testen.
6. **Demo-Risiko** — Netzausfall, Live-Abruf: Quellen nur aus gespeicherten Kopien, `--fixture`-Snapshot für die Freigabe-Demo, Probelauf mit WLAN aus, Backup-Video.

## Implications for Roadmap

Vorschlag: vier Phasen, passend zur vorhandenen Skizze. **Phase 1 und 2 sind für den 05.01. zwingend**, Phase 3 teilweise (mindestens Fixture-Lauf), Phase 4 nur in kleiner Form (erste Zahlen). Demo-Freeze 2027-01-02. Strang C (Inhalte) läuft von Anfang an parallel, weil er der Engpass ist.

### Phase 1: Fundament und Schnitt
**Rationale:** Blockiert alles andere; klein halten. Ohne eine DB, eine Transaktionsgrenze und behobenen Consent-Bug sind spätere Lernzahlen wertlos.
**Delivers:** Pilot auf Branch `pilot/residence` sichern, dann entfernen (eigener Commit, Tests davor/danach); `db.py` + Schema + Migration; Seeds laden; `Memory` auf `lotse.db` (idempotenter Import); Web-Shell mit Jinja2 und drei Tabs auf Deutsch, zentrales Escaping; Timeouts; `requirements.lock`; Python-Version festlegen.
**Addresses:** Consent-Bug, Schreibwege vereinheitlichen, deutsche UI-Grundlage.
**Avoids:** Pitfall 4 (Consent), 8 (XSS), 12/13 (Locks, Dual-Write), 16 (Pilot-Reste).

### Phase 2: Brief → Behörde → Ziel → Karte (Demo-Schnitt)
**Rationale:** Dünne Ende-zu-Ende-Scheibe zuerst, bevor Abruf und Dashboard Zeit fressen. Hängt von Schema (Phase 1) und Inhalten (Strang C) ab.
**Delivers:** `pipeline.analyze` (ohne Dateischreiben), `learning`, `core.start_letter/resolve_checkpoint`, `match.py` (Alias, "Nicht in der Liste", Ziel), Behördenübersicht mit Baum, `.ics` bei Abruf; Inhalte: `seed/behoerden.json`, BAföG-Vorlage M1 bis M8 mit Zitaten (von zweiter Person gegengelesen), 8 bis 12 synthetische BAföG-Briefe samt `FakeLLM`-Pfad (`purpose="match"`), eingefrorenes Test-Set mit Hash.
**Addresses:** Table-Stakes-Kette komplett; KI-Kennzeichnung; Negativbeispiele.
**Avoids:** Pitfall 3 (RDG-Prompt/Schema), 5, 6 (Briefkarten-Fristen), 9 (keine Vorauswahl, Ereignistypen), 10 (Split früh), 11 (Zwangszuordnung).

### Phase 3: Quellenabruf, Freigabe und Meilenstein-Vorschlag
**Rationale:** Stärkster Beleg für "automatisiert"; zuerst streichbar, daher nach dem Schnitt. Fetcher kann ab Ende Phase 1 parallel entwickelt werden (getrennte Dateien).
**Delivers:** `sources.py`, `fetch_sources.py` (zuerst `--fixture`, dann 2 bis 3 echte Berliner Quellen und Formblatt 5 als PDF), Freigabe mit Satz-Diff im Dashboard, Zitat-Check, Quellenstatus/"veraltet", Task-Scheduler-Einrichtung plus "Jetzt prüfen"; `match.propose_milestone` (Enum + Zitat-Check), `tick_milestone` mit Rückgängig.
**Uses:** `urllib`, `beautifulsoup4`, `pypdf`, `difflib`.
**Avoids:** Pitfall 1 (Bot-Regeln), 2 (`license_status`, Fakten statt Volltext), 7 (Kanarienwerte, Fehler überschreiben nie die letzte gute Kopie), 15 (Drift), D1.

### Phase 4: Lern-Dashboard und Belege
**Rationale:** Belegt das Versprechen "wird besser" für die Rubrik "Belege"; braucht Gold-Set und Lernereignisse aus Phase 2.
**Delivers:** Verlauf, Trefferquote je Checkpoint und `producer_version` mit n und Intervall, Quellenstatus/offene Freigaben; Gold-Set Berlin mit Held-out (Ziel 40 bis 60 Briefe, ehrlich als synthetisch/klein ausgewiesen); Reflexions-Gate pro Checkpoint; Demo-Vorbereitung (Skript, Backup-Video, nur erfundene Daten). Nach dem 05.01.: Regelversions-Vergleich (`eval_run`), MCP-Adapter (Variante A).
**Avoids:** Pitfall 9, 10, 14, 19, D2 bis D4; Löschkaskade/DSFA-Kurzfassung als Dokument.

### Phase Ordering Rationale

- Abhängigkeitskette: Schema/Consent (1) → Brieffluss mit Inhalten (2) → Quellenlogik (3) → Auswertung (4). Dashboard ohne Lernereignisse und ohne Gold-Set hat nichts zu zeigen.
- Parallelisierbar (GSD-Wellen): Welle 1 Schnitt + `db.py`; Welle 2 Web-Shell, Inhalte (Seeds/Gold), Fetcher (getrennte Dateien); Welle 3 `core`/`match` (beide ändern `core.py`, nicht parallel); Welle 4 Dashboard und Meilenstein-Vorschlag.
- Die kuratierte Vorlage (Fachinhalt) ist der eigentliche Engpass, nicht der Code. Früh starten, zweite Person liest gegen.
- Streichreihenfolge bei Zeitnot: erst Meilenstein-Vorschlag/Abhaken in Phase 3, dann der echte Abruf (Fixture-Lauf zeigen), zuletzt Dashboard-Ausbau. Brieffluss und Behördenübersicht nie streichen.

### Research Flags

Phasen mit nötiger Recherche beim Planen (`/gsd-plan-phase --research-phase`):
- **Phase 2:** Berliner Zuständigkeit je Hochschule und echte Absenderbezeichnungen (Alias-Liste); Brieftypen sind Hypothese (keine amtliche Katalogisierung); Zugang zu anonymisierten echten Briefen klären.
- **Phase 3:** CSS-Selektoren je Quelle am echten Seitenaufbau; Nutzungsbedingungen von `bafög.de` (Punycode `www.xn--bafg-7qa.de`, `Disallow` auf `/bafoeg/de/services/`), BMBF/BMFTR `Crawl-delay: 30`; Task-Scheduler auf dem Zielrechner einmal testen; PDF-Textlayer prüfen.
- **Phase 4:** Größe/Held-out-Anteil des Gold-Sets, Umgang mit schwachen Labels; Anthropic-Aufbewahrung/DPA bestätigen.

Standardmuster (Recherche überspringen):
- **Phase 1:** SQLite/WAL/Migrationen, Jinja2-Setup, Pilot-Entfernung (nur `sqlite3.sqlite_version` einmal prüfen).

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH (Rechtsrahmen LOW) | Versionen und robots-Verhalten direkt gemessen; Selektoren je Seite und pypdf-Sprung 5 auf 7 erst per Test belegbar; AGB-Auslegung nur Einschätzung |
| Features | MEDIUM-HIGH | Prozess/Fristen aus amtlichen Quellen und Gesetz; Briefarten und Wettbewerber-Funktionen nur Selbstangaben bzw. Hypothese |
| Architecture | HIGH (Code) / MEDIUM (extern) | Aus gelesenem Code abgeleitet; Windows-Scheduler-Details und FastMCP ohne Webprüfung |
| Pitfalls | MEDIUM | robots.txt und Gesetzestexte gelesen; RDG/AI-Act/DSGVO teils Websuche-Zusammenfassungen, keine Rechtsberatung |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

Widersprüche zwischen den Recherchedateien und Empfehlung:

- **Oberfläche:** STACK empfiehlt `jinja2` mit `templates/`; ARCHITECTURE skizziert statisches `web/` mit JSON-API. Empfehlung: **Jinja2 für die Seiten** (Autoescape-Garantie, Hierarchie- und Diff-Ansicht), kleines `static/app.js` nur für Bestätigen/Korrigieren per `fetch` auf JSON-Endpunkte; `core.py` liefert in beiden Fällen nur `dict`/`list`. In Phase 1 festschreiben.
- **Modul-Layout:** STACK nennt `sources/fetch.py` und `python -m sources.run`; ARCHITECTURE flach (`fetch_sources.py`). Empfehlung: flach (Repo-Konvention).
- **robots.txt/Erreichbarkeit:** PITFALLS meldete `service.berlin.de` als lesbar und `stw.berlin` als nicht abrufbar; STACK/FEATURES messten am selben Tag `service.berlin.de/robots.txt` = 403 und `stw.berlin` erreichbar (`studierendenwerk-berlin.de` leitet auf `stw.berlin` weiter, altes Zertifikat selbstsigniert). Empfehlung: STACK/FEATURES-Messung gilt; **Allowlist enthält `service.berlin.de` und `berlin.de` nicht**, nur `www.stw.berlin`, `www.xn--bafg-7qa.de`, `www.gesetze-im-internet.de`. Vor dem ersten Lauf erneut prüfen (Momentaufnahme).
- **Einwilligung:** PITFALLS fordert drei getrennte Einwilligungen; ARCHITECTURE nur eine pro Brief beim Upload. Empfehlung für den Slice: eine Einwilligung zum Lernen plus verpflichtender Hinweis vor dem Senden an den Modellanbieter; Aufspaltung als dokumentierte Grenze/nächster Schritt. Teamentscheidung.
- **Bestätigungs-UX:** FEATURES "Ein-Klick" vs. PITFALLS "keine Vorauswahl". Empfehlung: Vorschlag sichtbar mit Beleg, aber bewusster Klick, Ereignistypen (unverändert/bearbeitet/korrigiert) speichern.
- **Gold-Set-Größe:** PITFALLS fordert 40 bis 60 Briefe, ARCHITECTURE plant 8 bis 12 für den Slice. Empfehlung: 8 bis 12 für die Demo, ehrlich als "erstes Indiz, klein, synthetisch" ausweisen; Ausbau in Phase 4/danach.
- **Offen ohne Lösung durch Recherche:** Nutzungsbedingungen von `bafög.de`/stW (Team entscheidet, ggf. Rückfrage an Betreiber); Zugang zu echten anonymisierten BAföG-Briefen; wer im Team Freigaben fachlich prüft; `license_status` je Domain; AI-Act-Fristen in EUR-Lex bestätigen, bevor sie genannt werden; Heidelberg-Fristwerte (3 Monate) nicht übernehmen (Berlin: 2 Kalendermonate, § 50 Abs. 4 BAföG).
- **Präsentationsargumente aus der Recherche (Rubrik "Entscheidungen/Grenzen"):** Pilot verworfen, Consent-Bug gefunden, Berliner Seiten blocken teils Bots, Banner/veraltete Datumsbeispiele/wechselnde Formblatt-Links begründen "Allowlist + Team-Freigabe", MCP-Machbarkeit (Variante A) als Nachweis.

## Sources

### Primary (HIGH confidence)
- PyPI JSON-API (2026-12-18): Versionen von `anthropic`, `pypdf`, `jinja2`, `beautifulsoup4` u. a.
- Eigene Tests auf Python 3.14.6 / Windows 11: Jinja2-Autoescape, BeautifulSoup-Extraktion, `robotparser` (403 = `disallow_all`), SQLite 3.50.4.
- robots.txt von `www.stw.berlin`, `www.berlin.de`, `service.berlin.de` (403), `www.bmbf.de`, `www.xn--bafg-7qa.de` (2026-12-18, Momentaufnahme).
- studierendenWERK BERLIN BAföG-FAQ, Antrag, Checkliste, Kontakt (`www.stw.berlin/finanzierung/…`); bafög.de (Antrag, Fristen, Formblätter, Pflichten, Folgeantrag).
- Gesetze: BAföG §§ 15, 46, 48, 50, 51, 53, 54; SGB I §§ 60, 66; VwGO § 70; RDG §§ 2, 5, 6; UrhG § 44b (gesetze-im-internet.de).
- Codebasis und interne Dokumente (`app.py`, `pipeline.py`, `memory.py`, `correct.py`, `harness.py`, `.planning/codebase/*`, `.planning/PROJECT.md`).

### Secondary (MEDIUM confidence)
- Wettbewerber-Store-Einträge (xPlainly, BüroClear, Bureaucracy Buddy, Totoy, mika): Selbstangaben.
- beck-aktuell zu KI und RDG; Berliner Geobasisdaten-Nutzungsbedingungen (nur Datensätze); RFC 9309 und Task-Scheduler-Cmdlets aus Fachwissen.
- Anthropic "API and data retention" (ZDR-Aussage HIGH, Rest offen).

### Tertiary (LOW confidence)
- Goodwin/CMS zu AI Act Art. 50 und Digital Omnibus: vor Nennung in EUR-Lex prüfen.
- Heidelberg Checkliste (nur Abgrenzung, nicht Berlin), `bafoeg-rechner.de`, FU-Seite zur Widerspruchszuständigkeit, Senatsseite berlin.de (Direktabruf 403).

---
*Research completed: 2026-12-18*
*Ready for roadmap: yes*
