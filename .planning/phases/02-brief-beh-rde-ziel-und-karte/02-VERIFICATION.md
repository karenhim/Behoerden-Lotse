---
phase: 02-brief-beh-rde-ziel-und-karte
verified: 2026-12-26T21:00:00Z
status: gaps_found
score: 4/5 roadmap-truths verified (SC3 teilweise: Bedienfehler im Prüfschritt, Altbestand nicht prüfbar)
covered_files:
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-01-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-01-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-02-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-02-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-03-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-03-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-04-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-04-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-05-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-05-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-06-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-06-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-07-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-07-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-08-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-08-SUMMARY.md"
  - "app.py"
  - "core.py"
  - "evidence.py"
  - "web/static/app.css"
  - "web/static/app.js"
  - "web/templates/_review_form.html"
covered_digest: "v4:sha256:8573615289fa052d77f04bef7400088cdf1b5f6d2a0a9eb3b8144d20e06d9527"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Gespeicherte Briefe ohne Prüfentwurf (Altbestand, Link „Prüfen“ in der Übersicht) lassen sich im Browser prüfen und bestätigen"
    status: failed
    reason: "web/templates/_review_form.html:1 rendert data-draft-id=\"None\" (Jinja2 gibt None als Text aus, frisch belegt). app.js:186 sendet den String \"None\". app.py:366-368 lässt nur null oder 10 Hexzeichen zu und antwortet 400. Betroffen ist echter Bestand: data/lotse.db enthält 2 Briefe aus Phase 1, die noch nie geprüft wurden. Kein Test deckt den Weg über das Formular ab (tests/test_review.py:972 prüft nur JSON direkt, test_web.py:829 nur einen offenen Entwurf)."
    artifacts:
      - path: "web/templates/_review_form.html"
        issue: "data-draft-id=\"{{ review.draft_id }}\" erzeugt \"None\""
      - path: "web/static/app.js"
        issue: "post() sendet form.dataset.draftId unverändert"
    missing:
      - "Template: data-draft-id=\"{{ review.draft_id or '' }}\"; app.js: draft_id: form.dataset.draftId || null"
      - "Web-Test: Altbestand-Brief anlegen, /pruefung/<id> rendern, data-draft-id auslesen und genau diesen Wert nach /confirm senden"
  - truth: "Im Prüfschritt ist je Bereich eindeutig, ob man ändern oder übernehmen kann (D-09 bis D-11); „Name des neuen Antrags“ erscheint nur bei „Neuen Antrag anlegen“"
    status: failed
    reason: "app.css enthält keine [hidden]-Regel; button/.knopf {display:inline-block} (Z. 141) und label {display:block} (Z. 110) überschreiben das UA-Attribut hidden. „Ändern“ und „Änderung übernehmen“ sind in jedem Bereich gleichzeitig sichtbar, das Feld „Name des neuen Antrags“ ist immer sichtbar. HTTP-Tests können das nicht sehen. Die Daten bleiben korrekt (laut UI-Review), aber der zentrale Bedienschritt der Phase ist missverständlich."
    artifacts:
      - path: "web/static/app.css"
        issue: "fehlt: [hidden] { display: none !important; }"
    missing:
      - "[hidden]-Regel ergänzen und im Browser mit „Ändern → Änderung übernehmen“ und „Antrag: neuer Antrag“ prüfen"
  - truth: "Unplausible Monatsangaben im Brieftext führen nicht zum Absturz der Prüfansicht (Robustheit der belegten Vorschau)"
    status: failed
    reason: "evidence.find_references wirft IndexError bei „8. 13.“ (frisch reproduziert) und liefert bei Monat 0 „Dezember“ (WR-01). do_GET fängt keine Ausnahme (WR-02), der Browser bekommt eine abgebrochene Verbindung."
    artifacts:
      - path: "evidence.py"
        issue: "Monat nicht auf 1 bis 12 geprüft (Z. 46-48, 115-122)"
      - path: "app.py"
        issue: "do_GET ohne try/except (Z. 165-187)"
    missing:
      - "Monatsbereich prüfen und Treffer verwerfen; do_GET mit deutscher Fehlerantwort absichern; je ein Test"
