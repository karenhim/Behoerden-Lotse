---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "08"
status: complete
subsystem: offline-demo
tags: [offline, replay, netzsperre, e2e, http, readme]
requires: ["02-02", "02-03", "02-07"]
provides: [offline_replay.ReplayLLM, app.configure, demo/bafoeg/responses.json, demo/bafoeg/briefe, tests/netguard.py, tests/offline_runner.py, tests/test_bafoeg_e2e.py]
affects: []
tech-stack:
  added: []
  patterns: [Antwortauswahl über SHA-256 des vollständigen geschwärzten Brieftexts, Netzsperre auf Socket-Ebene für alle Threads des Prozesses, echter Prozess mit Sperre als Testläufer]
key-files:
  created: [offline_replay.py, demo/bafoeg/responses.json, demo/bafoeg/briefe/fall-1-brief-1.txt, demo/bafoeg/briefe/fall-1-brief-2.txt, demo/bafoeg/briefe/fall-2-brief-1.txt, demo/bafoeg/briefe/fall-2-brief-2.txt, tests/netguard.py, tests/offline_runner.py, tests/test_bafoeg_e2e.py]
  modified: [app.py, tests/conftest.py, tests/test_gold_split.py, README.md]
key-decisions:
  - "Der Offline-Pfad der App importiert weder tests.conftest noch sweep.load_gold. `app.configure(offline=…)` ist der einzige Startpfad, `--offline` und die Tests nutzen ihn gemeinsam."
  - "Im Offline-Modus bietet die Startseite nur die vier registrierten Demobriefe an (`demo/bafoeg/briefe/`). Die zwölf Beispielbriefe aus `gold/samples` bleiben dem Onlinebetrieb vorbehalten, weil für sie keine eigenständigen Replays geschrieben wurden."
  - "Eine Antwort wird nur über den SHA-256 des vollständigen geschwärzten Brieftexts gefunden (alle vier Briefköpfe sind gleich). Für Fotos und Scans gilt der SHA-256 des gesendeten Bildblocks als Fixture-Kennung im Abschnitt `ocr`. Alles andere endet in `OfflineAnswerMissing`, das die App als 400 mit verständlicher Meldung zeigt. Es gibt keinen Rückgriff auf `llm.LLM`."
  - "Keine Migration, keine Änderung an milestones.json, source_excerpts.json und review.json. Die offenen Entscheidungen aus 02-06 (Erstbrief ohne Link bleibt Vorschlag) und 02-07 (Altbriefe mit Lernfreigabe lernen mit) gelten unverändert."
requirements-completed: [DEMO-01, DEMO-02, DATA-05, BRIEF-01, BRIEF-02, BRIEF-03, BRIEF-04, BRIEF-05, ZUORD-04, MEIL-01, LERN-01, LERN-04]
duration: 4 h Arbeitszeit (die Laufzeit einzelner Testläufe enthält einen Rechner-Standby)
completed: 2026-12-26
plan_head_before: efb70c083c280fcaad0d7f5fa3d8d0db1ddaa4b0
plan_head_after: 354d6987fa155f703a224a83fd908cf4987580fa
actuals:
  tokens: 14900
  tasks: 2
  commits: 4
---

# Phase 2, Plan 08 – Offline-Einstieg und Durchlauf beider Briefpaare

`python app.py --offline` startet ohne API-Schlüssel und ohne Verbindung nach außen. Die vier erfundenen Briefe (zwei Paare) laufen über dieselben Wege wie online: Upload, Prüfansicht, bewusste Bestätigung, Behördenübersicht, Kalenderdatei. Nach einem Neustart mit derselben Datenbank stehen Aufgabe, bestätigte Frist, beide datierten Zitate und der erledigte Nachweis wieder da. Die gespeicherten Antworten sind eigenständig im Git-Stand (`demo/bafoeg/`). Die App liest weder Goldlabels noch Musterlösungen noch Testcode.

**Wichtige Grenze:** Die Replays belegen einen reproduzierbaren Ablauf. Die Trefferqualität eines echten Modells wurde damit nicht gemessen. Die Tests ersetzen auch keinen Browserdurchlauf (siehe „Menschliche Prüfung“).

## Was gebaut wurde

