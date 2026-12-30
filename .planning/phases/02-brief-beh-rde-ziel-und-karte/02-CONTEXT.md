# Phase 2 · Brief, Behörde, Ziel und Karte

<domain>
Eine Studentin soll nach dem zweiten BAföG-Schreiben erkennen, welche Aufgabe offen ist, bis wann sie erledigt werden muss und welche Briefstellen das belegen. Der Weg vom Upload bis zur bestätigten Karte muss auch offline mit erfundenen Schreiben funktionieren. Die Web-App nutzt im Onlinebetrieb die direkte Claude-API.
</domain>

<decisions>

### Aufgaben, Fristen und Belegstellen

- **D-01:** Offene BAföG-Aufgabe zuerst, mit Frist und Belegen.
- **D-02:** Beide wörtlichen Zitate sofort lesbar, mit Briefdatum und Kennzeichnung Aufgabe oder Frist.
- **D-03:** Keine Frist gefunden, Verweiszitat zeigen und gezielt das Hinzufügen des genannten Briefs anbieten.
- **D-04:** Früheste belegte Frist zuerst. Aufgaben ohne belegtes Datum direkt darunter in der Gruppe „Frist noch zu klären“.

### Zuordnung zum Antrag

- **D-05:** Plausiblen Antrag zuerst vorschlagen und das passende Semester als Grund nennen. Andere Anträge bleiben wählbar. Erst nach Bestätigung zuordnen.
- **D-06:** Zuordnung im selben Schritt abschließen. Die Studentin wählt einen vorhandenen Antrag oder legt einen neuen an.
- **D-07:** Bearbeitbarer Vorschlag: BAföG · Sommersemester 2027, wenn dieses Semester im Brief steht. Ohne Semesterangabe lautet der Vorschlag BAföG-Antrag.
- **D-08:** Bestehenden Antrag mit Datum des letzten Briefs zur Auswahl zeigen. Wer einen weiteren Antrag anlegt, muss einen unterscheidbaren Namen vergeben.

### Bestätigung und Korrektur

- **D-09:** Das korrigierte Datum steht mit Briefzitat und dem Hinweis „Von dir geändert“ im Vordergrund. Der ursprüngliche KI-Vorschlag ist aufklappbar.
- **D-10:** Bei der abschließenden Prüfung vor dem Bestätigen. Von dort kann die Studentin Datum oder Belegstelle korrigieren.
- **D-11:** Gemeinsame Abschlussansicht mit „Ändern“ je Bereich. Ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ übernimmt alle angezeigten Werte zusammen.
- **D-12:** Direkt in der Abschlussansicht einen Antrag der neuen Behörde auswählen oder anlegen. Aufgabe, Frist und bisherige Korrekturen bleiben sichtbar und erhalten.
</decisions>

<canonical_refs>
- .planning/PROJECT.md beschreibt den Produktvergleich und den lokalen Test durch zwei Kolleginnen.
- .planning/ROADMAP.md und .planning/REQUIREMENTS.md enthalten die vollständigen Phase-2-Kriterien einschließlich Einwilligung, bestätigtem Kalenderexport, kuratierter Meilensteinvorlage und eingefrorenem Testteil des Gold-Sets.
- .planning/phases/01-fundament/01-CONTEXT.md hält die bestehenden Speicher- und Lernregeln fest.
</canonical_refs>

<code_context>
core.py bündelt Upload, Korrektur, Kalenderexport und Übersicht in start_letter, correct_letter, ics_for und overview. Für die Planung die bestehenden Wege in app.py und web/templates sowie die SQLite-Migrationen berücksichtigen. Lernereignisse pro Prüfpunkt setzen Lernfreigabe voraus, auch bei gemeinsamer Bestätigung.
</code_context>

<specifics>
Abnahmebeispiel aus testfaelle/bafoeg/01-nachforderung/: Der Brief vom 20. April meldet die Immatrikulationsbescheinigung als eingegangen. Formblatt 3 bleibt offen. Der 29. April 2027 ist nur im Schreiben vom 8. April belegt. Beide Belege müssen an der offenen Aufgabe sichtbar sein. Fehlt der erste Brief, muss das Hinzufügen gezielt angeboten werden.
Der zweite erfundene Fall in testfaelle/bafoeg/02-nachforderung/ ermöglicht den späteren Vergleich in umgekehrter Reihenfolge. Beide Fälle dienen dem lokalen Teamtest.
</specifics>

<deferred>
Die automatische Meilensteinzuordnung gehört laut Roadmap zu Phase 3. In Phase 2 wird die kuratierte Vorlage angezeigt.
</deferred>