deferred:
  - truth: "Meilenstein als vierter Prüfpunkt wird als Lernereignis gespeichert (LERN-01, vierter Teil)"
    addressed_in: "Phase 3"
    evidence: "ROADMAP Phase 3, Erfolgskriterium 4: „diese Bestätigung wird als vierter Prüfpunkt mit demselben Lernmechanismus wie in Phase 2 als Lernereignis gespeichert“. Phase 2 Erfolgskriterium 4 nennt nur Zusammenfassung, Behörde und Ziel."
human_verification:
  - test: "Offline-App mit leerer Datenbank starten (`python app.py --offline --db <leere Datei>`, Netz aus, ohne API-Schlüssel) und beide Fälle (April, Mai) über den Browser durchgehen"
    expected: "Upload zeigt Prüfansicht mit KI-Kennzeichnung und beiden Zitaten; ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ erzeugt genau eine Karte; Übersicht zeigt Behörde, Ziel, Meilenstein, Karte mit Aufgabe, Frist und Belegen; Kalenderlink liefert eine .ics."
    why_human: "Der Ende-zu-Ende-Test ist ein reiner HTTP-Client und deckt keine DOM-Interaktion ab."
  - test: "„Ändern“ je Bereich mit Tastatur (nach Behebung des [hidden]-Fehlers)"
    expected: "„Ändern“ öffnet nur den gewählten Bereich, Fokus springt ins erste Feld, „Änderung übernehmen“ sperrt ihn wieder; nicht geöffnete Bereiche sind gesperrt; vor „Ändern“ ist „Änderung übernehmen“ nicht sichtbar."
    why_human: "DOM-Fokus und Sichtbarkeit sind per HTTP nicht beobachtbar."
  - test: "Behörde wechseln im Prüfschritt"
    expected: "Eingaben in den anderen Bereichen bleiben, der Antragsbereich bietet nur Anträge der neuen Behörde an und behält eine noch nicht übernommene Auswahl oder einen neuen Namen; „Name des neuen Antrags“ nur bei „Neuen Antrag anlegen“."
    why_human: "Formularzustand im Browser."
  - test: "Zweiter Browsertab bestätigt abweichend, dann Bestätigung im ersten Tab (409)"
    expected: "Ansicht wird durch den aktuellen Stand ersetzt, Fokus liegt auf der Meldung beziehungsweise auf „Bestätigt“."
    why_human: "Fokusverhalten."
  - test: "Gemeinsamen Bestätigungsknopf wirklich anklicken, auch zweimal schnell"
    expected: "Genau eine Karte, drei Lernereignisse bei gespeicherter Lernfreigabe; Knopf nach dem ersten Klick gesperrt; danach Übersicht und Kalenderlink öffnen."
    why_human: "Echter Klick und Sperrzustand im DOM."
  - test: ".ics im Browser herunterladen und in einer Kalender-App öffnen"
    expected: "Ganztägiger Termin am Fristtag (29.04.2027 bzw. 24.05.2027), Erinnerung drei Tage vorher; Beleg-Beschreibung wird nicht abgeschnitten (IN-06: Zeilen sind nicht gefaltet)."
    why_human: "Verhalten der Kalender-Anwendung."
  - test: "<details>-Blöcke („KI-Anteile“, „Ursprünglicher KI-Vorschlag“, „Wofür ist welche Stelle zuständig?“) mit Maus und Tastatur"
    expected: "Auf- und zuklappbar, lesbar."
    why_human: "Darstellung und Tastaturbedienung."
  - test: "Nur den zweiten Brief hochladen, dann den ersten über „Brief vom 8. April hinzufügen“ nachreichen"
    expected: "Hinweis „Du fügst einen Brief zum Antrag … hinzu“, Antrag im Prüfschritt vorgewählt; nach Bestätigung Frist, beide Zitate, Kalenderlink."
    why_human: "Klickweg über den sichtbaren Link."
  - test: "App beenden und mit derselben --db neu starten"
    expected: "Übersicht zeigt Karte, Frist, Zitate und erledigten Nachweis unverändert."
    why_human: "Ergänzt den automatischen Neustart-Test um den echten Browser."
  - test: "Fachliche Zweitprüfung M1 bis M8: ist die prüfende Person („Karen“, 2026-12-25) tatsächlich eine zweite Person gegenüber der Autorin der Vorlage?"
    expected: "Eine vom Autor verschiedene Teamperson hat die Einträge gegen die amtlichen Quellen gelesen; sonst Freigabe auf „pending“ setzen und nachholen."
    why_human: "Unabhängigkeit der Prüfung ist aus dem Repo nicht belegbar (IN-05, Roadmap SC3 verlangt „von einer zweiten Person“)."
