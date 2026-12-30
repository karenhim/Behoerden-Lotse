---
phase: 02-brief-beh-rde-ziel-und-karte
reviewed: 2026-12-30T00:00:00Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - app.py
  - core.py
  - evidence.py
  - tests/test_design.py
  - tests/test_evidence.py
  - tests/test_web.py
  - web/static/app.css
  - web/static/app.js
  - web/templates/_review_form.html
  - web/templates/error.html
findings:
  critical: 0
  warning: 1
  info: 8
  total: 9
  necessity: 0
status: issues_found
---

# Phase 2: Code-Review-Bericht (Durchgang 2, Lückenschluss 02-09)

**Geprüft:** 2026-12-30
**Tiefe:** standard
**Geprüfte Dateien:** 10
**Status:** issues_found

## Zusammenfassung

Geprüft wurden die Änderungen aus Plan 02-09 gegenüber `diff_base` `180758a`. Der erste Bericht liegt als `02-REVIEW.pass-1.md` vor.

CR-01, WR-01 und WR-02 sind in ihren gemeldeten Fällen behoben. Neu sind eine Warnung (ein zweiter, sehr unwahrscheinlicher Absturzweg in derselben Fristbezugs-Erkennung) und zwei Hinweise. IN-01 bis IN-06 sind weiter offen.

Frisch ausgeführt wurden nur die Tests zum Lückenschluss, mit temporären Datenbanken (`tests/test_web.py tests/test_evidence.py tests/test_design.py` mit passendem `-k`-Filter): `27 passed, 99 deselected`. Die volle Suite wurde nicht wiederholt. JavaScript und CSS wurden nicht in einem Browser ausgeführt.

Keine Befunde der Kategorie `necessity`.

## Status der früheren Befunde

### CR-01: behoben (Klick im Browser ungeprüft)

- `web/templates/_review_form.html:1` gibt ohne Entwurf `data-draft-id=""` aus (`review.draft_id or ''`).
- `web/static/app.js:186` sendet den leeren Wert als `null`.
- Die Annahmeregel im Server ist nicht gelockert (`app.py:383-385`): `""` und `"None"` ergeben weiter 400.
- Zweiter Weg derselben Störung: `core.py:674-689` (`_review_tx`) setzt in einer 409-Antwort die zurückgerollte Entwurfs-ID auf `None`. `review_letter` (`core.py:880`) und `confirm_letter` (`core.py:921`) verwenden den Kontextmanager.
- Nach `/review` bleibt das Attribut im Formular leer. Das ist unschädlich: `null` überspringt nur den Abgleich in `core.py:666`, und der Entwurf wird ohnehin über die Brief-ID aus der URL gewählt.
- Belege: `tests/test_web.py:913`, `:946`, `:958`, `:982`, `:1011`. Die Tests leiten den Browserwert aus dem Quelltext von `app.js` ab und führen kein JavaScript aus. Der echte Klick bleibt UAT.

### WR-01: behoben (gemeldete Fälle)

- `evidence.py:117-118` verwirft Monate außerhalb 1 bis 12, bevor `MONTHS[month - 1]` erreicht wird.
- Belege: `tests/test_evidence.py:457`, `:470`, `tests/test_web.py:1032`.
- Dieselbe Funktion kann bei bestimmten Zeichen weiter abstürzen, siehe WR-03.

### WR-02: behoben

- `app.py:169-180` fängt Ausnahmen aller GET-Routen, schreibt zuerst den Traceback in die Konsole und zeigt `web/templates/error.html` mit Status 500.
- `app.py:95` und `app.py:102` (`_response_started`) verhindern eine zweite Antwort.
- Belege: `tests/test_web.py:1063`, `:1100`.

## Warnungen

### WR-03: `find_references` wirft `ValueError` bei Monatsnamen mit „ı“ oder „İ“

**Datei:** `evidence.py:46-48`, `evidence.py:115-116`
**Problem:** `_REFERENCE` läuft mit `re.I`. Dabei passt „i“ im Muster auch auf „ı“ (U+0131) und „İ“ (U+0130). `casefold()` macht daraus keinen Schlüssel aus `_MONTH_NUMBER`. Der Code hält das Wort dann für eine Zahl und ruft `int()` auf. Mit dem Stand `535b191` ausgeführt:

```
'... Schreiben vom 8. Apr\u0131l'  -> ValueError: invalid literal for int() with base 10: 'apr\u0131l'
'... Schreiben vom 8. Jun\u0130'   -> ValueError: invalid literal for int() with base 10: 'juni\u0307'
```

`privacy.mask` lässt den Satz unverändert. Ein solcher Brief erreicht also die Datenbank (`core.py:431-452`). Danach scheitern der Upload in `review_state` (`core.py:456`, `core.py:758-760`) und jeder Aufruf von `/pruefung/<id>`. Der Brief lässt sich nicht bestätigen. Seit WR-02 erscheint dabei immerhin die Fehlerseite.