- **`offline_replay.py`**: `ReplayLLM` mit derselben Aufrufform wie `llm.LLM`. Es beantwortet genau die Zwecke der Pipeline (`ocr`, `extraction`, `explainer`). `judge` und `reflection` gibt es offline nicht. Doppelte Einträge für denselben Text oder dasselbe Bild verweigert schon das Laden. Es importiert nur `llm.Reply`, nie den Anthropic-Client.
- **`demo/bafoeg/`**: vier Quellkopien der Demobriefe (Byte-Gleichheit mit den Teamfällen ist getestet) und `responses.json` mit je Brief der strukturierten Extraktion (Zitate, Datumsrollen) und der Erklärung auf Deutsch und Englisch. Die Antworten geben nur wieder, was im Brieftext steht.
- **`app.py`**: `configure(offline, db, harness, responses)` ersetzt den Import von `tests/conftest.py` und `sweep.load_gold`. `samples_dir()` liefert offline die Demobriefe. Fehlende Offline-Antworten werden als 400 mit Hinweistext gemeldet.
- **Netzsperre** (`tests/netguard.py`): Loopback erlaubt, alles andere wird aufgezeichnet und mit `NetworkBlocked` abgebrochen (`connect`, `connect_ex`, `getaddrinfo`). Sie gilt prozessweit, also auch im Server-Thread der getesteten App. `tests/offline_runner.py` richtet sie in einem eigenen App-Prozess vor dem Import ein.
- **`tests/test_bafoeg_e2e.py`**: 26 Tests (Einzelheiten unten). **`tests/test_gold_split.py`**: 3 neue Tests zur Trennung von Gold und Demopfad. **README**: Offline-Befehl, Eingabepfade, sechs beobachtbare Schritte, Grenze der Replays. Sie nennt keine Sollantwort (per Test geprüft).

## Rot-/Grün-Belege (Kommando `C:\Users\karen\.vscode\BriefBuddy\.venv\Scripts\python.exe -m pytest -q … -p no:cacheprovider`, im Worktree)

| Schritt | Commit | Befund |
|---|---|---|
| Baseline vor Beginn | | `tests`: 363 bestanden |
| Aufgabe 1, Rot | `10d9fe2` | `tests/test_bafoeg_e2e.py tests/test_gold_split.py`: **6 fehlgeschlagen, 19 bestanden, 10 Fehler**. Ursachen: `app.configure` fehlt (AttributeError), `offline_replay.py` und `demo/bafoeg/` fehlen, und der bisherige Offline-Pfad von `app.py` nennt noch `conftest` und `load_gold` (zwei Tests in `test_gold_split.py`, fachlich der erwartete Befund). |
| Aufgabe 1, Grün | `e920d5c` | dieselben Dateien: 35 bestanden (nach einer Änderung an zwei Testzeilen und einem Docstring, siehe Abweichung 4); `tests`: **380 bestanden in 84,26 s** |
| Aufgabe 2, Erstlauf | | 10 ausgewählte Tests bestanden **sofort** (Verhalten stammt aus 02-04 bis 02-07 und Aufgabe 1). Rot nur über Mutationen und den README-Test, siehe unten und Abweichung 1. |
| Aufgabe 2, Rot (README-Test) | `60955e1` | `tests/test_bafoeg_e2e.py`: 1 fehlgeschlagen (`demo/bafoeg/briefe` fehlt in der README), 25 bestanden |
| Aufgabe 2, Grün | `354d698` | README-Test grün; **`tests`: 392 bestanden in 118,12 s** |
| Abschluss, frisch | | `pytest -q tests/check_bafoeg_approval.py tests/test_bafoeg_e2e.py tests/test_gold_split.py`: **48 bestanden in 25,91 s**; `tests/check_bafoeg_approval.py` allein ist darin enthalten und besteht. Vollständiger Lauf davor (392) nach dem letzten Commit. |

**Mutationsproben** (jeweils nur im Arbeitsbaum, danach zurückgesetzt, `git status` sauber):

