# Phase 2 · Brief, Behörde, Ziel und Karte

<user_constraints>

## User Constraints (from CONTEXT.md)

### Aufgaben, Fristen und Belegstellen

- **D-01** Offene BAföG-Aufgabe zuerst, mit Frist und Belegen.
- **D-02** Beide wörtlichen Zitate sofort lesbar, mit Briefdatum und Kennzeichnung Aufgabe oder Frist.
- **D-03** Keine Frist gefunden, Verweiszitat zeigen und gezielt das Hinzufügen des genannten Briefs anbieten.
- **D-04** Früheste belegte Frist zuerst. Aufgaben ohne belegtes Datum direkt darunter in der Gruppe „Frist noch zu klären“.

### Zuordnung zum Antrag

- **D-05** Plausiblen Antrag zuerst vorschlagen und das passende Semester als Grund nennen. Andere Anträge bleiben wählbar. Erst nach Bestätigung zuordnen.
- **D-06** Zuordnung im selben Schritt abschließen. Die Studentin wählt einen vorhandenen Antrag oder legt einen neuen an.
- **D-07** Bearbeitbarer Vorschlag: BAföG · Sommersemester 2027, wenn dieses Semester im Brief steht. Ohne Semesterangabe lautet der Vorschlag BAföG-Antrag.
- **D-08** Bestehenden Antrag mit Datum des letzten Briefs zur Auswahl zeigen. Wer einen weiteren Antrag anlegt, muss einen unterscheidbaren Namen vergeben.

### Bestätigung und Korrektur

- **D-09** Das korrigierte Datum steht mit Briefzitat und dem Hinweis „Von dir geändert“ im Vordergrund. Der ursprüngliche KI-Vorschlag ist aufklappbar.
- **D-10** Bei der abschließenden Prüfung vor dem Bestätigen. Von dort kann die Studentin Datum oder Belegstelle korrigieren.
- **D-11** Gemeinsame Abschlussansicht mit „Ändern“ je Bereich. Ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ übernimmt alle angezeigten Werte zusammen.
- **D-12** Direkt in der Abschlussansicht einen Antrag der neuen Behörde auswählen oder anlegen. Aufgabe, Frist und bisherige Korrekturen bleiben sichtbar und erhalten.

**Ermessensspielraum:** Im Phasenkontext ist kein eigener Abschnitt dazu ausgewiesen.

**Zurückgestellt:** Die automatische Meilensteinzuordnung gehört laut Roadmap zu Phase 3. In Phase 2 wird die kuratierte Vorlage angezeigt.

</user_constraints>

## Summary

**Stand 21.12.2026.** Der wichtigste Umbau liegt zwischen Analyse und Speicherung der bestätigten Karte. Der Kern schreibt schon beim Upload die Vorhersage. Korrekturen laufen heute ins Lern-Gedächtnis, Übersicht und Export lesen weiterhin die ursprüngliche Vorhersage. Für Phase 2 empfiehlt sich ein gemeinsamer Abschluss im Kern mit drei getrennten Prüfentscheidungen. Die Weboberfläche und der Offline-Modus sollen denselben Abschluss benutzen. [VERIFIED: core.py:82-112,114-151,153-168]

Ein Folgeschreiben kann einen von zwei Nachweisen erledigen und für den anderen auf die frühere Frist verweisen. Die Belegstellen für die offene Handlung und deren Datum brauchen getrennte Herkunft. Die zwei synthetischen Paarfälle liefern überprüfbare Sollwerte. April: Formblatt 3, 29. April 2027. Mai: Lohnabrechnung für März, 24. Mai 2027. [VERIFIED: testfaelle/bafoeg/01-nachforderung/musterloesung.md:7-15; testfaelle/bafoeg/02-nachforderung/musterloesung.md:7-15]

## Architectural Responsibility Map

| Fähigkeit | Verantwortung | Übergabe |
|---|---|---|
| Foto/PDF lesen, schwärzen, strukturierten Vorschlag gewinnen | Pipeline mit OCR und Extraktion | Modellaufruf vor Schreibtransaktion, Entwurf im Kern validieren |
| Belegprüfung, Antragswahl, Fristauflösung | Python-Kern | Geschwärzte Brieftexte des gewählten Vorgangs, serverseitiger Originalvorschlag |
| Änderungen und abschließende Prüfung | Browser mit deutschen Vorlagen | Bearbeitete Endwerte und ausgewählte IDs, Server prüft erneut |
| Bestätigung, Kalender und Übersicht | Kern und SQLite | Ein Commit für Karte, Belege und zulässige Lernereignisse, Export aus bestätigtem Stand |
| Amtliche Vorlage, Offline-Antworten, Testteil | Versionierte Projektdateien mit getrennten Lesern | App liest nur freigegebene Inhalte und Demo-Replays; Auswertung besitzt die Sollwerte |

