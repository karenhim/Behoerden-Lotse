# Roadmap: Behörden-Lotse

## Overview

Behörden-Lotse führt Studierende in Berlin vom ersten BAföG-Brief bis zum Ziel. Die Roadmap legt zuerst ein tragfähiges Fundament (eine Datenbank, deutsche Oberfläche mit drei Reitern, Einwilligungs-Fehler behoben, gemeinsamer Kern). Danach folgt der dünne Ende-zu-Ende-Schnitt für die Fortschrittspräsentation am 05.01.2027: hochladen, bestätigen, Behörde, Ziel, Karte in der Behördenübersicht, Meilensteine nur angezeigt. Anschließend bleibt die Meilensteinvorlage durch automatischen Quellenabruf mit Team-Freigabe belegt und aktuell, und das Lern-Dashboard zeigt zuletzt, dass der Agent messbar besser wird.

Harte Termine: Demo-Freeze am **02.01.2027**, Fortschrittspräsentation am **05.01.2027**. Phase 1 und Phase 2 sind demo-kritisch und müssen vor dem Freeze abgeschlossen sein. Phase 3 wird in der Demo mindestens als Fixture-Lauf gezeigt, Phase 4 in kleiner Form (erste Zahlen).

Phase 3 und Phase 4 hängen beide nur an Phase 2 und lassen sich unabhängig voneinander planen. Die Reihenfolge entscheidet die verbleibende Zeit: Phase 4 zahlt stärker auf die Bewertung („Belege“) ein als der echte Quellenabruf, deshalb wird bei Zeitnot zuerst Phase 3 gekürzt (Details unter „Demo-Fahrplan und Kürzungsreihenfolge“). Die Zeile des vierten Prüfpunkts (Meilenstein) im Dashboard füllt sich erst, wenn Phase 3 geliefert hat.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Fundament** - Pilot entfernen, eine SQLite-Datenbank, Einwilligungs-Fehler beheben, deutsche Oberfläche mit drei Reitern, gemeinsamer Kern (demo-kritisch) (completed 2026-12-20)
- [ ] **Phase 2: Brief, Behörde, Ziel und Karte** - Dünner Ende-zu-Ende-Schnitt mit BAföG-Vorlage, Lernereignissen, eingefrorenem Gold-Set und Demo ohne Netz (demo-kritisch)
- [ ] **Phase 3: Quellenabruf, Freigabe und Meilenstein-Vorschlag** - Abruf im Intervall mit Team-Freigabe; KI schlägt Meilenstein vor, Studierende bestätigt oder hakt ab (in der Demo mindestens als Fixture-Lauf; zuerst kürzen)
- [ ] **Phase 4: Lern-Dashboard und Belege** - Verlauf, Trefferquote pro Prüfpunkt auf eingefrorenem Testteil, Regelversionen, Löschen eines Briefs (in der Demo erste Zahlen)

## Phase Details