**Unsicherheit:** Die Wirkung über HTTP ist aus dem Code abgeleitet, ausgeführt wurde nur die Funktion. In einem deutschen Brief sind diese Zeichen sehr unwahrscheinlich (denkbar bei OCR oder defekter Schriftkodierung in PDFs).

**Fix:** Zahl und Name am Punkt unterscheiden, Unbekanntes verwirft dann die vorhandene Bereichsprüfung:

```python
if month_raw.endswith("."):
    month = int(month_raw[:-1])
else:
    month = _MONTH_NUMBER.get(month_raw, 0)
if not 1 <= month <= 12:
    continue
```

Dazu `test_reference_with_an_impossible_month_is_dropped` um einen Fall mit `Apr\u0131l` ergänzen.

## Hinweise

### IN-01: Toter Code und ungenutzte Werte im Review-Pfad

**Datei:** `core.py:867`, `core.py:762`, `web/templates/_review_form.html:88`
**Problem:** Weiter offen. `Lotse.open_review` wird nur von Tests aufgerufen, den Schlüssel `semesters` liest kein Template, `entry_now` wird nie verwendet.
**Fix:** Entfernen.

### IN-02: `--offline` ohne `--db` schreibt die Demobriefe in die echte Datenbank

**Datei:** `app.py:435-438`, `app.py:1-6`
**Problem:** Weiter offen. Ohne `--db` gilt auch offline `data/lotse.db`.
**Fix:** Offline eine eigene Standarddatei verwenden oder beim Start warnen.

### IN-03: Netzsperre deckt nicht alle Wege ab und ist nicht verschachtelbar

**Datei:** `tests/netguard.py:53`
**Problem:** Weiter offen, Datei seit `diff_base` unverändert. `sendto` und `gethostbyname` sind nicht gesperrt.
**Fix:** Ergänzen oder die Aussage im Docstring abschwächen.

### IN-04: Holdout-Erkennung ist ein exakter Hash und liest das Manifest bei jedem Aufruf

**Datei:** `bafoeg_holdout.py:18-27`
**Problem:** Weiter offen, Datei seit `diff_base` unverändert.
**Fix:** Grenze dokumentieren, Manifest zwischenspeichern.

### IN-05: Fachliche Zweitprüfung trägt denselben Namen wie der Repo-Nutzer

**Datei:** `resources/bafoeg/review.json:2-4`
**Problem:** Weiter offen, Datei seit `diff_base` unverändert. Ob Prüferin und Autorin dieselbe Person sind, lässt sich aus dem Repo nicht beweisen.
**Fix:** Vom Team klären, gegebenenfalls Rolle der Prüferin ergänzen.

### IN-06: ICS-Zeilen werden nicht gefaltet

**Datei:** `ics.py:11-32`, `core.py:512-515`
**Problem:** Weiter offen, `ics.py` seit `diff_base` unverändert. Lange `DESCRIPTION`-Zeilen überschreiten die 75 Oktette aus RFC 5545.
**Fix:** Faltung in `make_ics` ergänzen.

### IN-07: Unerwartete Fehler in POST-Routen hinterlassen keinen Traceback

**Datei:** `app.py:306-307`
**Problem:** `do_GET` schreibt seit 02-09 den Traceback in die Konsole (`app.py:176`). `do_POST` sendet nur `Typ: Meldung` an den Browser. In der Konsole steht dann lediglich die Zugriffszeile. Scheitert Upload oder Bestätigung, fehlt die Fundstelle zur Ursachensuche. Die Antwort an den Browser war laut Plan bewusst unverändert zu lassen; ein Konsoleneintrag ändert sie nicht.
**Fix:**

```python
except Exception as exc:
    traceback.print_exc()
    self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)
```

### IN-08: Nach „Änderung übernehmen“ wird der Fokus nicht neu gesetzt

**Datei:** `web/static/app.js:250-258`
**Problem:** Der betätigte Knopf wird während der Anfrage gesperrt und danach durch `setLocked` ausgeblendet. Seit der `[hidden]`-Regel (`web/static/app.css:35-37`) verschwindet er auch sichtbar. Im Erfolgsfall ruft `applyArea` kein `focus()` auf. Bei Tastaturbedienung verschwindet damit die Fokusmarkierung. `setLocked(..., false)` und die Fehlerwege setzen den Fokus dagegen gezielt.
**Unsicherheit:** Nicht im Browser geprüft. Wie spürbar das ist, hängt vom Browser ab. Beim geplanten Tastaturdurchlauf in der UAT mit ansehen.
**Fix:** Nach `setLocked(fieldset, true);` ergänzen:

```js
focusFirst(fieldset, "[data-edit]");
```

---

_Geprüft: 2026-12-30_
_Prüfer: Claude (gsd-code-reviewer)_
_Tiefe: standard_