<phase_requirements>

## Phase Requirements

Anforderungstexte aus dem Anforderungskatalog, Zuordnung und Umfang aus der Roadmap. Die dritte Spalte beschreibt geplante Prüfungen. [VERIFIED: .planning/REQUIREMENTS.md; .planning/ROADMAP.md, Phase 2]

| ID | Anforderung | Nachweis in der Planung |
|---|---|---|
| BRIEF-01 | Die Studierende kann ein Foto oder PDF eines BAföG-Briefs hochladen und bekommt eine Zusammenfassungskarte mit Absender, Frist(en), geforderter Handlung und Ziel. | Foto, Text-PDF und Scan über Upload → Karte, zwei Aufgaben und zwei Fristen erhalten |
| BRIEF-02 | Die Studierende kann die Zusammenfassung mit einem Klick bestätigen oder einzelne Felder korrigieren; es gibt keine Vorauswahl. | Unbestätigter Entwurf erzeugt keine Karte. Bewusster Klick, Feldänderung, erneuter Klick |
| BRIEF-03 | Neben jedem Vorschlag steht der Beleg aus dem Brieftext (wörtliches Zitat); eine Frist ohne wörtlichen Beleg wird als „keine Frist gefunden“ angezeigt. | Zitate im richtigen geschwärzten Brief, Referenzdatum getrennt von Frist, fehlender Erstbrief und nachträgliche Ergänzung |
| BRIEF-04 | Die Studierende kann für jede bestätigte Frist eine Kalenderdatei (.ics) herunterladen, erzeugt aus den bestätigten Werten. | Export je bestätigter Frist, korrigiertes Datum und bestätigte Handlung im Kalender, kein Export aus Vorschlag |
| BRIEF-05 | Der Text zum nächsten Schritt verweist auf den amtlichen Weg (Upload-Portal oder BAföG Digital), nie auf E-Mail, und gibt Inhalte wieder, ohne rechtlich zu bewerten. | Amtlicher freigegebener Link im nächsten Schritt, kein E-Mail-Ziel, manuelle Inhaltsprüfung |
| ZUORD-01 | Die App schlägt die Behörde aus einer festen Berliner Liste vor (kanonischer Name, Aliasse, Zuständigkeit; mindestens BAföG-Amt des studierendenWERKs BERLIN, BVA Köln, Hochschule, „Sonstige“). | Kanonische Liste, Alias, Zuständigkeit und unbekannter Absender |
| ZUORD-02 | Die Studierende kann die Behörde bestätigen, eine andere aus der Liste wählen oder „Nicht in der Liste“ angeben. | Wechsel, Sonstige und Nicht in der Liste explizit wählen |
| ZUORD-03 | Die App schlägt ein vorhandenes Ziel vor oder ein neues („BAföG-Förderung erhalten“); die Studierende bestätigt oder wählt anders. | Plausibler Semestergrund, Gleichstand ohne Vorauswahl, gleichen Namen im selben Amt abfangen |
| ZUORD-04 | Die Behördenübersicht zeigt Behörde → Ziel → Meilenstein → Briefkarte, mit Aufgaben und Fristen auf den Karten. | Bestätigte Karte unter dem gewählten Ziel nach Neustart; Übersicht zeigt Aufgabe und beide Belege zuerst |
| MEIL-01 | Es gibt eine kuratierte BAföG-Vorlage für Berlin (M1–M8), jeder Schritt mit Quell-URL, Abrufdatum und kurzem Quellenzitat, fachlich von einem Teammitglied geprüft. | Acht Schritte mit vollständigen Quellenfeldern, Zitat in lokaler Kopie, fachliche Freigabe durch zweite Person |
| DATA-05 | Jede KI-Ausgabe ist als KI-generiert gekennzeichnet, mit Hinweis „bitte Original prüfen“. | KI-Hinweis in jeder Vorschlags-, Detail-, Erklärung- und Bestätigungsansicht |
| LERN-01 | Jede Bestätigung oder Korrektur an den vier Prüfpunkten (Zusammenfassung, Behörde, Ziel, Meilenstein) wird mit Einwilligung als Lernereignis gespeichert, mit Typ: unverändert bestätigt, nach Bearbeitung bestätigt, korrigiert. | Pro Abschluss drei Ereignisse nur mit Lernfreigabe, korrekter Typ je Prüfpunkt, keine Duplikate |
| LERN-02 | Vorschläge werden serverseitig gespeichert; der Browser sendet nur das Endergebnis, damit Lernereignisse nicht verfälscht werden können. | Abgleich mit serverseitigem Original, fremde Bezüge oder übermittelte Ereignistypen zurückweisen |
| LERN-04 | Ein beschriftetes Berliner BAföG-Gold-Set (für die Demo 8–12 synthetische Briefe, ehrlich als klein ausgewiesen; Ziel 40–60 Briefe, mindestens 3 pro Brieftyp plus Negativbeispiele) hat einen eingefrorenen Testteil, der festgelegt wird, bevor Lernereignisse ins Gedächtnis fließen. | 8–12 synthetische Briefe, fixe Zuordnung und Inhaltsprüfsummen, kein Testvorgang in Gedächtnis oder Replay |
| DEMO-01 | Der Demo-Ablauf (hochladen → bestätigen → Behörde → Ziel → Karte in der Übersicht) läuft ohne Netz im Offline-Modus mit gespeicherten Antworten und Quellkopien. | Ohne API-Schlüssel und externen Netzverkehr beide Briefpaare über dieselben Handler bis zur Karte |
| DEMO-02 | Für den Demo-Ablauf gibt es einen automatischen Ende-zu-Ende-Test. | Automatischer Durchlauf mit Upload, Änderung, Bestätigung, Übersicht und Kalender |