| Änderung | Ergebnis |
|---|---|
| M1: falsches Zitat in der Antwort von `fall-2-brief-2` | 3 rote Tests (Paar „Mai“, Neustart „Mai“, echter Prozess) |
| M2: Antwort nach den ersten 40 Zeichen statt nach dem Volltext wählen | 9 rote Tests im Gesamtlauf. Der Kollisionstest allein war zuerst grün, weil er nur den Betreff im `<pre>` prüfte. Ich habe ihn auf das Zitat in der Karte (`<blockquote>`) verschärft, dann 3 rot. |
| M3: Online-Fallback für Unbekanntes (`llm.LLM()` aufrufen) | 2 rote Tests (Text, geänderter Demobrief). Der Lauf dauerte 1:23:14 h in der Anzeige, ursächlich ein Rechner-Standby. |

## Abdeckung der Roadmap-Kriterien und Verhaltensanforderungen

- **Start ohne Zugang**: `test_offline_start_uses_the_replay_adapter_and_never_the_online_one` (ohne API-Schlüssel, `llm.LLM.__init__` wirft, `anthropic` nicht importierbar, `ReplayLLM` im Kern). Echter Prozess: `test_real_process_without_credentials_…`.
- **Netzsperre**: Test für externe Ziele (IP und Hostname gesperrt, Loopback offen), für den Server-Thread der laufenden App (ein Versuch aus dem Request-Thread wird gesperrt und als 500 gemeldet) und für den Prozessläufer (`LOTSE_NETGUARD_PROBE`). Alle Durchläufe enden mit `blocked == []`.
- **Identische Briefköpfe**: Voraussetzung wird geprüft (die ersten 40 Zeichen aller vier Briefe sind gleich). Jeder Brief liefert nur sein Betreff-, Datums- und Aufgabenzitat.
- **Unbekanntes**: Fremdtext, Demobrief plus ein Satz und ein Foto ohne registrierte Transkription ergeben 400 mit „Offline“ und „Demonstrationsbriefe“, ohne gespeicherten Brief, auch mit blockiertem `llm.LLM.__call__`.
- **Binäre Transkription**: Mit einer testlokalen Antwortdatei findet ein Foto seine Antwort nur über die Fixture-Kennung, ein anderes Foto bekommt die Fehlermeldung.
- **Beide Paare über HTTP** (`april`, `may`): Upload mit Dateiinhalt und `X-Filename`, parsen des gerenderten Formulars, Rücksenden von Entwurfs-ID, Version und Endwerten (wie `app.js`), `POST …/confirm`, `GET /uebersicht`, der gerenderte Kalenderlink. Sollwerte: April offen „Einkommenserklärung (Formblatt 3)“ bis 29. April 2027, Aufgabenzitat vom 20. April, Fristzitat vom 8. April, erledigt Immatrikulationsbescheinigung, `DTSTART` 20270429. Mai offen „Lohnabrechnung für März 2027“ bis 24. Mai 2027, Zitate vom 14. und 3. Mai, erledigt Mitgliedsbescheinigung, `DTSTART` 20270524. Dazu KI-Kennzeichnung, Fristbezug und der amtliche Hinweis (Quelle, Abrufdatum, Portal des Schritts M3).
- **Entwurf ist keine Karte**: nach dem Upload nur „Noch nicht bestätigte Briefe“, kein Kalenderlink.
- **Bewusste Korrektur** (mit und ohne Lernfreigabe): Aufgabentext des zweiten Briefs wird im Bereich Zusammenfassung geändert und bestätigt. Die bestätigte Ansicht und die Übersicht zeigen den neuen Wert mit „Von dir geändert“, der ursprüngliche Vorschlag steht nur im aufklappbaren Block. Mit Lernfreigabe entstehen 3 Lernereignisse (darunter `corrected`), ohne 0, die Karten bestehen in beiden Fällen.
- **Erster Brief fehlt, dann Nachreichen über die sichtbare Aktion**: „Keine Frist gefunden“, Verweiszitat, Link „Brief vom 8. April hinzufügen“; Aufruf des Links, Upload mit `application`/`reference` wie `app.js`, Antrag vorgewählt, bestätigt, danach Frist, Zitate und Kalender; nach Neustart ist die Übersicht Zeichen für Zeichen gleich.
- **Neustart**: im selben Prozess (Datenbank neu geöffnet) und als echter Prozessneustart mit hartem Beenden. Die Übersicht ist gleich, die Kalenderdatei lädt, alle acht Schritte zeigen Zitat, URL und Abrufdatum aus den lokalen Quellauszügen.
- **Frischer Clone**: `git clone` des aktuellen Stands in ein Temp-Verzeichnis, Start mit neuer Datenbank und der vorhandenen Laufzeit, Upload eines Demobriefs liefert die Karte. Damit sind alle benötigten Dateien versioniert.
- **Goldtrennung**: statisch (kein `conftest`, `load_gold`, `sweep`, `musterloesung`, `testfaelle`, `letters.jsonl` in `app.py`; zusätzlich kein „gold“ in `offline_replay.py`) und zur Laufzeit (aufgezeichnete Dateizugriffe einer Offline-Sitzung: nichts unter `testfaelle/` oder `tests/`, unter `gold/` nur das Manifest `split.json`).

