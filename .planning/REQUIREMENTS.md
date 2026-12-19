# Anforderungen: Behörden-Lotse

**Festgelegt:** 18.12.2026
**Kernwert:** Ein Brief geht rein, und die Studierende bekommt einen richtigen, mit Quelle belegten nächsten Schritt in ihrem BAföG-Vorgang, von ihr bestätigt; jede Bestätigung macht den Agenten messbar besser.

Grundlage: PROJECT.md, `.planning/research/` (STACK, FEATURES, ARCHITECTURE, PITFALLS), Entscheidungsprotokoll `.planning/feedback/2026-12-18-new-workflow.md`.

## v1-Anforderungen

### Fundament (FUND)

- [ ] **FUND-01**: Der Pilot Wohnsitz-Anmeldung ist entfernt (vorher auf einem eigenen Branch gesichert); die App startet und alle Tests laufen ohne ihn.
- [ ] **FUND-02**: Alle Daten (Briefe, Karten, Vorgänge, Meilensteine, Quellen, Lernereignisse, Korrektur-Gedächtnis) liegen in einer SQLite-Datei; Ergebnis-JSON und JSONL-Schreibpfade der App entfallen (dokumentierte Ausnahme: das Evaluationswerkzeug `sweep.py`/`reflection.py` mit `traces/` und `runs/runs.jsonl`, D-25).
- [ ] **FUND-03**: Das Schema wird über nummerierte Migrationen (`PRAGMA user_version`) angelegt; ein einmaliges Import-Skript übernimmt den vorhandenen Bestand aus `memory.db`.
- [ ] **FUND-04**: Ein Speichervorgang schreibt in genau einer Transaktion; es gibt keinen Zustand, in dem nur ein Teil gespeichert ist (dokumentierte Ausnahme: die Kostenzeile in `usage` bleibt nach einem gescheiterten Speichern stehen, weil die Kosten angefallen sind, D-28).
- [ ] **FUND-05**: Die HTML-Seiten liegen als Vorlagen außerhalb von `app.py` und escapen jeden Brief- und Quelleninhalt automatisch.
- [ ] **FUND-06**: Die Studierende sieht eine deutsche Oberfläche mit drei Reitern: Brief hochladen, Behördenübersicht, Lern-Dashboard.
- [ ] **FUND-07**: Web-App und spätere Zugänge (CLI, MCP) rufen dieselben Funktionen eines gemeinsamen Kerns auf; die Web-Schicht enthält keine Fachlogik.

### Datenschutz und Einwilligung (DATA)

- [ ] **DATA-01**: Lehnt die Studierende die Einwilligung ab, wird nichts gespeichert, weder Korrektur noch Lernereignis (Einwilligungs-Fehler in `correct.py` behoben, mit Test).
- [ ] **DATA-02**: Die Studierende entscheidet getrennt über (a) Senden an den Modellanbieter, (b) Speichern des geschwärzten Texts, (c) Nutzung zum Lernen.
- [ ] **DATA-03**: Gespeichert wird nur geschwärzter Text; Originalfotos und ungeschwärzter Text werden nie gespeichert.
- [ ] **DATA-04**: Die Studierende kann einen Brief löschen; damit verschwinden auch Karte, Lernereignisse und daraus gelernte Beispiele.
- [ ] **DATA-05**: Jede KI-Ausgabe ist als KI-generiert gekennzeichnet, mit Hinweis „bitte Original prüfen“.

### Brief und Zusammenfassung (BRIEF)