</phase_requirements>

## Project Constraints (from AGENTS.md)

- Auf Deutsch antworten, planen und beschriften. Code und Bezeichner auf Englisch.
- Projektgedächtnis zu Beginn lesen und Übergabe anschließend über den vorgegebenen Add-Content-Aufruf anhängen. Branch, Commits, Arbeitsbaum und Übergabe prüfen, parallele Änderungen schützen.
- Review nach beobachtbarem Verhalten und Projektziel begründen, Stellen und Auswirkungen nennen, Unsicherheit festhalten.
- GSD steuert Phasen und Artefakte. Superpowers steuert TDD, Fehlersuche, Review und Abschlussprüfung. Pro testbarer Änderung zuerst roter Test, dann Umsetzung. Jedes automatisierte Plankommando erhält eine Fehlerbedingung. Belege aus frischen Läufen in SUMMARY und VERIFICATION.
- GSD-eigenes TDD ausgeschaltet lassen. Zugewiesene Skills verwenden, ersetzte Superpowers-Abläufe nicht separat starten. Rückmeldungen mit nächstem Schritt und kopierbaren Befehlen für Codex und Claude abschließen. [VERIFIED: AGENTS.md]

## Standard Stack

Bestehenden Python-Kern, SQLite, HTTPServer, Jinja2, Claude-Adapter, pypdf und Pillow wiederverwenden. Vorhandener Extraktionsvertrag: `FIELDS = ("sender", "deadline", "action")`. Bestehende Auswertung und CLI lesen diese Felder. Für die mehrwertige BAföG-Extraktion einen separaten strukturierten Vertrag bzw. eine kompatible Projektion vorsehen. Für den Onlinepfad den vorhandenen Adapter einsetzen. [VERIFIED: extractor.py:16-38; pipeline.py:24-49; sweep.py:50-73]

| Vorhandene Komponente | Beobachtung am Arbeitsplatz | Einsatz |
|---|---|---|
| Python / SQLite / pytest | 3.14.6 / 3.50.4 / 9.2.0 im Projektinterpreter ausgegeben | Migration, Kern- und HTTP-Tests |
| Jinja2 / Pillow / pypdf / anthropic | 3.1.6 / 13.0.0 / 7.4.2 / 2.17.0 laut installierten Distributionsmetadaten | HTML mit Escaping, Bilder, PDF-Text, Onlineadapter |