---

# Phase 2: Brief, Behörde, Ziel und Karte – Verifikationsbericht

**Phasenziel:** Eine Studierende lädt einen erfundenen BAföG-Brief hoch, bestätigt die Zusammenfassung, bestätigt oder korrigiert Behörde und Ziel und sieht die Karte in der Behördenübersicht unter Behörde, Ziel und Meilenstein; jede Bestätigung wird ein Lernereignis, und der ganze Ablauf läuft ohne Netz.
**Verifiziert:** 2026-12-26
**Status:** gaps_found
**Re-Verifikation:** Nein, Erstverifikation

## Gesamturteil

Der Hauptweg des Phasenziels (Upload, Prüfansicht, bewusste Bestätigung, Karte in der Übersicht, Lernereignisse, Offline-Betrieb) ist im Code vorhanden, verdrahtet und durch eine grüne Suite belegt. Die Phase ist aber nicht abnahmefähig, weil zwei belegte Fehler an genau dem Bedienschritt hängen, den das Ziel beschreibt, und ein weiterer echten Bestand betrifft:

1. Altbestand-Briefe (in `data/lotse.db` liegen zwei) lassen sich im Browser nicht prüfen und bestätigen (CR-01).
2. Die Prüfansicht zeigt wegen fehlender `[hidden]`-Regel „Ändern“ und „Änderung übernehmen“ gleichzeitig.
3. Eine unplausible Monatsangabe im Brieftext bringt die Prüfansicht zum Absturz, und `do_GET` zeigt keine Fehlermeldung (WR-01, WR-02).

Dazu kommen neun Browserprüfungen, die kein Test ersetzt. Das Urteil `gaps_found` hat nach der Entscheidungsregel Vorrang vor `human_needed`; die Browserpunkte stehen trotzdem im Frontmatter, damit sie nach der Lückenschließung nicht verloren gehen.

## Frisch ausgeführte Belege

| Prüfung | Kommando | Ergebnis |
|---|---|---|
| Gesamte Suite | `.\.venv\Scripts\python.exe -m pytest -q tests -p no:cacheprovider` | 392 passed in 102 s |
| Freigabetest | `.\.venv\Scripts\python.exe -m pytest -q tests/check_bafoeg_approval.py` | 1 passed |
| CR-01, Ursache | Jinja2 mit `select_autoescape`, `x="{{ d }}"` mit `d=None` | `x="None"` |
| CR-01, Annahmeregel | `app.py:366-368` gelesen | nur `None` oder 10 Hexzeichen, sonst 400 |
| CR-01, Betroffenheit | `data/lotse.db` schreibgeschützt geöffnet | Tabellen `letter`, `corrections`, `usage`, 2 Briefe, noch ohne `review_draft` (Altbestand) |
| WR-01 | `evidence.find_references('Frist aus unserem Schreiben vom 8. 13.')` | `IndexError: list index out of range` |
| Hidden-Fehler | `grep hidden web/static/app.css` | keine Regel; `button {display:inline-block}` und `label {display:block}` vorhanden |

Hinweis: Die Suite belegt, dass das, was getestet ist, grün ist. Sie hat die drei oben genannten Fehler nicht gefunden, weil kein Test den Weg Formular → Browser-Daten → Server für Altbestand abdeckt und HTTP-Tests keine CSS-Sichtbarkeit sehen.

## Beobachtbare Wahrheiten (Roadmap-Erfolgskriterien)