- [ ] **BRIEF-01**: Die Studierende kann ein Foto oder PDF eines BAföG-Briefs hochladen und bekommt eine Zusammenfassungskarte mit Absender, Frist(en), geforderter Handlung und Ziel.
- [ ] **BRIEF-02**: Die Studierende kann die Zusammenfassung mit einem Klick bestätigen oder einzelne Felder korrigieren; es gibt keine Vorauswahl.
- [ ] **BRIEF-03**: Neben jedem Vorschlag steht der Beleg aus dem Brieftext (wörtliches Zitat); eine Frist ohne wörtlichen Beleg wird als „keine Frist gefunden“ angezeigt.
- [ ] **BRIEF-04**: Die Studierende kann für jede bestätigte Frist eine Kalenderdatei (.ics) herunterladen, erzeugt aus den bestätigten Werten.
- [ ] **BRIEF-05**: Der Text zum nächsten Schritt verweist auf den amtlichen Weg (Upload-Portal oder BAföG Digital), nie auf E-Mail, und gibt Inhalte wieder, ohne rechtlich zu bewerten.

### Behörde und Ziel (ZUORD)

- [ ] **ZUORD-01**: Die App schlägt die Behörde aus einer festen Berliner Liste vor (kanonischer Name, Aliasse, Zuständigkeit; mindestens BAföG-Amt des studierendenWERKs BERLIN, BVA Köln, Hochschule, „Sonstige“).
- [ ] **ZUORD-02**: Die Studierende kann die Behörde bestätigen, eine andere aus der Liste wählen oder „Nicht in der Liste“ angeben.
- [ ] **ZUORD-03**: Die App schlägt ein vorhandenes Ziel vor oder ein neues („BAföG-Förderung erhalten“); die Studierende bestätigt oder wählt anders.
- [ ] **ZUORD-04**: Die Behördenübersicht zeigt Behörde → Ziel → Meilenstein → Briefkarte, mit Aufgaben und Fristen auf den Karten.

### BAföG-Meilensteine (MEIL)

- [ ] **MEIL-01**: Es gibt eine kuratierte BAföG-Vorlage für Berlin (M1–M8), jeder Schritt mit Quell-URL, Abrufdatum und kurzem Quellenzitat, fachlich von einem Teammitglied geprüft.
- [ ] **MEIL-02**: Die App schlägt für einen neuen Brief einen Meilenstein aus der Vorlage vor (oder „weiß nicht“); die Studierende bestätigt oder wählt anders.
- [ ] **MEIL-03**: Die Studierende kann einen Meilenstein manuell abhaken und das Abhaken rückgängig machen; die App hakt nie selbst ab.
- [ ] **MEIL-04**: Jeder Meilenstein zeigt seinen Quellenstatus (Abrufdatum, freigegeben von, „veraltet“ bei altem Stand).

### Quellenabruf (QUELL)

- [ ] **QUELL-01**: Ein eigenes Skript ruft die Quellen einer Allowlist amtlicher Domains (stw.berlin, bafög.de, gesetze-im-internet.de) ab, HTML und PDF, und speichert Text, Inhaltshash und Abrufdatum.
- [ ] **QUELL-02**: Der Abruf läuft im Intervall (Windows-Aufgabenplanung) und lässt sich im Lern-Dashboard per Knopf „Jetzt prüfen“ starten; während einer Nutzeranfrage wird nie live abgerufen.
- [ ] **QUELL-03**: Der Abruf beachtet robots.txt, nennt sich mit eindeutigem User-Agent, prüft Weiterleitungen gegen die Allowlist und schaltet die TLS-Prüfung nie ab.
- [ ] **QUELL-04**: Jede Quelle hat einen Status (ok, geändert, blockiert, Zertifikatsfehler, kein Text, veraltet); eine blockierte Quelle kann das Team manuell importieren.
- [ ] **QUELL-05**: Eine inhaltliche Änderung (nur Hauptinhalt, ohne Banner und Datumszeilen) wird als „ausstehend“ mit Textvergleich markiert.
- [ ] **QUELL-06**: Das Team kann eine markierte Änderung im Lern-Dashboard übernehmen oder verwerfen; erst eine Übernahme erzeugt eine neue Vorlagenversion.

### Lernen und Messung (LERN)