### Phase 1: Fundament
**Goal:** Die App läuft ohne Pilot auf einer einzigen SQLite-Datenbank und einer deutschen Oberfläche mit drei Reitern, der Einwilligungs-Fehler ist behoben, und alle Fachfunktionen liegen in einem gemeinsamen Kern, den Web-App und spätere Zugänge aufrufen.
**Mode:** mvp
**Depends on:** Nothing
**Requirements:** FUND-01, FUND-02, FUND-03, FUND-04, FUND-05, FUND-06, FUND-07, DATA-01, DATA-02, DATA-03
**Success Criteria** (was am Ende wahr sein muss):
  1. Die App startet und alle Tests laufen grün; vom Pilot Wohnsitz-Anmeldung (`services.py`, `mcp_server.py`, `requirements-mcp.txt`, Pilot-Routen in `app.py`) ist im Hauptzweig nichts mehr übrig, er bleibt auf einem eigenen Branch erhalten.
  2. Die Studierende öffnet die App und sieht eine deutsche Oberfläche mit den drei Reitern Brief hochladen, Behördenübersicht und Lern-Dashboard; Text aus einem Brief mit HTML- oder Skriptzeichen erscheint als Text und wird nie als HTML ausgeführt.
  3. Alle Daten (Brief-Ergebnisse, Korrektur-Gedächtnis) liegen in einer SQLite-Datei (`data/lotse.db`); es entstehen keine Ergebnis-JSON- oder JSONL-Dateien der App mehr (Ausnahme: Evaluationswerkzeug, D-25); der Bestand aus `memory.db` ist importiert (ein zweiter Import-Lauf ändert nichts), und ein Speichervorgang, der mittendrin scheitert, hinterlässt keinen halb gespeicherten Zustand (Ausnahme: die Kostenzeile bleibt, D-28).
  4. Beim Hochladen entscheidet die Studierende getrennt über Senden an den Modellanbieter, Speichern des geschwärzten Texts und Nutzung zum Lernen: Lehnt sie das Senden ab, geht nichts an den Modellanbieter; lehnt sie das Speichern ab, bleibt kein Brieftext in der Datenbank; lehnt sie die Lernnutzung ab, entsteht weder Korrektur noch Lernereignis (Regressionstest zum Einwilligungs-Fehler). In der Datenbank steht nie ein Foto oder ungeschwärzter Text.
  5. Eine Fachfunktion des Kerns (zum Beispiel einen Brief analysieren und speichern) lässt sich ohne Webserver aus einem Skript oder Test aufrufen und liefert dasselbe Ergebnis wie die Web-App; `app.py` enthält nur Routen und Seitenaufbau, kein SQL und keine Fachlogik.
**Plans:** 11/11 plans complete (2 Lückenschluss-Pläne offen)