| # | Wahrheit | Status | Beleg |
|---|---|---|---|
| 1 | Upload liefert Zusammenfassungskarte mit Absender, Frist(en), Handlung, Ziel; wörtlicher Beleg je Vorschlag; Frist ohne Beleg = „keine Frist gefunden“; KI-Kennzeichnung | VERIFIED | `core.py:36` `KI_LABEL`, in `_result.html:3` und `_confirmed.html:3`; `test_evidence.py` (Fehlender Erstbrief, unbelegte Frist ersetzt keine gültige), Abnahmebeispiel April/Mai im E2E |
| 2 | Bewusste Bestätigung ohne Vorauswahl, Korrektur einzelner Felder, .ics aus bestätigten Werten, Hinweis auf Upload-Portal oder BAföG Digital, nie E-Mail | VERIFIED (Daten- und Serverebene) | E2E `test_pair_reaches_confirmed_card_overview_and_calendar` (DTSTART 20270429 bzw. 20270524), `test_draft_is_no_card_and_has_no_calendar_before_the_deliberate_confirmation`, `test_bafoeg_sources` (Portallinks); kein `mailto`/„E-Mail“ in Templates oder `core.py` (grep). Browserbedienung siehe Wahrheit 3 und Human-Items |
| 3 | Behörde aus fester Berliner Liste inkl. „Nicht in der Liste“, Ziel/Antrag vorgeschlagen, Studierende bestätigt oder wählt anders; Karte in der Übersicht unter Behörde, Ziel, Meilenstein, Briefkarte; Meilensteine M1 bis M8 mit Quelle, Abrufdatum, Zitat, zweite Person | FAILED (Bedienbarkeit) und UNCERTAIN (Zweitprüfung) | Fachlogik und Übersicht belegt (`test_review.py`, `authorities.json`, `milestones.json` mit 8 Einträgen, `review.json` approved). Aber: `[hidden]`-Fehler im Prüfschritt (Lücke 2), Altbestand nicht prüfbar (Lücke 1). Zweitprüfung: Prüferin „Karen“, im Repo nicht von der Autorin unterscheidbar (Human-Item 10) |
| 4 | Lernereignis je Bestätigung/Korrektur an Zusammenfassung, Behörde, Ziel, nur mit Einwilligung, Typ; Vorschläge serverseitig, Browser sendet nur Endergebnis; Testteil des Gold-Sets (8 bis 12) eingefroren vor Lernereignissen | VERIFIED | `core.py:935,948-981` schreibt 3 Ereignisse in derselben Transaktion; Original aus serverseitigem Entwurf, Payload-Schlüssel auf `{draft_id, version, end_values}` begrenzt (`app.py:364`); Typenmatrix und Einwilligungsmatrix in `test_review.py`/`test_consent.py`; `gold/bafoeg/letters.jsonl` 10 Briefe, `split.json` v1 mit 10 Einträgen; Freeze-Commit `eeda78d` liegt vor dem Schreiber (`test_freeze_commit_and_manifest_come_before_any_learning_writer`) |
| 5 | Demo-Ablauf ohne Netz mit gespeicherten Antworten und Quellkopien; automatischer E2E-Test genau für diesen Ablauf | VERIFIED | `offline_replay.py`, `demo/bafoeg/responses.json`, `tests/netguard.py` (Socket-Sperre prozessweit), `tests/test_bafoeg_e2e.py` (26 Tests, echter Prozess ohne Zugangsdaten, Neustart, frischer Clone) |

**Score:** 4 von 5 Wahrheiten verifiziert; Wahrheit 3 wegen Bedienfehlern nicht.

### Zu LERN-01 und dem Meilenstein-Prüfpunkt