[VERIFIED: lokale Laufzeitabfrage sys.version, sqlite3.sqlite_version und pytest.__version__; lokale .venv-Distributionsmetadaten, 21.12.2026]. Empfehlung ohne Paketinstallation oder Versionswechsel.

## Architecture Patterns

```mermaid
flowchart TD
    U[Upload und Einwilligung] --> S{Senden erlaubt?}
    S -->|nein| X[Abbruch vor dem Lesen]
    S -->|ja| A[OCR, Schwärzung, Analyse über Claude oder Offline-Replay]
    A --> B{Speichern erlaubt?}
    B -->|nein| V[Ergebnis flüchtig anzeigen]
    B -->|ja| P[Originalvorschlag und Belegkandidaten speichern]
    P --> R[Zusammenfassung, Behörde und Antrag prüfen]
    R --> T{Konsistent und bewusst bestätigt?}
    T -->|nein| R
    T -->|ja| C[Karte und Belegbeziehungen atomar übernehmen]
    C --> L[Lernereignisse im selben Commit nur mit Lernfreigabe]
    L --> O[Übersicht und Kalender aus bestätigten Werten]
```

**Belegmodell und Fristen.** Pro Aufgabe eine stabile fachliche Identität und je Beleg die Rolle, Quellbrief-ID, belegtes Briefdatum und Textspanne im unveränderlichen geschwärzten Text speichern. Das Upload-Datum separat behalten. Geplante Invariante: Der serverseitig ausgeschnittene Text entspricht dem angezeigten Zitat; die Quellbrief-ID gehört zum bestätigten Antrag. Bei mehreren Fundstellen eine eindeutige Stelle verlangen. OCR-Zitate auf den transkribierten Text beziehen und das Original zur Gegenprüfung nennen. Ein Datum neben „Schreiben vom“ bezeichnet die Referenz. Eine Frist nur übernehmen, wenn die Datumsstelle tatsächlich zur geforderten Handlung gehört und der Verweis den passenden früheren Brief identifiziert. Bei mehrdeutigem Datum oder Antrag zur Prüfung zurückkehren. Bei späterem Hochladen des Erstbriefs den offenen Verweis neu prüfen und die ergänzte Frist bewusst bestätigen lassen. Die Negativprüfung soll einen anderen Antrag mit identischem Briefdatum einschließen. [Planung aus D-01–04 und BRIEF-03]

**Vorgang und Hierarchie.** Unterscheide das fachliche Ziel „BAföG-Förderung erhalten“ vom bearbeitbaren Antragsnamen. Eine Semesterübereinstimmung mit Briefstelle begründet einen Vorschlag; bei Gleichstand sind bestehende Vorgänge mit Datum des letzten Briefs und Neuanlage gleich zugänglich. Namen pro Amt mit derselben normalisierten Schreibweise eindeutig machen und Namenskonflikte im Formular erhalten. Beim Amtswechsel nur die inkompatible Antragsauswahl neu verlangen. Für Phase 2 die Vorlage vollständig anzeigen, unzugeordnete Karten innerhalb ihres Vorgangs sichtbar gruppieren. Die offene Aufgabe steht oben mit ihren zwei beschrifteten Zitaten. Früheste belegte Frist zuerst, danach die Gruppe ohne belegtes Datum. Bestätigter Eingang eines Nachweises darf andere offene Nachweise nicht schließen. [Planung aus D-01–08, D-12 und ZUORD-01–04]

**Bestätigen und Lernen.** Originalvorschlag bei Speicherfreigabe serverseitig behalten. Korrigierter Wert, gewählte Belegstelle, Amt und Ziel sind Endwerte. Vor dem Commit die Zugehörigkeiten, den Belegtext, die fachliche Datumsübereinstimmung und die tatsächlichen Einwilligungen aus der Datenbank prüfen. Auf der Abschlussseite Datum und Beleg vergleichbar machen. Ein ungelöster Widerspruch darf keinen belegten Kalendertermin erzeugen. Einen wiederholten identischen Abschluss anhand der Entwurfs-ID als schon bestätigt beantworten. Einen konkurrierenden abweichenden Abschluss mit dem aktuellen Stand zur erneuten Prüfung zurückgeben. [Planung aus BRIEF-02–04, LERN-01–02 und D-09–12]

