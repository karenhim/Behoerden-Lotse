---
phase: 02-brief-beh-rde-ziel-und-karte
reviewed: 2026-12-26T00:00:00Z
depth: standard
files_reviewed: 43
files_reviewed_list:
  - app.py
  - core.py
  - evidence.py
  - pipeline.py
  - extractor.py
  - memory.py
  - correct.py
  - seed_memory.py
  - bafoeg_holdout.py
  - offline_replay.py
  - migrations/002_case_review.sql
  - web/static/app.js
  - web/static/app.css
  - web/templates/_area_buttons.html
  - web/templates/_confirmed.html
  - web/templates/_goal_area.html
  - web/templates/_result.html
  - web/templates/_review_form.html
  - web/templates/overview.html
  - web/templates/review.html
  - web/templates/upload.html
  - resources/bafoeg/authorities.json
  - resources/bafoeg/milestones.json
  - resources/bafoeg/review.json
  - resources/bafoeg/source_excerpts.json
  - demo/bafoeg/responses.json
  - gold/bafoeg/split.json
  - tests/netguard.py
  - tests/offline_runner.py
  - tests/check_bafoeg_approval.py
  - tests/conftest.py
  - tests/test_review.py
  - tests/test_evidence.py
  - tests/test_bafoeg_e2e.py
  - tests/test_gold_split.py
  - tests/test_bafoeg_sources.py
  - tests/test_consent.py
  - tests/test_db.py
  - tests/test_core.py
  - tests/test_web.py
  - .gitattributes
  - .gitignore
  - README.md
findings:
  critical: 1
  warning: 2
  info: 6
  total: 9
  necessity: 0
status: issues_found
---

# Phase 2: Code-Review-Bericht

**Geprüft:** 2026-12-26
**Tiefe:** standard
**Geprüfte Dateien:** 43
**Status:** issues_found

## Zusammenfassung

Geprüft wurden die Änderungen der Phase gegenüber `diff_base` (Kern, Belegregeln, Review-/Bestätigungsablauf, Migration 002, Web-Schicht, Offline-Replay, Netzsperre, Ressourcen). Die Test-Suite läuft grün (`.\.venv\Scripts\python.exe -m pytest -q tests`: 392 passed, 100 s). Der Stand ist insgesamt sorgfältig: SQL ist durchgehend parametrisiert, Jinja2-Autoescape ist aktiv, alle HTML-Einsätze im Browser stammen aus serverseitig escapten Fragmenten, die Host-/Origin-/X-Lotse-Prüfung greift vor jeder Verarbeitung, Einwilligung und Holdout-Sperre werden im Kern erzwungen, und Bestätigung läuft in einer einzigen Transaktion.

Ein belegter Funktionsfehler bleibt: Die Prüfung von Altbestand-Briefen („Altbestand, nicht geprüft“ → „Prüfen“) ist im Browser nicht abschließbar, weil das Formular die Entwurfs-ID als Text „None“ sendet. Die Tests prüfen diesen Weg nur auf Kern-Ebene, nicht über das Formular. Dazu kommen ein Absturz in der Fristbezugs-Erkennung bei unplausiblen Monatsangaben und fehlende Fehlerbehandlung in `do_GET`.

