# Behörden-Lotse (Repo: Behoerden-Lotse)

## Was das ist

Behörden-Lotse ist eine deutschsprachige Web-App für Studierende in Berlin. Heute erklärt sie einzelne Briefe, liest Absender, Aufgabe und Frist aus und bietet für gespeicherte Briefe eine Übersicht und einen Kalenderexport. Studierende entscheiden pro Brief über Senden, Speichern und Lernen. Mit Lernfreigabe können sie Felder korrigieren, damit ähnliche Briefe von diesen Beispielen profitieren können.

## Kernwert

**Unser Produktziel:** Auch beim zweiten oder dritten Schreiben kann die Studentin beantworten: „Was ist in meinem Antrag noch offen, bis wann und welcher Brief belegt das?“ Ein frei nutzbarer Claude-Chat kann Briefe ebenfalls erklären und vergleichen. Unsere USP-Hypothese ist, dass eine bestätigte, dauerhaft auffindbare Vorgangsübersicht den Aufwand und die Fehler beim Nachverfolgen senkt.

**Geplanter Ablauf:** Die App schlägt Behörde, Ziel und Zuordnung zum bestehenden Vorgang vor. Die Studentin prüft oder korrigiert sie. Jede offene Aufgabe und Frist verweist auf den auslösenden Brief und die passende Textstelle. Allgemeine Hinweise zum nächsten Schritt verweisen auf eine kuratierte amtliche Quelle. Bestätigt die Studentin „abgeschickt“, bleibt die Antwort des Amts offen. Erst ein entsprechendes Folgeschreiben belegt, was das Amt akzeptiert hat.

**Maßstab für die Planung:** Bei jeder neuen Funktion benennen wir, welche der drei Fragen sie leichter beantwortet und wie wir das prüfen. Verbesserte Genauigkeit oder Zeitersparnis berichten wir erst nach einem Vergleich.

**Abschlusstest auf GitHub:** Unsere zwei Kolleginnen holen denselben gekennzeichneten Projektstand von GitHub und starten die App lokal. Jede bearbeitet zwei vergleichbare Fälle mit erfundenen Briefen, einmal in der App und einmal im Claude-Chat mit freien Rückfragen. Die Reihenfolge ist gegensätzlich. In jedem Fall fordert das Amt zwei Nachweise und bestätigt später nur einen. Wir vergleichen zuerst offene Aufgabe, Frist und Belegstelle mit der vorbereiteten Musterlösung, danach Bearbeitungszeit und nötige Rückfragen. Die Ergebnisse sind zwei interne Beobachtungen. Ein ausbleibender Vorteil wird ebenfalls dokumentiert.

## Anforderungen

### Bestätigt (vorhanden)

<!-- Aus der bestehenden Codebasis abgeleitet (.planning/codebase/). -->

- ✓ Fotos und PDFs von Briefen lesen (Text-PDFs direkt, Scans über das Bildmodell) — vorhanden (`ocr.py`)
- ✓ Persönliche Daten (Namen, IBAN, Adressen, Telefon, Steuer-ID) vor Extraktion und Speicherung schwärzen — vorhanden (`privacy.py`), mit bekannten Lücken
- ✓ Absender, Frist und Pflicht mit Sicherheitswert pro Feld extrahieren — vorhanden (`extractor.py`)
- ✓ Erklärung in einfacher Sprache auf Deutsch oder Englisch, als KI-generiert gekennzeichnet — vorhanden (`explainer.py`)
- ✓ Kalenderdatei (.ics) für jede erkannte Frist — vorhanden (`ics.py`)
- ✓ Korrektur-Gedächtnis mit Abruf ähnlicher Beispiele — vorhanden (`memory.py`, `correct.py`)
- ✓ Bewertungskreislauf: Gold-Set, Bewertung, Regelvorschläge nur nach Gold-Set-Test, versionierte Harnesses, Dashboard — vorhanden (`sweep.py`, `grader.py`, `reflection.py`, `harness.py`, `viewer.py`)
- ✓ Token- und Kostenprotokoll pro Anfrage — vorhanden (`pipeline.py`, `llm.py`)
- ✓ Offline-Testsuite (15 Tests) mit Fake-Modell — vorhanden (`tests/`)

### Aktiv