- [ ] **LERN-01**: Jede Bestätigung oder Korrektur an den vier Prüfpunkten (Zusammenfassung, Behörde, Ziel, Meilenstein) wird mit Einwilligung als Lernereignis gespeichert, mit Typ: unverändert bestätigt, nach Bearbeitung bestätigt, korrigiert.
- [ ] **LERN-02**: Vorschläge werden serverseitig gespeichert; der Browser sendet nur das Endergebnis, damit Lernereignisse nicht verfälscht werden können.
- [ ] **LERN-03**: Das Lern-Dashboard zeigt den Verlauf der Lernereignisse (geschwärzt) und die Zustimmungsrate pro Prüfpunkt.
- [ ] **LERN-04**: Ein beschriftetes Berliner BAföG-Gold-Set (für die Demo 8–12 synthetische Briefe, ehrlich als klein ausgewiesen; Ziel 40–60 Briefe, mindestens 3 pro Brieftyp plus Negativbeispiele) hat einen eingefrorenen Testteil, der festgelegt wird, bevor Lernereignisse ins Gedächtnis fließen.
- [ ] **LERN-05**: Das Dashboard zeigt die Trefferquote beim ersten Versuch pro Prüfpunkt auf dem Testteil, mit Stichprobengröße.
- [ ] **LERN-06**: Eine neue Regelversion wird nur übernommen, wenn sie auf dem Testteil an keinem Prüfpunkt schlechter ist (gleiche Werte reichen nicht als Verbesserung).
- [ ] **LERN-07**: Jeder Lauf protokolliert Regelversion, Modell-ID und Prompt-Hash.

### Demo-Sicherheit (DEMO)

- [ ] **DEMO-01**: Der Demo-Ablauf (hochladen → bestätigen → Behörde → Ziel → Karte in der Übersicht) läuft ohne Netz im Offline-Modus mit gespeicherten Antworten und Quellkopien.
- [ ] **DEMO-02**: Für den Demo-Ablauf gibt es einen automatischen Ende-zu-Ende-Test.

## v2-Anforderungen

Zurückgestellt, nicht in der aktuellen Roadmap.

### Erweiterungen

- **V2-01**: Abgeleitete Fristen aus Bescheid und Vorlage (z. B. Folgeantrag = Bewilligungsende minus 2 Monate)
- **V2-02**: MCP-Tool in Claude Desktop auf denselben Kern und dieselbe Datenbank
- **V2-03**: Erklärungen in weiteren Sprachen (internationale Studierende)
- **V2-04**: Modus für Ältere
- **V2-05**: Beratungsstellen als Korrektor:innen
- **V2-06**: Antwort- und Widerspruchsentwürfe (nur nach Rechtsprüfung)
- **V2-07**: Weitere Lebenslagen und Städte
- **V2-08**: Zugriffsschutz und mehrere Nutzerkonten für einen öffentlichen Betrieb

## Nicht im Umfang

| Funktion | Begründung |
|---------|--------|
| KI hakt Meilensteine ab oder übernimmt Quellenänderungen ohne Bestätigung | Kein Lernsignal; erfundene Schritte oder Fristen kosten Förderungsmonate |
| Freier KI-Plan statt kuratierter Vorlage | Erfundene Fristen; die KI wählt nur aus der Vorlage |
| Förderbetrag berechnen oder Anspruch vorhersagen | Regeln ändern sich jährlich; Verweis auf den amtlichen Rechner |
| Antrag ausfüllen oder BAföG Digital nachbauen | Aufgabe von BAföG Digital; rechtlich heikel |
| Live-Abruf während einer Anfrage | Langsam, fehleranfällig, Last auf Behördenseiten, Demo-Risiko |
| Abruf von `bafoeg-digital.de` oder gesperrten Pfaden | Kontobereich bzw. per robots.txt ausgeschlossen |
| Ganze amtliche Seiten spiegeln | Urheberrecht (§ 44b UrhG); gespeichert werden Fakten, kurzes Zitat, Link, Datum |
| Nebenzweige für Zusatzaufgaben | Nachforderungen sind Aufgaben auf Karten |
| Push-Erinnerungen | Keine Konten und Zustellung; .ics genügt |
| Allgemeiner Brief-Chat | Kann jeder Chat; verwässert den Kern |
| Betrugserkennung | Anderer Problemraum |
| Hartkodierte Beträge und Daten in der Vorlage | Veralten; nur Zitat mit Stand-Datum |