Plans:
**Wave 1**
- [x] 01-01-PLAN.md — Pilot aus main entfernen (Branch geprüft), MCP.md, Umbenennung, Paketprüfung und jinja2-Installation (Welle 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-02-PLAN.md — Walking Skeleton: Upload → Kern → data/lotse.db → deutsches Fragment (Welle 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-03-PLAN.md — Einwilligung durchsetzen und belegen, Korrektur nur mit Lern-Einwilligung, keine Ergebnisdateien, Korrekturquote im Kern (Welle 3)
- [x] 01-05-PLAN.md — Startseite und Gestaltung wie die Präsentation, statische Dateien sicher ausliefern (Welle 3)
- [x] 01-08-PLAN.md — Architekturwächter: Routenschicht, Transaktionen und Briefdaten nur über den Kern, Bindung, Escaping (Welle 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-04-PLAN.md — Datenbankschicht absichern, Altbestand aus memory.db idempotent importieren, Kostenprotokoll in lotse.db (Welle 4)
- [x] 01-06-PLAN.md — Lokalen Server absichern, Einwilligungsdialog mit Kamera, Sprache und Korrektur (Welle 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 01-07-PLAN.md — Navigation mit drei Reitern: Behördenübersicht, Lern-Dashboard mit Baseline v0, Kalender (Welle 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 01-09-PLAN.md — Deutsche Baseline-Seite und deutsche README (Welle 6)

**Lückenschluss (gap closure, aus 01-VERIFICATION.md)** *(beide Welle 1, unabhängig)*
- [x] 01-10-PLAN.md — CR-01: statische Route lehnt UNC-, absolute, Laufwerks- und Traversal-Pfade vor jedem Dateisystemzugriff ab (autonom)
- [x] 01-11-PLAN.md — Echten Altbestand in data/lotse.db importieren: Sicherung und Trockenlauf, Import durch die Nutzerin, lesende Nachprüfung (Checkpoint)
**UI hint**: yes
**Demo-kritisch:** ja

### Phase 2: Brief, Behörde, Ziel und Karte
**Goal:** Eine Studierende lädt einen erfundenen BAföG-Brief hoch, bestätigt die Zusammenfassung, bestätigt oder korrigiert Behörde und Ziel und sieht die Karte in der Behördenübersicht unter Behörde, Ziel und Meilenstein; jede Bestätigung wird ein Lernereignis, und der ganze Ablauf läuft ohne Netz.
**Mode:** mvp
**Depends on:** Phase 1
**Requirements:** BRIEF-01, BRIEF-02, BRIEF-03, BRIEF-04, BRIEF-05, ZUORD-01, ZUORD-02, ZUORD-03, ZUORD-04, MEIL-01, DATA-05, LERN-01, LERN-02, LERN-04, DEMO-01, DEMO-02
**Success Criteria** (was am Ende wahr sein muss):
  1. Die Studierende lädt ein Foto oder PDF eines BAföG-Briefs hoch und bekommt eine Zusammenfassungskarte mit Absender, Frist(en), geforderter Handlung und Ziel; neben jedem Vorschlag steht ein wörtlicher Beleg aus dem Brieftext, eine Frist ohne wörtlichen Beleg erscheint als „keine Frist gefunden“, und jede KI-Ausgabe ist als KI-generiert mit „bitte Original prüfen“ gekennzeichnet.
  2. Die Studierende bestätigt die Zusammenfassung mit einem bewussten Klick (keine Vorauswahl) oder korrigiert einzelne Felder, lädt für jede bestätigte Frist eine .ics-Datei aus den bestätigten Werten herunter, und der Text zum nächsten Schritt verweist auf das Upload-Portal oder BAföG Digital, nie auf E-Mail, und gibt Inhalte wieder, ohne rechtlich zu bewerten.
  3. Die App schlägt die Behörde aus der festen Berliner Liste vor (mit „Nicht in der Liste“) und ein vorhandenes oder neues Ziel; die Studierende bestätigt oder wählt anders, und die Karte erscheint danach in der Behördenübersicht unter Behörde, Ziel, Meilenstein und Briefkarte mit Aufgaben und Fristen, wobei die Meilensteine aus der kuratierten BAföG-Vorlage (M1 bis M8, je Schritt Quell-URL, Abrufdatum und Zitat, von einer zweiten Person fachlich gegengelesen) nur angezeigt werden.
  4. Jede Bestätigung oder Korrektur an Zusammenfassung, Behörde und Ziel wird nur mit Einwilligung als Lernereignis mit Typ (unverändert bestätigt, nach Bearbeitung bestätigt, korrigiert) gespeichert; die Vorschläge liegen serverseitig und der Browser sendet nur das Endergebnis, sodass ein manipulierter Aufruf kein Lernereignis fälschen kann. Der Testteil des Gold-Sets (8 bis 12 erfundene Briefe, ehrlich als klein und synthetisch ausgewiesen) ist eingefroren, bevor Lernereignisse ins Gedächtnis fließen.
  5. Der Demo-Ablauf (hochladen, bestätigen, Behörde, Ziel, Karte in der Übersicht) läuft bei abgeschaltetem Netz mit gespeicherten Antworten und Quellkopien, und ein automatischer Ende-zu-Ende-Test deckt genau diesen Ablauf ab.
**Plans:** 8/9 plans executed (1 Lückenschluss-Plan offen)
**Wave 1**
- [x] 02-01-PLAN.md — Upload und belegte Vorschau
- [x] 02-02-PLAN.md — Gold-Set und eingefrorener Testteil
- [x] 02-03-PLAN.md — Quellenvorlage und fachliche Zweitprüfung

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-04-PLAN.md — Datenmigration und gemeinsame Bestätigung

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 02-05-PLAN.md — Behördenwahl, Antragswahl und Korrektur

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 02-06-PLAN.md — Briefübergreifende Belege und Kalenderexport

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 02-07-PLAN.md — Lernereignisse mit Einwilligung

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 02-08-PLAN.md — Offline-Demo und Ende-zu-Ende-Prüfung

**Wave 7** *(Lückenschluss aus 02-VERIFICATION.md)*
- [ ] 02-09-PLAN.md — Altbestand im Browser bestätigen (CR-01), wirksames `[hidden]`, unplausibler Monat und Fehlerseite für GET (WR-01, WR-02)
**UI hint**: yes
**Demo-kritisch:** ja

### Phase 3: Quellenabruf, Freigabe und Meilenstein-Vorschlag
**Goal:** Die Meilensteinvorlage bleibt belegt und aktuell, weil ein eigenes Skript amtliche Quellen im Intervall abruft, Änderungen markiert und das Team sie im Lern-Dashboard übernimmt oder verwirft; für einen neuen Brief schlägt die App den Meilenstein vor, den die Studierende bestätigt oder selbst abhakt.
**Mode:** mvp
**Depends on:** Phase 2
**Requirements:** QUELL-01, QUELL-02, QUELL-03, QUELL-04, QUELL-05, QUELL-06, MEIL-02, MEIL-03, MEIL-04
**Success Criteria** (was am Ende wahr sein muss):
  1. Das Team startet den Abruf im Lern-Dashboard mit „Jetzt prüfen“, und die Windows-Aufgabenplanung startet dasselbe Skript im Intervall; abgerufen werden nur Domains der Allowlist (HTML und PDF), pro Quelle werden Text, Inhaltshash und Abrufdatum gespeichert, und während einer Nutzeranfrage wird nie live abgerufen.
  2. Jede Quelle zeigt einen Status (ok, geändert, blockiert, Zertifikatsfehler, kein Text, veraltet); der Abruf beachtet robots.txt, nennt sich mit eindeutigem User-Agent, lehnt eine Weiterleitung aus der Allowlist heraus ab (Test) und schaltet die TLS-Prüfung nie ab, und eine blockierte Quelle kann das Team manuell importieren.
  3. Eine inhaltliche Änderung (nur Hauptinhalt, ohne Banner und Datumszeilen) erscheint im Dashboard als „ausstehend“ mit Textvergleich; das Team übernimmt oder verwirft sie, und erst eine Übernahme erzeugt eine neue Vorlagenversion; dieser Ablauf ist ohne Netz mit einem Fixture-Lauf vorführbar.
  4. Für einen neuen Brief schlägt die App einen Meilenstein aus der Vorlage vor (oder „weiß nicht“), und die Studierende bestätigt oder wählt anders; diese Bestätigung wird als vierter Prüfpunkt mit demselben Lernmechanismus wie in Phase 2 als Lernereignis gespeichert.
  5. Die Studierende hakt einen Meilenstein manuell ab und macht das rückgängig, die App hakt nie selbst ab, und jeder Meilenstein zeigt seinen Quellenstatus mit Abrufdatum, freigegeben von und „veraltet“ bei altem Stand.
**Plans:** TBD
**UI hint**: yes
**Demo-kritisch:** teilweise (Fixture-Lauf); zuerst kürzen

### Phase 4: Lern-Dashboard und Belege
**Goal:** Das Team sieht im Lern-Dashboard belegt, ob der Agent messbar besser wird (Verlauf, Trefferquote pro Prüfpunkt auf dem eingefrorenen Testteil, Regelversionen), und die Studierende kann einen Brief samt allem Gelernten löschen.
**Mode:** mvp
**Depends on:** Phase 2
**Requirements:** LERN-03, LERN-05, LERN-06, LERN-07, DATA-04
**Success Criteria** (was am Ende wahr sein muss):
  1. Im Lern-Dashboard sieht das Team den Verlauf der Lernereignisse (geschwärzt, mit Typ unverändert bestätigt, nach Bearbeitung bestätigt oder korrigiert) und die Zustimmungsrate pro Prüfpunkt; die Live-Quote heißt ausdrücklich „Zustimmungsrate“ und nicht „Genauigkeit“.
  2. Das Dashboard zeigt die Trefferquote beim ersten Versuch pro Prüfpunkt (Zusammenfassung, Behörde, Ziel und, sobald Phase 3 geliefert hat, Meilenstein) auf dem eingefrorenen Testteil, jeweils mit Stichprobengröße n und dem Hinweis, dass das Gold-Set klein und synthetisch ist.
  3. Eine neue Regelversion wird nur übernommen, wenn sie auf dem Testteil an keinem Prüfpunkt schlechter ist (gleiche Werte reichen nicht als Verbesserung), und das Dashboard zeigt, welche Version übernommen oder abgelehnt wurde und warum.
  4. Jeder Lauf trägt Regelversion, Modell-ID und Prompt-Hash, und diese drei Angaben sind im Dashboard pro Lauf einsehbar.
  5. Die Studierende löscht einen Brief, und danach sind Karte, Lernereignisse und daraus gelernte Beispiele weder in der Übersicht noch im Dashboard noch im Gedächtnis des Agenten auffindbar.
**Plans:** TBD
**UI hint**: yes
**Demo-kritisch:** teilweise (erste Zahlen)

## Demo-Fahrplan und Kürzungsreihenfolge

**Harte Termine:** Demo-Freeze 02.01.2027, Fortschrittspräsentation 05.01.2027. Der Demo-Ablauf wird mit abgeschaltetem WLAN geprobt; es gibt ein Backup-Video; gezeigt werden nur erfundene Briefe.

**Kürzungsreihenfolge bei Zeitnot** (zuerst kürzen, oben beginnend):
1. Phase 3, Meilenstein-Vorschlag und Abhaken (MEIL-02, MEIL-03).
2. Phase 3, echter Quellenabruf; stattdessen den Fixture-Lauf mit Freigabe zeigen (QUELL-01 bis QUELL-06 als Lauf mit gespeicherter Kopie).
3. Phase 4, Ausbau des Dashboards (LERN-06, LERN-07); erste Zahlen aus LERN-03 und LERN-05 bleiben.
4. Nie kürzen: Brieffluss und Behördenübersicht (Phase 2) sowie das Löschen eines Briefs (DATA-04, Empfehlung: Datenschutz vor Dashboard-Ausbau).

**Erster Kandidat in Phase 1:** DATA-02 (getrennte Einwilligungen). Die Recherche empfiehlt für den Schnitt eine Lerneinwilligung plus verpflichtenden Hinweis vor dem Senden und die Aufspaltung als dokumentierte Grenze. Das ist eine Teamentscheidung; die Anforderung bleibt bis dahin in v1.

**Inhalte sind der Engpass, nicht der Code:** Behördenliste mit Aliassen, BAföG-Vorlage M1 bis M8 mit Zitaten und 8 bis 12 erfundene Briefe mit Beschriftung starten parallel zu Phase 1 und werden von einer zweiten Person gegengelesen.

**Recherche-Hinweise für `/gsd-plan-phase`:**
- Phase 2: Berliner Zuständigkeit je Hochschule und echte Absenderbezeichnungen (Alias-Liste); Brieftypen sind eine Hypothese; Zugang zu anonymisierten echten Briefen klären.
- Phase 3: CSS-Selektoren je Quelle am echten Seitenaufbau; Nutzungsbedingungen von bafög.de und studierendenWERK BERLIN (Teamentscheidung); BMBF `Crawl-delay: 30`; Aufgabenplanung einmal auf dem Zielrechner testen; PDF-Textlayer prüfen. Die Allowlist enthält nicht `service.berlin.de` und `berlin.de`.
- Phase 4: Größe und zurückgehaltener Anteil des Gold-Sets, Umgang mit schwachen Beschriftungen; Aufbewahrung beim Modellanbieter bestätigen.
- Phase 1 ist Standardmuster (SQLite, Migrationen, Jinja2, Pilot-Entfernung) und braucht keine eigene Recherche.

## Progress

**Execution Order:**
Phasen laufen in numerischer Reihenfolge: 1 → 2 → 3 → 4. Phase 4 darf bei Zeitnot vor Phase 3 geplant und ausgeführt werden.

Statuswörter bleiben englisch, damit die GSD-Werkzeuge die Tabelle fortschreiben können (Not started = nicht begonnen, In progress = in Arbeit, Complete = erledigt, Deferred = zurückgestellt).

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Fundament | 11/11 | Complete    | 2026-12-20 |
| 2. Brief, Behörde, Ziel und Karte | 8/8 | In Progress | - |
| 3. Quellenabruf, Freigabe und Meilenstein-Vorschlag | 0/0 | Not started | - |
| 4. Lern-Dashboard und Belege | 0/0 | Not started | - |
