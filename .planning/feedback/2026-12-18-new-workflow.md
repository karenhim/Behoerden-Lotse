# Neuer Ablauf und Feedback (18.12.2026)

Quelle: Eingabe des Teams an Codex, Roadmap-Vorschlag von Codex, Kritik von Claude, Entscheidungen des Teams.

## 1. Eingabe des Teams an Codex (Original, unverändert)

```
// Update:
- app has navbar:
1. Upload Letter
2. Behoerde Uebersicht
3. Admin dashboard for self learning (transparency and see how the agent gets better everytime) - can also see logs / history of past inputs
- Brief Zusammenfasung karte has one more column = goal/ Ziel. This is going to reference to what we already have in Uebersicht. Or make a new one if no mapping is found.
- make the architecture SIMPLE and reduce complexity.
- Make the web app auf deutsch
- Documentation momentan auf englisch
-----
// New User flow

* = learning checkpoint calculated for learning loop
% = question for you (codex)

upload a letter -> behoerden lotse reads -> output a summary and ask user for confirmation* -> case will be mapped to Behoerden Uebersicht by ai. -> a button to report if a the mapping is not correct (with user input of which behoerde ist correct).*
%is having a predefined Behoerde list helpful/ efficient to reduce error and help mapping? -> dashboard shows the letter summary card and creates a next steps plan for the user until user achieves target. User can tick off a "milestone". -> if user uploads a letter that is detected to be in the next milestone, the ai can map the letter summary automatically to the milestone and checks it off for the user -> if letter is a side task (that does not belong to the milestone...e.g Daten nachreichen), a new branch is created for the letter (if they have shared goal)
-----
// architecture of Behoerde Uebersicht
highest to lowest:
Behoerde -> Ziel (goal wird bestaetigt) -> Milestone -> Letter summary cards (includes clear TODOS and deadlines)
```

Hinweis: „Documentation momentan auf englisch“ wurde am 18.12.2026 geändert: Dokumentation jetzt ebenfalls auf Deutsch.

## 2. Roadmap-Vorschlag von Codex (übersetzt)

| Phase | Ergebnis |
|---|---|
| 1. Briefe bestätigen und ordnen | Deutsche Web-App mit Brief hochladen, Behördenübersicht und Lern-Dashboard in der Navigation. Ziel auf der Zusammenfassungskarte. Nach der Bestätigung ein bestehendes oder neues Ziel vorschlagen, das die Nutzer:in bestätigt. Die Nutzer:in kann die zugeordnete Behörde korrigieren. |
| 2. Nutzer:innen zum Ziel führen | Mit BAföG beginnen. Amtlich belegte nächste Schritte unter Behörde → Ziel → Meilenstein → Briefkarten, mit klaren Aufgaben und Fristen. Meilensteine abhaken. Ein neuer Brief kann einen Meilenstein als erledigt markieren, wenn er den Abschluss ausdrücklich bestätigt, mit Rückgängig. Eine Aufforderung wie „Unterlagen nachreichen“ wird eine Nebenaufgabe unter demselben Ziel. |
| 3. Zeigen, was der Agent lernt | Admin-Verlauf mit geschwärzten Eingaben, Bestätigungen der Zusammenfassung, Korrekturen der Zuordnung und Regelversionen. Trefferquote für Zusammenfassung und Zuordnung getrennt messen. Regelversionen auf denselben Testbriefen vergleichen, damit das Dashboard zeigt, ob eine Änderung besser war. |

Eine kleine feste Behördenliste hilft: kanonischer Name, übliche Absender-Aliasse, Zuständigkeit wo relevant, dazu „Nicht in der Liste“. Eine Web-App und eine Datenbank für Vorgänge, Meilensteine und Lernereignisse. Brief lesen, Vorgang zuordnen und amtliche Quellen prüfen bleiben getrennte Schritte; MCP kann sie später freigeben. Doku auf Englisch, Oberfläche auf Deutsch.

## 3. Kritik von Claude (Zusammenfassung)

1. Der nicht eingecheckte Pilot zur Wohnsitz-Anmeldung (`services.py`, `mcp_server.py`, Änderungen an `app.py`) passt nicht zum BAföG-Ablauf.
2. Von der KI geschriebene Schrittpläne für einen Rechtsvorgang riskieren erfundene Schritte und Fristen; heute prüft nichts gegen amtliche Quellen.
3. Die zuständige BAföG-Stelle hängt vom Ort ab (Studierendenwerk / Amt für Ausbildungsförderung), Zuständigkeit zählt also von Anfang an.
4. Automatisches Abhaken liefert kein Lernsignal; Vorschlagen + Bestätigen ist einfacher und erzeugt Beschriftungen.
5. Nebenzweige machen es komplizierter; eine Nachforderung kann eine Karte mit Aufgabe im selben Meilenstein sein.
6. Lernsignale sind schwach: Ein schnelles „Bestätigen“ ist eine schwache Beschriftung, und keine Meldung heißt nicht richtig. Für die Trefferquote der Zuordnung braucht es Testbriefe mit Behörde / Ziel / Meilenstein.
7. Bekannte Fehler zuerst beheben: Einwilligungs-Fehler in `correct.py`, nicht atomare Dreifach-Speicherung, lückenhafte Schwärzung, kein Zugriffsschutz.
8. „Eine Datenbank“ heißt Umzug von JSON + JSONL + SQLite in eine SQLite-Datei; das HTML raus aus `app.py`.
9. Der Lernkreislauf ist die Kernidee; das Lern-Dashboard sollte nicht zuletzt kommen, wenn es bewertet wird.