<!-- Umfang v1. Hypothesen, bis sie ausgeliefert sind. -->

- [ ] Deutsche Web-App mit drei Reitern: Brief hochladen, Behördenübersicht, Lern-Dashboard
- [ ] Zusammenfassungskarte mit Absender, Frist, Pflicht und Ziel; die Studierende bestätigt oder korrigiert
- [ ] Behördenzuordnung aus einer festen Berliner Behördenliste (kanonischer Name, Aliasse, Zuständigkeit) mit „Nicht in der Liste“
- [ ] Zielzuordnung: bestehendes Ziel oder neues Ziel vorschlagen; die Studierende bestätigt
- [ ] Hierarchie der Behördenübersicht: Behörde → Ziel → Meilenstein → Briefkarte (Aufgaben und Fristen auf den Karten)
- [ ] BAföG-Meilensteinvorlage (Berlin) aus amtlichen Quellen, jeder Schritt mit URL und Abrufdatum
- [ ] KI schlägt den Meilenstein für einen neuen Brief vor; die Studierende bestätigt; manuelles Abhaken mit Rückgängig
- [ ] Automatischer Quellenabruf im Intervall (täglich/wöchentlich) von einer Liste amtlicher Domains, inklusive PDFs; Änderungen werden markiert
- [ ] Das Team übernimmt oder verwirft markierte Quellenänderungen im Lern-Dashboard, bevor sich die Vorlage ändert
- [ ] Jede Bestätigung und Korrektur wird als Lernereignis gespeichert, nur mit Einwilligung
- [ ] Lern-Dashboard: Verlauf der Lernereignisse, Trefferquote beim ersten Versuch pro Prüfpunkt (Zusammenfassung, Behörde, Ziel, Meilenstein), Quellenstatus
- [ ] Vergleich von Regelversionen auf einem beschrifteten Berliner BAföG-Gold-Set mit zurückgehaltenem Testteil
- [ ] Eine SQLite-Datenbank für Vorgänge, Meilensteine, Quellen und Lernereignisse
- [ ] Gemeinsamer Python-Kern, den ein späterer MCP-Server ohne doppelte Logik aufrufen kann
- [ ] Einwilligungs-Fehler beheben und Korrekturen konsistent speichern
- [ ] Pilot Wohnsitz-Anmeldung entfernen

### Nicht im Umfang

- Andere Städte als Berlin — Fokus; Quellen und Gold-Set bleiben prüfbar
- Andere Lebenslagen als BAföG in v1 — Fokus; eine Zielart richtig gut
- KI hakt Meilensteine ab oder übernimmt Quellenänderungen ohne Bestätigung — kein Lernsignal, und erfundene Schritte oder Fristen haben echte Folgen
- Nebenzweige für Zusatzaufgaben — eine Nachforderung (z. B. Unterlagen nachreichen) ist eine Aufgabe auf einer Karte im selben Meilenstein
- Modus für Ältere (Review I) — nicht Teil des neuen Ablaufs; in v2 neu prüfen
- Beratungsstellen als Korrektor:innen — v2
- Antwort- und Widerspruchsentwürfe — v2
- Öffentlicher Betrieb, mehrere Nutzerkonten — lokale Einzelplatz-Demo, bis Zugriffsschutz und Aufbewahrungsregeln stehen
- MCP-Tool in Claude Desktop / Connector in claude.ai — nach dem v1-Ausschnitt; v1 hält nur den Kern MCP-fähig
- Live-Abruf während einer Anfrage — langsam und fehleranfällig; geprüft wird gegen die gespeicherte Kopie

## Kontext