LERN-01 nennt vier Prüfpunkte. Plan 02-07 schreibt für Meilenstein bewusst kein Ereignis. Die Roadmap deckt das: Phase-2-Erfolgskriterium 4 nennt nur drei Prüfpunkte, und Phase-3-Erfolgskriterium 4 (MEIL-02) weist den vierten Prüfpunkt ausdrücklich Phase 3 zu. In Phase 2 gibt es auch keine Meilenstein-Bestätigung, die ein Ereignis auslösen könnte (CONTEXT: „automatische Meilensteinzuordnung gehört zu Phase 3“, die Vorlage wird nur angezeigt). Das ist keine Lücke dieser Phase, aber die Nachverfolgung in REQUIREMENTS.md führt LERN-01 vollständig unter Phase 2. Empfehlung: LERN-01 erst als vollständig abhaken, wenn Phase 3 den vierten Prüfpunkt liefert, oder die Zeile in der Nachverfolgung teilen.

## Anforderungsabdeckung (alle 16 IDs der Phase)

Quelle der IDs: Vereinigung der `requirements:`-Felder in 02-01 bis 02-08, abgeglichen mit der Phasenzeile in ROADMAP.md und der Nachverfolgung in REQUIREMENTS.md. Keine verwaiste ID: alle 16 stehen in mindestens einem Plan.

| ID | Pläne | Status | Anmerkung |
|---|---|---|---|
| BRIEF-01 | 02-01, 02-08 | SATISFIED | Text-, Foto- und PDF-Weg getestet; Offline-Replays nur für Text (Foto offline ohne Antwort, dokumentierte Grenze) |
| BRIEF-02 | 02-04, 02-05, 02-07, 02-08 | SATISFIED mit Einschränkung | Server und Daten korrekt; Bedienung im Browser durch Lücke 2 und Lücke 1 beeinträchtigt (Altbestand) |
| BRIEF-03 | 02-01, 02-05, 02-06, 02-08 | SATISFIED | wörtliche Zitate, „keine Frist gefunden“, Verweiszitat und gezielter Link |
| BRIEF-04 | 02-06, 02-08 | SATISFIED | .ics nur aus bestätigten Werten; Zeilenfaltung fehlt (IN-06, Warnung) |
| BRIEF-05 | 02-03, 02-06, 02-08 | SATISFIED | Portalwege M2 und M3 in der Quelle geprüft |
| ZUORD-01 | 02-05 | SATISFIED | `authorities.json`, Aliasse, Zuständigkeit |
| ZUORD-02 | 02-05 | SATISFIED | Wahl und „Nicht in der Liste“ getestet |
| ZUORD-03 | 02-04, 02-05 | SATISFIED | Semesterbegründung, keine Vorauswahl bei Gleichstand |
| ZUORD-04 | 02-04, 02-06, 02-08 | SATISFIED | Übersicht Behörde, Antrag, Karte; Meilenstein als kuratierte Vorlage angezeigt |
| MEIL-01 | 02-03, 02-06, 02-08 | SATISFIED, Unabhängigkeit der Prüfung offen | 8 Schritte mit URL, Abrufdatum, Zitat; Freigabe `approved` (Human-Item 10) |
| DATA-05 | 02-01, 02-05, 02-06, 02-08 | SATISFIED | Kennzeichnung in Formular, Karte, Übersicht |
| LERN-01 | 02-07, 02-08 | SATISFIED für 3 von 4 Prüfpunkten | Meilenstein laut Roadmap Phase 3 (siehe oben) |
| LERN-02 | 02-04, 02-05, 02-07, 02-08 | SATISFIED | Manipulationstests für Browserfelder, Einwilligung aus gespeicherter Zeile |
| LERN-04 | 02-02, 02-07, 02-08 | SATISFIED | 10 synthetische Briefe, Manifest und Freeze-Commit, Sperre an allen Lernzugängen |
| DEMO-01 | 02-08 | SATISFIED (automatisch) | echter Browserlauf offen (Human-Items 1 bis 9) |
| DEMO-02 | 02-08 | SATISFIED | E2E über HTTP, echter Prozess |

## Verdrahtung und Datenfluss (Auszug)