Necessity-Prüfung (#4100): keine Befunde der Kategorie `necessity` ausgewiesen; die Referenzdatei `necessity-review.md` wurde nicht geladen, weil keine Notwendigkeitsbefunde klassifiziert wurden.

## Kritische Probleme

### CR-01: Prüfung von Altbestand-Briefen im Browser nicht abschließbar (Entwurfs-ID „None“)

**Datei:** `web/templates/_review_form.html:1`, `web/static/app.js:186`, `app.py:366-369`, `app.py:207-217`
**Problem:** Für einen gespeicherten Brief ohne Entwurf (Altbestand) liefert `review_state` `draft_id = None` (`core.py:719`). `GET /pruefung/<id>` legt bewusst keinen Entwurf an (`app.py:207-217`). Das Template schreibt dann `data-draft-id="{{ review.draft_id }}"`, und Jinja2 rendert `None` als Text. Belegt per Render-Probe mit einem Altbestand-Brief auf einer temporären Datenbank:

```
draft_id None version 1
<form class="bestaetigung" data-letter-id="0123456789" data-draft-id="None" data-version="1">
```

`app.js:186` sendet `form.dataset.draftId`, also den String `"None"`. `app.py:367-369` lässt nur `None` oder eine ID aus 10 Hexzeichen zu und antwortet mit 400 „Ungültige Anfrage.“. Damit scheitern „Änderung übernehmen“ und „Bestätigen“ für jeden Altbestand-Brief. Die Übersicht bietet genau diesen Weg an (`overview.html`, Link „Prüfen“ bei „Altbestand, nicht geprüft“). `core.open_review` (`core.py:849`) wäre der vorgesehene Einstieg, wird aber von keinem Produktionscode aufgerufen. `tests/test_web.py:829` ruft die Seite nur für einen offenen Entwurf auf, und `tests/test_review.py:972` prüft `draft_id: None` nur direkt per JSON. Der Fehler fällt deshalb durch.
**Fix:**
```html
<form class="bestaetigung" data-letter-id="{{ id }}" data-draft-id="{{ review.draft_id or '' }}" data-version="{{ review.version }}">
```
```js
var payload = { draft_id: form.dataset.draftId || null,
                version: Number(form.dataset.version), end_values: endValues };
```
Dazu einen Web-Test ergänzen: Altbestand-Brief anlegen (Entwurf löschen), `/pruefung/<id>` rendern, das `data-draft-id` auslesen und genau diesen Wert in `/confirm` posten.

## Warnungen

### WR-01: `find_references` stürzt bei Monat 13 ab und liefert bei Monat 0 ein falsches Label

**Datei:** `evidence.py:46-48`, `evidence.py:115-122`
**Problem:** `_REFERENCE` akzeptiert jede ein- oder zweistellige Zahl als Monat (`\d{1,2}\.`). Der Monat wird nicht auf 1 bis 12 geprüft. `MONTHS[month - 1]` im Label wirft bei 13 oder mehr `IndexError`. Bei 0 greift `MONTHS[-1]` und liefert „Dezember“. Belegt:

```
'Frist aus unserem Schreiben vom 8. 13.' -> IndexError: list index out of range
'Frist aus unserem Schreiben vom 8. 0.'  -> label '8. Dezember'
```

`find_references` läuft über den gespeicherten Brieftext in `review_state` (`core.py:741`). Die Ausnahme tritt in `start_letter` erst nach dem Commit von Brief und Entwurf auf (`core.py:455`). Der Nutzer sieht dann nur einen 500, und `/pruefung/<id>` fällt für diesen Brief dauerhaft aus. Auslöser kann ein OCR-Fehler oder ein Tippfehler im Brief sein. Dasselbe gilt für `_task_reference` in der Übersicht.
**Fix:** Monat prüfen und die Treffer verwerfen:
```python
month = _MONTH_NUMBER.get(month_raw) or int(month_raw.rstrip("."))
if not 1 <= month <= 12:
    continue
```

### WR-02: `do_GET` fängt keine Ausnahmen, der Browser bekommt eine leere Antwort

**Datei:** `app.py:165-187`
**Problem:** `do_POST` kapselt alles in `try/except` und antwortet mit JSON. `do_GET` ruft `case_overview`, `review_state` und `dashboard` ohne Schutz auf. Jede Ausnahme (etwa WR-01 auf `/pruefung/<id>`, ein defektes JSON in der Datenbank oder eine fehlende Ressourcendatei) bricht die Verbindung ab. `BaseHTTPRequestHandler` druckt nur den Traceback auf die Konsole. Der Browser zeigt „Verbindung zurückgesetzt“, ohne verständliche Meldung. Das passt nicht zur sonst fehlerbewussten Oberfläche.
**Fix:** Den Inhalt von `do_GET` in `try/except Exception` fassen und eine deutsche Fehlerseite oder `self._json({"error": ...}, 500)` senden, analog zu `do_POST`.

## Hinweise

### IN-01: Toter Code und ungenutzte Werte im Review-Pfad

**Datei:** `core.py:849`, `core.py:744`, `web/templates/_review_form.html:88`
**Problem:** `Lotse.open_review` wird nur von Tests aufgerufen (und hätte CR-01 verhindert, wenn die Web-Schicht sie nutzte). Der Schlüssel `semesters` in `review_state` wird von keinem Template gelesen. `{% set entry_now = ... %}` in `_review_form.html` wird nie verwendet.
**Fix:** Entfernen, oder `open_review` bewusst in den Altbestand-Pfad einhängen und per Test absichern.

### IN-02: `--offline` ohne `--db` schreibt die Demobriefe in die echte Datenbank

**Datei:** `app.py:419-422`, `app.py:1-6`
**Problem:** Standard ist `data/lotse.db`. Ein Offline-Start ohne `--db` legt Demo-Entwürfe, Karten und Lernereignisse in der Datei ab, die später echte Briefe enthält. Nur die README nennt `--db data\demo.db`; die Kopfzeile und die Hilfe von `app.py` nicht.
**Fix:** Im Offline-Modus ohne `--db` eine eigene Standarddatei (`data/demo.db`) verwenden, oder beim Start warnen.

### IN-03: Netzsperre deckt nicht alle Wege ab und ist nicht verschachtelbar

**Datei:** `tests/netguard.py:55-72`
**Problem:** Gepatcht werden `socket.socket.connect`, `connect_ex` und `socket.getaddrinfo`. Nicht erfasst sind UDP-`sendto`, `socket.gethostbyname` und direkte Aufrufe über `_socket`. Die Dokumentation verspricht „bevor ein Paket das Gerät verlässt“. Für übliche HTTP-Clients (urllib3, httpx, anthropic) greift die Sperre. Ein zweites `install()` ohne `uninstall()` speichert die bereits gepatchten Funktionen als „Original“ und stellt sie später nicht mehr zurück.
**Fix:** Zusätzlich `sendto` und `gethostbyname` sperren, und `install()` bei bestehender Installation mit `RuntimeError` abbrechen. Alternativ die Aussage im Docstring abschwächen (Unsicherheit: ob ein künftiger Client diese Wege nutzt, ist offen).

### IN-04: Holdout-Erkennung ist ein exakter Hash und liest das Manifest bei jedem Aufruf

**Datei:** `bafoeg_holdout.py:18-27`, `memory.py:56-59`
**Problem:** `is_holdout` vergleicht nur den SHA-256 des NFC- und leerraumnormalisierten Volltexts. Dieselbe Quelle als Foto oder mit anderer Schreibung ergibt anderen Text und gilt nicht als reserviert (T-02-15). Das ist als Split-Version 1 so entschieden, sollte aber als bekannte Grenze dokumentiert sein. Außerdem wird `split.json` bei jedem Aufruf gelesen und geparst. `Memory.all()` ruft es je Zeile auf, also je Upload und Korrektur linear oft (Performance liegt außerhalb des Umfangs, hier nur als Wartungsnotiz).
**Fix:** Grenze in `gold/bafoeg/README.md` festhalten; das Manifest einmal zwischenspeichern (`lru_cache`), wenn es unveränderlich bleibt.

### IN-05: Fachliche Zweitprüfung trägt denselben Namen wie der Repo-Nutzer

**Datei:** `resources/bafoeg/review.json:2-4`
**Problem:** Die Freigabe steht auf `approved`, `reviewer: "Karen"`, `reviewed_on: 2026-12-25`. Der Git-Benutzer des Repos ist `karenhim`. Die Anforderung (`02-03-PLAN.md`) verlangt eine prüfende zweite Person. Ob Prüferin und Autorin dieselbe Person sind, lässt sich aus dem Repo nicht beweisen (Unsicherheit). `check_bafoeg_approval.py` prüft nur, dass der Name nicht leer ist, nicht seine Unabhängigkeit.
**Fix:** Bei Identität die Freigabe auf `pending` zurücksetzen und von einer zweiten Person abzeichnen lassen. Sonst die Rolle der Prüferin in `review.json` ergänzen.

### IN-06: ICS-Zeilen werden nicht gefaltet

**Datei:** `ics.py:11-31`, `core.py:511-514`
**Problem:** RFC 5545 verlangt Zeilenlängen bis 75 Oktette; längere Zeilen sind zu falten. Die `DESCRIPTION` enthält die Belegstelle aus dem Brief (bis 500 Zeichen) in einer Zeile. Die meisten Kalender lesen das tolerant, strenge Importer können die Datei ablehnen oder abschneiden.
**Fix:** Eine Faltungsfunktion in `make_ics` ergänzen (nach 73 Zeichen `\r\n ` einfügen).

---

_Geprüft: 2026-12-26_
_Prüfer: Claude (gsd-code-reviewer)_
_Tiefe: standard_