## Traceability (Nachverfolgung)

Welche Phase welche Anforderung abdeckt. Spaltenköpfe und Statuswörter bleiben englisch, damit die GSD-Werkzeuge die Tabelle lesen und fortschreiben können (Pending = offen, In Progress = in Arbeit, Complete = erledigt).

| Requirement | Phase | Status |
|-------------|-------|--------|
| FUND-01 | Phase 1 | Gaps Found |
| FUND-02 | Phase 1 | Gaps Found |
| FUND-03 | Phase 1 | Gaps Found |
| FUND-04 | Phase 1 | Gaps Found |
| FUND-05 | Phase 1 | Gaps Found |
| FUND-06 | Phase 1 | Gaps Found |
| FUND-07 | Phase 1 | Gaps Found |
| DATA-01 | Phase 1 | Gaps Found |
| DATA-02 | Phase 1 | Gaps Found |
| DATA-03 | Phase 1 | Gaps Found |
| BRIEF-01 | Phase 2 | Pending |
| BRIEF-02 | Phase 2 | Pending |
| BRIEF-03 | Phase 2 | Pending |
| BRIEF-04 | Phase 2 | Pending |
| BRIEF-05 | Phase 2 | Pending |
| ZUORD-01 | Phase 2 | Pending |
| ZUORD-02 | Phase 2 | Pending |
| ZUORD-03 | Phase 2 | Pending |
| ZUORD-04 | Phase 2 | Pending |
| MEIL-01 | Phase 2 | Pending |
| DATA-05 | Phase 2 | Pending |
| LERN-01 | Phase 2 | Pending |
| LERN-02 | Phase 2 | Pending |
| LERN-04 | Phase 2 | Pending |
| DEMO-01 | Phase 2 | Pending |
| DEMO-02 | Phase 2 | Pending |
| QUELL-01 | Phase 3 | Pending |
| QUELL-02 | Phase 3 | Pending |
| QUELL-03 | Phase 3 | Pending |
| QUELL-04 | Phase 3 | Pending |
| QUELL-05 | Phase 3 | Pending |
| QUELL-06 | Phase 3 | Pending |
| MEIL-02 | Phase 3 | Pending |
| MEIL-03 | Phase 3 | Pending |
| MEIL-04 | Phase 3 | Pending |
| LERN-03 | Phase 4 | Pending |
| LERN-05 | Phase 4 | Pending |
| LERN-06 | Phase 4 | Pending |
| LERN-07 | Phase 4 | Pending |
| DATA-04 | Phase 4 | Pending |

**Abdeckung:**
- v1-Anforderungen: 40 insgesamt (7 FUND, 5 DATA, 5 BRIEF, 4 ZUORD, 4 MEIL, 6 QUELL, 7 LERN, 2 DEMO)
- Phasen zugeordnet: 40 (Phase 1: 10, Phase 2: 16, Phase 3: 9, Phase 4: 5)
- Nicht zugeordnet: 0 ✓

Hinweis: Die frühere Angabe „41 insgesamt“ war ein Zählfehler; die Datei enthält 40 Anforderungen.

---
*Anforderungen festgelegt: 18.12.2026*
*Zuletzt aktualisiert: 18.12.2026 nach der Roadmap-Erstellung (Nachverfolgung gefüllt, Zählung auf 40 korrigiert)*