- Capstone-Projekt (USW Capstone, HTW Berlin) mit drei Teammitgliedern. Zwei Teammitglieder stehen als Testerinnen zur Verfügung. Sie können BAföG-Beispiele durchspielen und rückmelden, ob Aufgabe, Frist und nächster Schritt verständlich sind.
- Project Review I war am 15.12.2026; die Fortschrittspräsentation ist am **05.01.2027** und wird bewertet nach Problem/Idee, erreichten Zielen, Belegen, Entscheidungen, Änderungen/Grenzen und nachprüfbaren nächsten Schritten.
- Die Codebasis begann als BriefBuddy (Einzelbrief verstehen, mit selbstverbessernder Extraktion). Ein nicht eingecheckter Pilot zur Wohnsitz-Anmeldung (`services.py`, `mcp_server.py`) hat gezeigt, dass Web-App und MCP-Server dieselbe Funktion nutzen können; er wird entfernt.
- Aktuelle Belege: 12 erfundene Briefe von sechs Behörden; Baseline v0 bei rund 92 % richtigen Feldern mit Gedächtnis gegenüber 75 % ohne; 100 % Fristen erkannt; rund 0,03 Cent pro Brief.
- Bekannte Probleme (`.planning/codebase/CONCERNS.md`): Einwilligungs-Fehler in `correct.py`; Dreifach-Speicherung (SQLite, JSONL, JSON) kann auseinanderlaufen; Schwärzung übersieht freistehende Namen und passiert erst nach der Bilderkennung; Server bearbeitet nur eine Anfrage gleichzeitig; keine Trennung nach Nutzer:innen.
- Entscheidungsprotokoll: `.planning/feedback/2026-12-18-new-workflow.md`. Präsentationsentwurf: https://claude.ai/artifact/3qkk38N82kDazetKy2BLdE
- Gemeinsames Gedächtnis für Codex: `~/.codex/shared-memory/BriefBuddy.md` spiegelt den GSD-Stand.

## Entwicklungsweise: GSD × Superpowers

Das Projekt wird mit zwei Werkzeugen für Claude Code gebaut. **GSD** ist der Orchestrator, **Superpowers** die Arbeitsweise des programmierenden Agenten.

- **GSD (Get Shit Done)** plant und steuert. Es führt Roadmap, Phasen und Stand in `.planning/`. Es klärt eine Phase (`/gsd-discuss-phase`), schreibt und prüft die Pläne (`/gsd-plan-phase`), teilt sie in Wellen und startet für jeden Plan einen eigenen Executor-Agenten (`/gsd-execute-phase`). Am Ende prüft ein Verifier das Phasenziel gegen den Code.
- **Superpowers** ist eine Sammlung von Skills dafür, *wie* eine einzelne Aufgabe sauber programmiert wird: `test-driven-development` (zuerst ein fehlschlagender Test, dann der Code, dann aufräumen), `systematic-debugging` (erst die Ursache, dann die Änderung), `verification-before-completion` („fertig“ nur mit frisch ausgeführtem Prüfkommando) und `receiving-code-review`.

**Zusammenspiel:** GSD entscheidet, *was* in welcher Reihenfolge gebaut wird. Superpowers legt fest, *wie* der Agent dabei programmiert. Die beiden rufen sich nicht direkt auf, sondern sind über drei Stellen verbunden:

1. `.planning/config.json` → `agent_skills`: Jeder GSD-Agent lädt beim Start seine Superpowers-Skills. Der Executor, der den Code schreibt, lädt TDD, Debugging und Verifikation. Planer und Planprüfer laden TDD, damit jede Aufgabe mit einem fehlschlagenden Test beginnt. Verifier, Debugger und Code-Fixer bekommen die zu ihrer Rolle passenden Skills.
2. **PLAN.md**: Der GSD-Planer schreibt die Aufgaben testgetrieben, und jedes Prüfkommando nennt, wann es fehlschlägt (`<fails_when>`). Daran arbeitet der Executor nach dem TDD-Skill entlang.
3. **SUMMARY.md / VERIFICATION.md**: Die Belege aus `verification-before-completion` (Kommando plus Ausgabe, roter Lauf vor grünem) landen in der SUMMARY. Der GSD-Verifier prüft die Phase dagegen.

TDD liegt allein bei Superpowers: Der eigene TDD-Modus von GSD (`workflow.tdd_mode`) bleibt aus, damit nichts doppelt läuft. Superpowers-Skills, die GSD-Schritte ersetzen würden (brainstorming, writing-plans, executing-plans, subagent-driven-development), werden nicht separat gestartet. Die verbindlichen Regeln stehen in `.claude/CLAUDE.md`.

## Rahmenbedingungen