## 4. Entscheidungen des Teams (18.12.2026)

| # | Entscheidung |
|---|---|
| 1 | **Pilot Wohnsitz-Anmeldung streichen.** |
| 2 | Die KI prüft ihre Empfehlung immer gegen die amtliche Webquelle, und die Nutzer:in muss bestätigen. Jede Bestätigung oder Korrektur ist Lernmaterial. |
| 3 | **Nur Berlin, für alles** (Behördenliste, BAföG-Stelle, Quellen). |
| 4 | Meilensteine: vorschlagen + bestätigen, kein stilles Abhaken. |
| 5 | Keine Nebenzweige: Behörde → Ziel → Meilenstein → Briefkarte, Aufgaben und Fristen auf den Karten. |
| 6 | Lernsignale wie beschrieben akzeptiert; vor einer Veröffentlichung braucht es einen Testplan. |
| 7 | Die bekannten Fehler gehören zu den nächsten Schritten. |
| 8 | Eine SQLite-Datenbank; HTML aus `app.py` herauslösen. |
| 9 | **Fortschrittspräsentation am 05.01.2027**, bewertet nach Raster. Der Foliensatz muss so schnell wie möglich fertig sein, damit das Team ihn vorher bespricht. |
| 10 | Für die Demo am 05.01. läuft ein dünner Ausschnitt des neuen Ablaufs Ende-zu-Ende. |
| 11 | Automatisierung ist der Kern: Quellen werden im Intervall automatisch abgerufen (gespeicherte Kopie + Änderungserkennung); das Team übernimmt Änderungen im Lern-Dashboard. |
| 12 | Alles auf Deutsch, auch die Dokumentation. |

### Präsentationsauftrag (05.01.2027)
Aktuellen Stand frei präsentieren; danach Fragen; Bewertung nach Raster. Mögliche Inhalte (Schwerpunkte setzen, nicht alles nötig):
- Problem und Idee: für wen, welches Problem, was gibt es schon, was ist neu
- Ziele seit dem letzten Termin: geplant und erreicht
- Belege: Demo, Testergebnisse, Kennzahlen, Nutzerfeedback
- Entscheidungen: was und warum, Alternativen und Abwägungen
- Änderungen und Grenzen: was nicht funktioniert hat, was geändert wurde, wo Grenzen sind
- Nächste Schritte: konkrete, nachprüfbare Ziele bis zur nächsten Präsentation

## 5. Überarbeitete Roadmap (Eingabe für GSD)

| Phase | Ergebnis |
|---|---|
| 1. Fundament | Pilot entfernen. Daten in eine SQLite-Datei. Einwilligungs- und Korrekturfehler beheben. Deutsche Oberfläche mit drei Reitern. |
| 2. Brief → Behörde → Ziel | Bestätigung der Zusammenfassung. Berliner Behördenliste mit Aliassen und „Nicht in der Liste“. Zielvorschlag, von der Nutzer:in bestätigt. Jede Bestätigung oder Korrektur wird als Lernereignis gespeichert. |
| 3. BAföG-Meilensteine (Berlin) | Meilensteinvorlage, geprüft gegen amtliche Berliner Quellen (URL + Abrufdatum), automatischer Quellenabruf. KI schlägt den Meilenstein für einen neuen Brief vor; die Nutzer:in bestätigt. Manuelles Abhaken. |
| 4. Lern-Dashboard | Verlauf, Trefferquote pro Prüfpunkt, Vergleich von Regelversionen auf einem beschrifteten Berliner BAföG-Gold-Set. |

## 6. Offene Teamfragen: vorläufige Antworten (18.12.2026)

Noch nicht im Team besprochen; die Antworten können sich ändern.

| # | Frage | Vorläufige Antwort | Folge für die Planung |
|---|---|---|---|
| 1 | Dürfen bafög.de und stw.berlin automatisch abgerufen werden (Nutzungsbedingungen)? | Unbekannt | Abruf so bauen, dass er auch ohne Erlaubnis funktioniert: gespeicherte Testseiten (`--fixture`) und manueller Import als Standardweg für die Demo; Live-Abruf nur, wenn die Bedingungen es erlauben. Klärung vor dem ersten echten Lauf. |
| 2 | Zugang zu echten, geschwärzten BAföG-Briefen? | Ja, aber unklar, ob die Kolleginnen sie teilen wollen | Gold-Set startet mit erfundenen Briefen; echte Briefe nur freiwillig, geschwärzt und mit schriftlicher Einwilligung der Person. |
| 3 | Wer prüft Quellenänderungen fachlich? | Zwei Kolleginnen aus dem Team | Freigabe im Lern-Dashboard speichert, wer freigegeben hat. |
| 4 | AI-Act-Fristen vor der Präsentation auf EUR-Lex prüfen | Einverstanden | Prüfpunkt in der Präsentationsvorbereitung. |