| Von | Nach | Status | Details |
|---|---|---|---|
| `_review_form.html` / `app.js` | `POST /api/letters/<id>/confirm` (`app.py`) | PARTIAL | Verdrahtet und getestet für Entwürfe; für Altbestand bricht `draft_id="None"` mit 400 (CR-01) |
| `core.confirm_letter` | `learning_event` | WIRED, FLOWING | gleiche Transaktion wie Karte, Rollback getestet |
| `app.configure(offline=True)` | `offline_replay.ReplayLLM` | WIRED | kein Rückgriff auf `llm.LLM`, Mutationsprobe M3 belegt |
| `Lotse.open_review` | Web-Schicht | ORPHANED | wird nur von Tests aufgerufen (IN-01); wäre der vorgesehene Einstieg für Altbestand |

## Anti-Muster und Befunde aus Code- und UI-Review

Disposition in `02-REVIEW-DISPOSITION.md`: alle 9 Befunde stehen auf `open`. Keine `TBD`/`FIXME`/`XXX`-Marker geprüft als Blocker; die Befunde unten wurden unabhängig bestätigt.

| Befund | Schwere | Bestätigt | Wirkung |
|---|---|---|---|
| CR-01 Altbestand nicht prüfbar | Blocker | ja (Jinja-Probe, Code gelesen, echter Bestand) | Lücke 1 |
| UI: `[hidden]` wirkungslos | Blocker für die Bedienung im Prüfschritt | ja (CSS gelesen; Browser nicht gestartet) | Lücke 2 |
| WR-01 IndexError bei Monat 13 | Warnung, erreichbar über OCR-Fehler | ja (frisch reproduziert) | Lücke 3 |
| WR-02 `do_GET` ohne Fehlerbehandlung | Warnung | ja (Code gelesen) | Lücke 3 |
| UI: kein Lade-Feedback, Tabelle mobil, generische Fehlerfallback-Meldung | Warnung | nur aus Review übernommen | nicht blockierend |
| IN-02 `--offline` ohne `--db` schreibt in `data/lotse.db` | Hinweis, aber Gefahr für echten Bestand vor der Demo | aus Review übernommen | vor Demo beachten oder beheben |
| IN-05 Prüferin gleichnamig mit Repo-Nutzer | Unsicherheit | nicht beweisbar | Human-Item 10 |
| IN-03, IN-04, IN-06, IN-01 | Hinweis | aus Review übernommen | nicht blockierend |

## Entscheidungen, die der Verifier einordnet

- **Altbriefe mit Lernfreigabe lernen mit (02-07, Abweichung 1):** Mit der Entscheidung kann ich leben, weil die gespeicherte Einwilligung gilt und der Testteil über den Inhaltsfingerabdruck gesperrt bleibt. Sie ist nur theoretisch, solange CR-01 den Abschluss von Altbriefen im Browser verhindert; nach der Korrektur sollte der Web-Test sie mit abdecken.
- **Offene Frist nach nachträglichem Erstbrief (Todo 2026-12-25, Entscheidung Karen):** Bewusst zurückgestellt, kein Phase-2-Verstoß. Die Frist bleibt „Vorschlag, noch nicht bestätigt“ ohne Kalenderlink, was dem Ziel „bestätigte Werte“ nicht widerspricht.
- **Kein Foto-Replay offline:** Dokumentierte Grenze, nicht Teil des Demowegs.

## Lücken

Gruppiert nach Ursache:

1. **Formular-Wiring für Altbestand** (CR-01): Zwei Zeilen Fix plus ein Web-Test; die Übersicht bietet den Weg selbst an.
2. **Sichtbarkeit** (`[hidden]`): eine CSS-Regel, danach Browserprüfung.
3. **Robustheit** (WR-01, WR-02): Monatsprüfung und Fehlerantwort in `do_GET`, je mit rotem Test zuerst.

Empfohlen vor der Demo zusätzlich, aber nicht blockierend: IN-02 (Standard-DB im Offline-Modus), Lade-Feedback und Zeilenfaltung der .ics.

## Nächster Schritt

Lückenschluss planen und ausführen, danach die Browserprüfung durchführen:
`/gsd-plan-phase 2 --gaps`, dann `/gsd-execute-phase 2 --gaps-only`; anschließend `/gsd-verify-work 2` für die Human-Items.

---

_Verifiziert: 2026-12-26_
_Verifier: Claude (gsd-verifier)_