- **Zeitplan**: Vorführbarer dünner Ausschnitt bis 05.01.2027 (hochladen → bestätigen → Behörde → Ziel → Karte in der Übersicht; Meilensteine nur angezeigt) — die Fortschrittspräsentation wird bewertet
- **Technik**: Python, HTTP-Server der Standardbibliothek, SQLite, Anthropic SDK; kein neues Framework — Architektur einfach halten und auf vorhandenen Modulen aufbauen
- **Umfang**: Nur Berlin, nur BAföG — Quellen und Testset müssen für ein kleines Team prüfbar sein
- **Sprache**: Oberfläche und Dokumentation auf Deutsch (Code, Dateinamen und Fachbegriffe englisch)
- **Datenschutz**: Nur geschwärzten Text speichern und nur mit Einwilligung; Originalfotos werden nie gespeichert
- **Quellen**: Abruf nur von einer Liste amtlicher Domains, selten, unter Beachtung von robots.txt und Nutzungsbedingungen
- **Budget**: Modellkosten bleiben klein (wöchentliche Kostenwarnung existiert bereits)

## Wichtige Entscheidungen

| Entscheidung | Begründung | Ergebnis |
|----------|-----------|---------|
| Eigene Web-App mit direkter Claude-API-Anbindung | Das Team hat sich für einen einzigen Zugang entschieden, um Umsetzung und Betrieb einfach zu halten. | Beschlossen, 20.12.2026 |
| Höchstens 10 € API-Kosten pro Kalendermonat für das gesamte Projekt | App, Tests mit echtem Modell und Auswertungen teilen sich das Budget. Die Entwicklungstests laufen offline. | Laut Nutzerin beträgt das Monatslimit der Organisation BriefBuddy 10 USD. Der Euro-Endbetrag hängt von Wechselkurs und möglichen Zusatzkosten ab. |
| Nur Berlin, nur BAföG | Wenige zuständige Stellen, prüfbare Quellen, machbares Gold-Set | — Offen |
| Die Arbeit automatisieren, nicht die Entscheidung: KI schlägt vor, Studierende bestätigt | Bestätigungen sind Lernsignal und Sicherheitsnetz | — Offen |
| Meilensteine aus kuratierter, belegter Vorlage, kein freier KI-Plan | Erfundene Fristen haben echte Folgen | — Offen |
| Quellenabruf im Intervall plus gespeicherte Kopien; Team übernimmt Änderungen im Lern-Dashboard | Automatisch und aktuell, ohne ungeprüfte Änderungen und ohne Demo-Risiko | — Offen |
| Keine Nebenzweige | Einfachere Hierarchie; Nachforderungen sind Aufgaben auf Karten | — Offen |
| Eine SQLite-Datenbank; HTML raus aus `app.py` | Heute liegen Daten verteilt in JSON, JSONL und SQLite | — Offen |
| Pilot Wohnsitz-Anmeldung gestrichen | Zwei Produkte gleichzeitig waren zu viel | — Offen |
| Dünner Ausschnitt Ende-zu-Ende für die Demo am 05.01. | Die Jury sieht die neue Richtung laufen | — Offen |
| Alles auf Deutsch, auch die Planungsdokumente | Wunsch des Teams (18.12.2026) | — Offen |
| GSD läuft in Claude Code; Fragen im Stil von Superpowers-Brainstorming; Codex liest das gemeinsame Gedächtnis | Eine Planungsquelle über alle Werkzeuge | — Offen |

## Weiterentwicklung

Dieses Dokument wird an Phasenübergängen und Meilensteingrenzen aktualisiert.

**Nach jedem Phasenübergang** (über `/gsd-transition`):
1. Anforderungen ungültig? → Nach „Nicht im Umfang“ mit Begründung
2. Anforderungen bestätigt? → Nach „Bestätigt“ mit Phasenverweis
3. Neue Anforderungen? → Unter „Aktiv“ ergänzen
4. Entscheidungen festhalten? → Unter „Wichtige Entscheidungen“ ergänzen
5. „Was das ist“ noch zutreffend? → Bei Abweichung aktualisieren

**Nach jedem Meilenstein** (über `/gsd-complete-milestone`):
1. Alle Abschnitte prüfen
2. Kernwert prüfen — noch die richtige Priorität?
3. „Nicht im Umfang“ prüfen — Begründungen noch gültig?
4. Kontext mit aktuellem Stand ergänzen

---
*Zuletzt aktualisiert: 18.12.2026 nach der Initialisierung (auf Deutsch übersetzt)*