Drei Ereignistypen benötigen ein beobachtbares Unterscheidungsmerkmal. Gleiche Endwerte beweisen keine zwischenzeitliche Bearbeitung. Empfehlung: Eine Bearbeitung über eine vom Kern quittierte Übernahme eines bearbeiteten Teilentwurfs erfassen. Anschließend je Prüfpunkt aus Original, letztlich bestätigtem Wert und registrierter Bearbeitung unterscheiden: unverändert bestätigt, nach Bearbeitung zum Original zurückgekehrt und bestätigt, oder korrigiert. Diese Operationalisierung vor der Implementierung im Plan explizit benennen. Der Browser liefert weder Original noch Ereignistyp. Auswahl eines anderen Ziels darf die beiden übrigen Prüfpunkte nicht als korrigiert markieren. [ASSUMED: Operationalisierung des zweiten Typs; LERN-01 definiert die drei Namen, aber keine Messregel.]

**Amtlicher Inhalt.** Vorhandene fachliche Kandidaten für M1–M8 von Zuständigkeit bis Förderungsende im Quellenregister der Vorrecherche einzeln prüfen. Für jeden Schritt URL, Abrufdatum, kurzes Originalzitat und lokale Quellenfassung sichern. Tatsächliche zweite Person prüft Zuordnung, Aktualität und Wiedergabe. Namen und Prüfdatum erst nach erfolgter Freigabe eintragen. Im Onlinekontakt nennt das studierendenWERK BERLIN den Nutzerbereich von BAföG Digital und das Upload-Portal. Die konkrete Voraussetzung (etwa vorhandene Förderungsnummer) je Zielseite prüfen. Der Hinweis darf niemals aus einer allgemeinen amtlichen Frist ein verbindliches Datum für einen einzelnen Brief bilden. [CITED: https://www.stw.berlin/finanzierung/checkliste.html] [CITED: https://www.berlin-bafoeg.de/BAfoeGOnline/BAfoeg/FormblattAuswahl.aspx?redirected=1] [VERIFIED: .planning/research/FEATURES.md:145-152]

## Don't Hand-Roll

| Aufgabe | Vorhandenen Weg verwenden | Integration |
|---|---|---|
| Transaktion und Migration | `with db.tx(self.conn):` und fortlaufende SQL-Migration | Kern besitzt den gemeinsamen Commit. Zweiter Aufruf von öffentlich transaktionalen Methoden würde verschachteln. [VERIFIED: core.py:89-91; db.py:38-65] [CITED: https://www.sqlite.org/lang_transaction.html] |
| Kalender | `def make_ics(deadline_iso, summary, description=""):` | Erst nach Auswahl genau einer bestätigten Frist aufrufen. [VERIFIED: ics.py:13-17] |
| Offline-Testserver | Vorhandene HTTP- und temporäre DB-Fixtures | Normale Uploadroute, HTML-Ausgabe und persistierte Sicht nach erneutem Laden prüfen. [VERIFIED: tests/conftest.py:69-118] |

## Code Examples

Vorhandene Grenze für Speicherung und Lernen, aus dem Kern. Für jeden neuen Schreibpfad die gespeicherte Freigabe im Kern prüfen. [VERIFIED: core.py:44-48]

```python
return {"send": True, "store": bool(store), "learn": bool(store) and bool(learn)}
```

**Empfohlener Transaktionsablauf (Pseudocode, neue Namen):**

```text
BEGIN
  gespeicherten Entwurf und Einwilligungen neu laden
  bereits bestätigte Version und Wiederholung prüfen
  Endwerte, Quellbriefe und Zugehörigkeit innerhalb des Antrags prüfen
  bestätigten Zustand, Aufgaben, Einzelnachweise und Fristen schreiben
  bei Lernfreigabe je tatsächlich geprüftem Bereich ein Ereignis schreiben
COMMIT
```

## Common Pitfalls

1. **Gold-Antworten als Offline-Modell.** Der heutige Offline-Start lädt den Fake aus den Tests und die Gold-Zeilen. Der Fake identifiziert Briefe über die ersten 40 Zeichen. Zwei Briefe vom selben Amt können denselben Anfang haben. Einen eigenen Replay-Katalog aus demonstrierbaren synthetischen Fällen verwenden. Nach vollständigem geschwärztem Inhalt bzw. bei Bild-OCR über eine eindeutige Fixture-Kennung zuordnen. Unbekannte Eingaben verständlich zurückweisen. Kein automatischer Wechsel zum Online-Modell. [VERIFIED: app.py:269-290; tests/conftest.py:13-51]
2. **Testteil wird indirekt Trainingsmaterial.** Vor dem ersten Lernfluss das beschriftete kleine Set festlegen. Split nach zusammengehörigem Antrag samt aller Folgebriefe und Varianten, Manifest mit stabilen IDs und Inhaltsprüfsummen versionieren. Team-Demofälle als öffentlich bekannte Entwicklungsfälle behandeln. Testtexte und Labels aus Replay, Suchgedächtnis, Seed, Regelentwicklung und manuellen Demo-Anleitungen ausschließen. Auch neue Upload-IDs dürfen dieselben reservierten Texte nicht ins Gedächtnis schleusen. Auswertungen getrennt mit eigener temporärer DB durchführen. Ein nachträglicher Split oder der Ausschluss eines einzigen Quellen-IDs genügt dafür nicht. [Planung aus LERN-04; VERIFIED: sweep.py:13-15,50-57]
3. **Altdaten als bestätigt ausgeben.** Vorhandene gespeicherte Briefe können vor Einführung des Prüfschritts angelegt worden sein. Für diese einen sichtbaren Altbestand mit expliziter Prüfung vorsehen. Bestehende Lernkorrekturen belegen keine Zustimmung zur gesamten Karte. Altbestand, abgebrochener Entwurf und bestätigte Karte getrennt testen. Prüfen, dass ein überholter Export-Link die Bestätigung nicht umgeht. [VERIFIED: core.py:114-168]
4. **Senden, Speichern und Lernen vermischen.** Ohne Speicherfreigabe nur temporäre Anzeige und bestehende inhaltsfreie Metadaten. Keine Entwürfe mit Inhalt, Antragszuordnungen oder Lernereignisse. Mit Speicherfreigabe ohne Lernen muss eine Nutzerin Datum und Zuordnung berichtigen und die richtige Karte speichern können. Für Nutzertexte die bestehende Schwärzung auch beim Nachbearbeiten anwenden. [VERIFIED: core.py:44-48,82-111,114-135]
5. **Gemessene Demoqualität überschätzen.** Replays prüfen deterministisches Produktverhalten. Sie messen keine echte Extraktionsgüte. Beim späteren Teamvergleich Aufgaben, Fristen und Belege zuerst, danach Zeit und Rückfragen erfassen. [VERIFIED: .planning/PROJECT.md, Abschnitt Kernwert]

## Runtime State Inventory

| Kategorie | Auswirkung der additiven Migration |
|---|---|
| Gespeicherte Daten | Bestehende Briefe und Korrekturen erhalten, fehlende Bestätigung explizit behandeln. Migration an temporärer DB mit Schema 001, Beispieldaten, Zweitlauf und erzwungenem Fehler prüfen. |
| Laufende Dienste | Für den lokalen HTTPServer Prozessneustart und erneutes Abrufen bestehender Daten testen. Externe Dienste sind für diese Datenmigration nicht vorgesehen. |
| Betriebssystem | Keine Änderung registrierter Aufgaben geplant. Intervallabrufe sind späterer Umfang. |
| Secrets / Umgebung | Für den Offline-Einstieg Start ohne API-Schlüssel belegen. Keine Umbenennung von Zugangsdaten vorgesehen. |
| Build-Artefakte | Neue Replays und lokale Quellen in den verteilten Git-Stand aufnehmen. Prüfung in frischem Checkout mit neuer DB einplanen. |

Grundlage: [VERIFIED: db.py:16-35,50-66; app.py:269-304; .planning/ROADMAP.md, Phasen 2 und 3]

## Environment Availability

Python, SQLite und pytest wurden im Projektinterpreter ausgeführt. Die Freigabe der Sandbox war nötig, da der Interpreter außerhalb des Projekts liegt. Die vorhandenen Bibliotheken genügen für die geplanten Kern- und HTTP-Tests. Browsergestützte Interaktion separat prüfen; ein HTTP-Client führt das JavaScript nicht aus. Eine nutzbare Online-Modellverbindung wurde für diese Planung nicht geprüft. [VERIFIED: Laufzeitprobe 21.12.2026; tests/conftest.py:69-90]

## Validation Architecture

Die dritte Spalte der Anforderungstabelle bildet alle 16 IDs auf überprüfbare Ergebnisse ab. Für neue pytest-Fälle die folgenden **vorgeschlagenen** Dateinamen in den Plänen verbindlich zuordnen. Alle Befehle ab Projektwurzel in PowerShell ausführen.

| Vorgeschlagene Suite / Kommando | Zuständigkeit |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_evidence.py` | BRIEF-01, BRIEF-03, D-01–04. Foto/Text-PDF/Scan, zwei offene Handlungen, fehlender oder falscher Referenzbrief, nachgelieferter früherer Brief. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_review.py` | BRIEF-02, BRIEF-04, ZUORD-01–04, LERN-01–02, D-05–12. Atomarer Commit, Rollback, wiederholte Übermittlung, abweichender Zweitabschluss, drei unabhängige Lernereignisse. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_consent.py tests/test_db.py` | Einwilligungsmatrix und Migration mit Altbestand, Zweitlauf und leeren Inhaltsfeldern erweitern. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_sources.py tests/test_gold_split.py` | BRIEF-05, MEIL-01, LERN-04. Acht Zitate in den Quellkopien, reale Freigabe manuell; Manifestintegrität und Trennung der Verbraucher technisch prüfen. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_e2e.py` | DEMO-01–02, DATA-05, ZUORD-04. Reale HTTP-Strecke mit gesperrtem externem Netz, leere Temp-DB, zwei Uploads, bewusste Bestätigung, erneuter GET der Übersicht, beide Briefdaten, Fristenexport. Beide Testfälle, zusätzlich fehlendes erstes Schreiben. |

**Welle 0:** Quellkopien und Freigabeprozess, versionierter Test-Split und getrennte Replays, negative Netzwerkprobe mit erlaubtem Loopback, temporäre Datenbank mit Altbestand. Pro Aufgabe zuerst gezielten roten Test protokollieren. Pro Welle und zum Phasenende `.\.venv\Scripts\python.exe -m pytest -q tests`. Zusätzlich echten Browserablauf mit lokaler Offline-App durchführen, insbesondere Fokus, Formularzustand beim Amtswechsel und Klick auf „Bestätigen“. Falls der automatische E2E-Test als reiner HTTP-Client realisiert wird, deckt er diese DOM-Interaktionen nicht ab. [VERIFIED: tests/conftest.py:54-118]

## Security Domain

Für das lokale Webwerkzeug sind Eingabe- und Geschäftsvalidierung, Weboberfläche, Datei-Handling, Autorisierung fachlicher Bezüge und Datenschutz prüfrelevant. ASVS 5.0 benennt hierfür u. a. V2, V3, V5 und V8. Für dieses Produkt serverseitig Länge, Datum, IDs, Zitate, Zielzugehörigkeit und Einwilligung prüfen. Begrenzte Uploads, Escaping und bestehende Guard-Prüfungen auch für neue Routen verwenden. Alle externen Links aus dem kuratierten Bestand beziehen. Ein Modellvorschlag darf keine externen Aktionen auslösen. [CITED: https://github.com/OWASP/ASVS/tree/master/5.0/en]

## Assumptions Log

| Annahme | Risiko | Auflösung |
|---|---|---|
| „Nach Bearbeitung bestätigt“ bedeutet serverseitig beobachtete Bearbeitung mit Rückkehr zum ursprünglichen Wert. [ASSUMED] | Bei anderer fachlicher Semantik wären spätere Quoten falsch benannt. | Vor Festlegung der Ereigniscodes und Testorakel an der Anforderung spiegeln. |

## Open Questions

- RESOLVED (02-03, Planungsentscheidung): Für MEIL-01 ist eine echte fachliche Zweitprüfung nötig. Die Recherche identifiziert Quellenwege, erteilt keine Freigabe. Plan 02-03 verlangt die persönliche Prüfung der konkreten Fassung vor Freigabe.
- RESOLVED (02-06, Planungsentscheidung): Die Zuordnung zum Meilenstein folgt in Phase 3. Plan 02-06 gruppiert diese Karten unter ihrem bestätigten Antrag gesondert, damit die Hierarchie ohne erfundene Zuordnung nutzbar ist.

**Vertrauen:** Hoch für die im Quellcode gelesenen Abläufe und die beiden synthetischen Sollfälle. Mittel für die amtlichen Wege, die beim Erstellen der versionierten Vorlage nochmals gegen die einzelne Zielseite zu prüfen sind. Die Ereignissemantik ist als Annahme kenntlich gemacht.