## Abweichungen vom Plan

### Auslegungen und Anpassungen

**1. [Ablauf] Aufgabe 2 war beim ersten Lauf schon grün.**
Die Verhaltensanforderungen (Karte, Quellen, Neustart, Nachreichen) gehören zu 02-04 bis 02-07. Mit den Replays aus Aufgabe 1 liefen die zehn neuen Tests auf Anhieb. Einen fachlich roten Erstbefund gab es nur für die README (Test zuerst, Commit `60955e1`). Damit die Tests nicht nur „grün“ sind, habe ich sie gegen drei Fehler geprüft (Mutationen oben) und dabei eine zu schwache Assertion nachgeschärft.

**2. [Auslegung] Offline keine Beispielbriefe aus `gold/samples`.**
Der Plan lässt zu, beworbene Beispieloptionen mit eigenständigen Replays zu bedienen. Für die zwölf Beispiele hätte es eigene Extraktionsantworten gebraucht, und sie gehören nicht zum BAföG-Demoweg. Die README bewirbt sie offline nicht mehr, die Startseite zeigt offline nur die vier Demobriefe. Online ändert sich nichts. Falls die Beispiele offline gewünscht sind, muss ein eigener Plan die Replays dafür schreiben.

**3. [Auslegung] Keine binären Demodateien.**
Die Foto- und Scanwege der Antwortauswahl sind getestet (Fixture-Kennung über den SHA-256 des Bildblocks), aber `responses.json` hat keinen `ocr`-Eintrag. Ein eingechecktes Bild wäre nur so stabil wie die JPEG-Neukodierung von Pillow in `ocr._image_block`; ein anderer Pillow-Stand würde den Eintrag stillschweigend ungültig machen. Ein hochgeladenes Foto bekommt deshalb offline die Meldung „keine gespeicherte Antwort“.

**4. [Ablauf] Zwei Korrekturen nach dem Grünlauf der Aufgabe 1.**
Im Laufzeittest zum Dateizugriff prüfte ich zuerst `responses.json`, die schon beim Start (vor der Aufzeichnung) gelesen wird. Jetzt wird der Demobrief selbst geprüft. Das Wort „Goldlabels“ im Docstring von `offline_replay.py` verletzte die eigene strenge Prüfung auf „gold“ und wurde umformuliert.

**5. [Hinweis] `tests/offline_runner.py` enthält einen reinen Testpfad (`LOTSE_NETGUARD_PROBE`).**
Er startet die App nicht, sondern versucht eine externe Verbindung und beweist so, dass der Läufer die Sperre vor dem App-Import einrichtet.

Sonst: Plan wie geschrieben ausgeführt. Keine Migration, kein neues Paket, keine Änderung an `resources/bafoeg/*`, STATE.md oder ROADMAP.md (`git diff --name-only efb70c0 HEAD` ohne diese Dateien).

## Menschliche Prüfung (nicht als erledigt behauptet)

In dieser Sitzung war kein Browser verfügbar. Belegt ist HTTP-Verhalten, serverseitig gerenderter HTML-Inhalt und der echte Prozess. **Nicht belegt** und deshalb von Hand in der Phasen-UAT zu prüfen, mit `python app.py --offline --db <leere Datei>`, Netz aus und ohne API-Schlüssel:

1. Beide Fälle getrennt durchgehen (Beispielbrief-Auswahl und „Datei wählen“) und einmal nur den zweiten Brief hochladen, dann den ersten über den Link „Brief vom … hinzufügen“ nachreichen. Zeigt der Link den Kontext (Hinweis „Du fügst einen Brief zum Antrag … hinzu“), ist der Antrag im Prüfschritt vorgewählt?
2. Mit der Tastatur ändern: „Ändern“ öffnet nur den gewählten Bereich, der Fokus springt in das erste bearbeitbare Feld, „Änderung übernehmen“ sperrt ihn wieder. Nicht geöffnete Bereiche bleiben gesperrt (readonly/disabled sichtbar).
3. Behörde wechseln: die bisherigen Eingaben in den anderen Bereichen bleiben erhalten, der Antragsbereich bietet nur Anträge der neuen Behörde an und behält eine noch nicht übernommene Auswahl oder einen neuen Namen.
4. Nach einer 409-Antwort (zum Beispiel zweiter Browsertab mit anderer Bestätigung): Der Fokus liegt auf der Meldung beziehungsweise auf „Bestätigt“.
5. Den gemeinsamen Button „Zusammenfassung und Zuordnung bestätigen“ wirklich anklicken (kein Doppelklick-Doppeleintrag), danach Übersicht und Kalenderlink öffnen.
6. `.ics`-Datei im Browser herunterladen und in einer Kalender-App öffnen (ganztägiger Termin am Fristtag, Erinnerung drei Tage vorher).
7. `<details>` in der Übersicht („KI-Anteile“) und im Prüfformular („Ursprünglicher KI-Vorschlag“, „Wofür ist welche Stelle zuständig?“) auf- und zuklappen und lesbar finden, auch mit Tastatur.
8. Die Seite `/pruefung/{id}` für einen offenen Entwurf (Link „Prüfen“ unter „Noch nicht bestätigte Briefe“) öffnen.
9. Programm beenden, mit derselben `--db` neu starten und die Übersicht noch einmal ansehen.

## Offene Punkte und Grenzen

- Offen aus 02-06, vom Besitzer so belassen: Wird der Erstbrief erst nach dem Folgebrief und nicht über den Link hochgeladen, bleibt die Frist ein „Vorschlag, noch nicht bestätigt“ (beide Zitate, kein Kalenderlink). Ein Test dazu existiert in `test_evidence.py`, der E2E-Durchlauf nutzt nur den Weg über den Link.
- Die Auswahl des Antrags für den zweiten Brief ist im Test eine bewusste Auswahl des angebotenen Antrags, wie ihn die Studentin per Dropdown setzt, nicht die Vorbelegung.
- Auf dem Rechner laufen zwei fremde Prozesse `app.py --offline` (PIDs 16676 und 32296, ohne `--db`). Ich habe sie weder gestartet noch beendet. Meine eigenen Testprozesse sind jeweils über ihr Handle beendet. Die echte Datenbank unter `data/` wurde nicht berührt (alle Läufe mit Temp-Datenbanken).
- `Memory.all` und Lernpfade sind unverändert. Die Replay-Antworten schreiben keine Nutzung in `usage` (Kosten 0).

## Known Stubs

Keine. `demo/bafoeg/responses.json` enthält absichtlich nur gespeicherte Antworten für vier Briefe und keinen `ocr`-Eintrag (Abweichung 3).

## Threat Flags

Keine neue Angriffsfläche über Phase 2 hinaus. T-02-17 (Offline-Demo): Netzsperre mit Loopback-Ausnahme, Test des laufenden Server-Threads und des Prozessläufers, kein Online-Fallback (Mutation M3). T-02-18 (Replay-Auswahl): vollständiger Text-Hash, doppelte Einträge beim Laden verweigert, Demobrief plus ein Satz wird abgewiesen (Mutation M2 zeigt, dass der Test eine Kopfauswahl erkennt).

## Self-Check: PASSED

- Gefunden: `offline_replay.py`, `demo/bafoeg/responses.json`, die vier Dateien unter `demo/bafoeg/briefe/`, `tests/netguard.py`, `tests/offline_runner.py`, `tests/test_bafoeg_e2e.py`.
- Commits `10d9fe2`, `e920d5c`, `60955e1`, `354d698` liegen auf `worktree-agent-ac43028310d71e802` (`git rev-list --count efb70c0..HEAD` = 4 vor dieser Zusammenfassung).
- `pytest -q tests`: 392 bestanden (frisch, nach dem letzten Code-Commit). `tests/check_bafoeg_approval.py`: besteht.
- STATE.md, ROADMAP.md, `resources/bafoeg/*` unverändert; keine gelöschten Dateien; `git diff --check` ohne Befund.
