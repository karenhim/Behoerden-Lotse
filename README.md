# Behörden-Lotse

Der Behörden-Lotse hilft Studierenden in Berlin, Briefe zum BAföG zu verstehen. Man lädt ein
Foto, ein PDF oder eine Textdatei hoch. Der Lotse schwärzt persönliche Daten und liest daraus
drei Angaben:

| Angabe | Beispiel |
|---|---|
| Absender | Finanzamt Berlin-Mitte |
| Frist | 2027-01-15 (dazu ein Kalendereintrag als `.ics`-Datei) |
| Zu tun | Fehlende Belege für die Steuererklärung 2025 einreichen |

Dazu kommt eine kurze Erklärung in einfachem Deutsch oder Englisch, die als KI-Text
gekennzeichnet ist. Die KI schlägt vor, die Studierenden bestätigen oder korrigieren. Es wird
kein Modell trainiert: Der Lotse nutzt Claude (ein gehostetes Sprachmodell) und verbessert die
Antworten im Kontext, mit den drei ähnlichsten früheren Korrekturen und mit Regeln, die nur
bleiben, wenn sie den Testwert messbar verbessern.

Der Code liegt im Repository `Behoerden-Lotse`. Der lokale Ordner kann noch `BriefBuddy` heißen.

---

## Schnellstart

Die Befehle gelten für die Windows-Eingabeaufforderung. Auf macOS und Linux heißt der
Interpreter `.venv/bin/python`.

### 1. Einrichten (einmalig)

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
```

Die Tests laufen offline mit einem Modell-Ersatz und brauchen keinen API-Schlüssel.

### 2. API-Schlüssel (jede Person braucht einen eigenen)

Der Schlüssel kommt aus der Umgebungsvariable `ANTHROPIC_API_KEY`. Er steht nie in
`config.yaml`, im Code oder in git. Einen Schlüssel erstellt man unter console.anthropic.com
im Bereich API Keys. Unter Windows setzt man ihn einmal:

```
setx ANTHROPIC_API_KEY "<dein Schlüssel>"
```

Danach das Terminal schließen und ein neues öffnen, denn bereits laufende Programme behalten
den alten Wert. Auf macOS und Linux trägt man `export ANTHROPIC_API_KEY=...` in `~/.zshrc`
oder `~/.bashrc` ein. Den Schlüssel nie in Chats, Code oder git einfügen. Die Datei
`config.yaml` ist optional: Man kopiert `config.example.yaml` und ändert nur die Einstellungen
(zum Beispiel `weekly_budget_eur`), die man braucht. Sie ist von git ausgenommen.

### 3. App starten

```
.venv\Scripts\python.exe app.py
```

Die App läuft unter http://127.0.0.1:8000 und öffnet den Browser. Der Server bindet nur an
`127.0.0.1`, ist also nur auf dem eigenen Rechner erreichbar.

Optionen: `--port`, `--no-open` (Browser nicht öffnen), `--db` (andere Datenbankdatei) und
`--offline`.

### 4. Offline-Durchlauf mit den Demobriefen

```
.venv\Scripts\python.exe app.py --offline --db data\demo.db
```

Der Offline-Start braucht weder einen API-Schlüssel noch eine Verbindung nach außen. Er nutzt
dieselben Wege wie die Online-App (Hochladen, Prüfen, Bestätigen, Übersicht, Kalender), ersetzt
aber das Modell durch gespeicherte Antworten. Diese Antworten liegen in
`demo/bafoeg/responses.json`, die vier erfundenen Briefe in `demo/bafoeg/briefe/`:

| Fall | Erster Brief | Zweiter Brief |
|---|---|---|
| 1 | `fall-1-brief-1.txt` | `fall-1-brief-2.txt` |
| 2 | `fall-2-brief-1.txt` | `fall-2-brief-2.txt` |

Eingabepfade: unter „Beispielbrief“ auf der Startseite stehen genau diese vier Dateien. Dieselben
Dateien lassen sich auch über „Datei wählen“ hochladen. Die Antwort wird nach dem vollständigen
Brieftext gewählt, nicht nach dem Briefanfang. Jeder andere Brief, auch ein Demobrief mit einer
Änderung, bekommt die Meldung, dass es offline keine gespeicherte Antwort gibt. Es gibt keinen
Rückgriff auf das echte Modell.

Beobachtbare Schritte für einen Durchlauf:

1. Einwilligungen „Senden“, „Speichern“ und „Lernen“ ankreuzen, den ersten Brief eines Falls
   wählen, „Brief prüfen“.
2. Die Ansicht „Prüfung vor dem Bestätigen“ lesen: Zusammenfassung, Behörde und Antrag. Mit
   „Ändern“ lässt sich jeder Bereich bearbeiten. Geänderte Werte tragen „Von dir geändert“, der
   ursprüngliche KI-Vorschlag bleibt aufklappbar.
3. „Zusammenfassung und Zuordnung bestätigen“ klicken. Erst danach gibt es eine Karte.
4. Den zweiten Brief desselben Falls hochladen und im Antragsbereich den vorhandenen Antrag
   wählen. Wieder bestätigen.
5. Unter „Behördenübersicht“ erscheinen die offene Aufgabe mit Frist, die beiden datierten
   Belegstellen, der erledigte Nachweis und der Kalenderlink. Wer nur den zweiten Brief hochlädt,
   findet dort „Keine Frist gefunden“ und den Link zum Nachreichen des ersten Briefs.
6. Das Programm beenden und mit derselben `--db` neu starten. Karten, Belege und Kalender
   stehen wieder da.

Die Fragen und die Musterlösung für die Testerinnen stehen getrennt in `testfaelle/bafoeg/`. Sie
gehören nicht zur App und werden von ihr nie gelesen. Die Replays belegen einen reproduzierbaren
Ablauf. Die Trefferqualität eines echten Modells messen sie nicht.

---

## Die drei Reiter

| Reiter | Adresse | Inhalt |
|---|---|---|
| Brief hochladen | `/` | Einwilligung, Brief wählen, Ergebnis mit Korrekturformular |
| Behördenübersicht | `/uebersicht` | Tabelle der gespeicherten Briefe |
| Lern-Dashboard | `/lernen` | Einwilligungen, Korrekturen, Baseline v0 |

**Brief hochladen.** Oben stehen die drei Einwilligungen (siehe unten). Den Brief gibt man
über „Foto aufnehmen“ (Kamera am Handy), „Datei wählen“ (Bild oder PDF) oder über einen
Beispielbrief ein. „Erklärung in“ wählt Einfaches Deutsch oder Englisch, „Brief prüfen“ startet
die Analyse. Das Ergebnis zeigt Absender, Frist, Zu tun, Brieftyp und die Erklärung mit dem
KI-Hinweis. Ist der Brief gespeichert und hat er eine Frist, gibt es einen Link „Frist in den
Kalender (.ics)“. Unter „Was die KI gesehen hat“ steht der geschwärzte Text. Mit der
Einwilligung zum Lernen erscheint „Stimmt etwas nicht? Korrigiere es.“: Man wählt das Feld
(Absender, Frist, Zu tun), trägt den richtigen Wert ein und speichert die Korrektur.

**Behördenübersicht.** Eine Tabelle mit Datum, Absender, Brieftyp, Frist, Zu tun und der
Angabe, ob korrigiert wurde. Sie zeigt nur gespeicherte Briefe. Die Ordnung nach Behörde und
Vorgang kommt in einer späteren Phase.

**Lern-Dashboard.** Es zeigt, wie viele Briefe mit welcher Einwilligung verarbeitet wurden,
die eigenen Korrekturen (vorher und nachher), die Korrekturquote bei Briefen mit Einwilligung
zum Lernen und die Zahl der importierten Altbestands-Korrekturen. Darunter steht „Baseline v0“,
die bisherige Auswertung mit erfundenen Briefen, eingebettet aus `dashboard/index.html`. Gibt
es diese Datei noch nicht, nennt die Seite die Befehle `python sweep.py` und danach
`python viewer.py`. Die Baseline wird in Phase 4 durch BAföG-Zahlen ersetzt.

---

## Einwilligung

Beim Hochladen gibt es drei getrennte Entscheidungen. Alle sind zu Beginn **aus**.

1. **Senden:** Der Brief geht zur Analyse an den KI-Anbieter. Ohne Senden findet keine Analyse
   statt, der Lotse liest den Brief dann nicht.
2. **Speichern:** Der geschwärzte Text und das Ergebnis werden gespeichert, für Übersicht und
   Kalender. Ohne Speichern wird das Ergebnis nur angezeigt.
3. **Lernen:** Korrekturen dürfen als Beispiele für spätere Briefe dienen. Das geht nur
   zusammen mit Speichern, das Feld ist sonst gesperrt.

Gespeichert wird ausschließlich geschwärzter Text, nie das Foto oder die Originaldatei. Die
Einwilligung wird pro Brief festgehalten.

---

## Daten

Alle Daten liegen in **einer Datei**, `data/lotse.db` (SQLite). Das Schema entsteht aus den
nummerierten Migrationen in `migrations/`. Der Ordner `data/` ist von git ausgenommen.

Das **Kostenprotokoll** steht in derselben Datei, in der Tabelle `usage`: Für jeden
Modellaufruf werden Tokens und Kosten festgehalten. Die Kosten der letzten sieben Tage
vergleicht `python analysis.py` mit `weekly_budget_eur` und warnt bei Überschreitung.

### Import des Altbestands (einmalig)

Frühere Korrekturen liegen noch in `data/memory.db`. Der einmalige Import übernimmt sie nach
`data/lotse.db`. Zuerst nur zählen:

```
.venv\Scripts\python.exe import_memory.py --dry-run
.venv\Scripts\python.exe import_memory.py
```

Mit `--source` und `--target` lassen sich andere Dateien angeben. Die Korrekturen werden als
Altbestand markiert, bleiben Beispiele im Korrektur-Gedächtnis und erscheinen nicht in der
Behördenübersicht. Ein zweiter Lauf ändert nichts. Die alte Datei wird nur gelesen.

---

## Kommandozeile

Dieselben Funktionen ohne Weboberfläche:

```
.venv\Scripts\python.exe pipeline.py gold\samples\finanzamt_01.txt --send --store
.venv\Scripts\python.exe correct.py <brief_id> --field deadline --value 2027-01-15
```

`pipeline.py` liest nichts, solange `--send` fehlt. `--store` speichert die geschwärzte
Auswertung, `--learn` erlaubt zusätzlich das Lernen aus Korrekturen (nur mit `--store`).
`correct.py` ändert eines der Felder `sender`, `deadline` oder `action` eines gespeicherten
Briefs. Mit `--value none` hat der Brief keine Frist. Es gilt die Einwilligung vom Hochladen.

---

## Architektur

- `core.py` ist der gemeinsame Kern und die einzige Stelle mit Schreibtransaktionen auf der
  Datenbank. Jede Funktion des Lotsen liegt hier.
- `app.py` enthält nur die Routen des lokalen Webservers (Standardbibliothek) und ruft den
  Kern auf.
- `web/templates` enthält die Seiten (jinja2), `web/static` Stile, Skript und Schriften.
- Der Ablauf eines Briefs: `ocr.py` (Datei zu Text) → `privacy.py` (Schwärzen mit regulären
  Ausdrücken) → `extractor.py` (Absender, Frist, Zu tun) → `explainer.py` (Erklärung) →
  Ergebniskarte. `memory.py` liefert die ähnlichsten früheren Korrekturen, `llm.py` kapselt
  den Anthropic-Client und schreibt das Kostenprotokoll.

Welches Modell wo läuft, steht in `config.example.yaml`.

---

## Tests

```
.venv\Scripts\python.exe -m pytest -q
```

Die Tests laufen offline mit einem Modell-Ersatz. Sie prüfen unter anderem Kern, Datenbank,
Einwilligung, Weboberfläche, Import, Kostenprotokoll und die deutsche Baseline-Seite.

`tests/test_bafoeg_e2e.py` startet die App wie `app.py --offline` (einmal auch als eigenen Prozess
und in einem frischen Clone), sperrt jede Verbindung außer Loopback und spielt beide Briefpaare
über echte HTTP-Anfragen durch. Es ersetzt keinen Durchlauf im Browser: Fokus, Sperren der
Bereiche und Klicks prüft nur ein Mensch (siehe die Phasen-Abnahme).

---

## Bewertung (Baseline v0)

Das Goldset `gold/letters.jsonl` hat 12 erfundene Briefe mit bekannten richtigen Antworten.
`python sweep.py` lässt den Lotsen alle Briefe lesen und bewertet jedes Feld. `python viewer.py`
schreibt daraus `dashboard/index.html` und öffnet sie (`--no-open` öffnet nichts). Dieselbe
Seite erscheint im Lern-Dashboard unter Baseline v0.

```
.venv\Scripts\python.exe sweep.py --note "baseline v0"
.venv\Scripts\python.exe sweep.py --no-memory --note "v0 Gedächtnis aus"
.venv\Scripts\python.exe analysis.py
.venv\Scripts\python.exe viewer.py
```

Mit und ohne `--no-memory` entsteht der Lerngewinn: gleicher Brief, gleiche Eingabe, einmal
mit und einmal ohne Gedächtnis. Beim Prüfen eines Briefs bleiben dessen eigene Korrekturen
unsichtbar. Bei 12 Briefen entspricht ein Brief etwa 8 Prozentpunkten, kleine Unterschiede
sind deshalb nur ein Hinweis.

Das Evaluationswerkzeug schreibt seine Gold-Set-Läufe weiter als JSONL nach `runs/` und
`traces/`; das ist eine bewusste Ausnahme, denn die App selbst legt Briefe, Korrekturen und
Kosten nur in `data/lotse.db` ab und erzeugt keine JSONL- oder Ergebnisdateien.

---

## Datenschutz und KI-Verordnung

- **Schwärzen zuerst.** `privacy.mask()` läuft direkt nach dem Lesen der Datei, vor Speichern
  und Suche nach ähnlichen Korrekturen. Es schwärzt Namen nach Herr und Frau, Anschriftenblock,
  Straßen, Postleitzahlen, IBAN, Steuernummern und Kennzeichen, Aktenzeichen, E-Mail,
  Telefonnummern und Geburtsdaten. Es arbeitet mit regulären Ausdrücken und erkennt einen
  einzelnen Namen auf einer eigenen Zeile nicht.
- **Originale werden nie gespeichert.** Die App schreibt den Upload in eine temporäre Datei,
  verarbeitet ihn und löscht sie sofort. Gespeichert wird nur der geschwärzte Text mit dem
  Ergebnis, und nur mit Einwilligung.
- **Einwilligung.** Gesendet, gespeichert und gelernt wird nur nach getrennter, ausdrücklicher
  Zustimmung. Ohne Zustimmung zum Lernen wird eine Korrektur nicht abgelegt.
- **Transparenz (Art. 50 KI-Verordnung).** Jede Erklärung trägt den Hinweis, dass sie
  KI-erzeugt ist und keine Rechtsberatung ersetzt.
- **Daten verlassen den Rechner.** Brieftext und Bild gehen an die Anthropic-API. Vor einem
  Einsatz mit echten Nutzenden die Auftragsverarbeitung und die EU-Verarbeitung prüfen und die
  Entscheidung festhalten.
- Alles unter `data/` ist von git ausgenommen.

---

## Pilot Wohnsitz-Anmeldung

Ein früher Versuch, den Lotsen als MCP-Server an Claude anzubinden (Anmeldung der Wohnung
nach einem Umzug), liegt auf dem Branch `pilot/residence`. Er ist aus `main` entfernt. Die
Erkenntnisse stehen in `.planning/research/MCP.md`.

---

## Bekannte Grenzen

- Die Modellausgabe schwankt von Lauf zu Lauf. Bei 12 Briefen ist ein einzelner Brief etwa 8
  Prozentpunkte je Feld, kleine Änderungen sind deshalb Rauschen.
- Der Richter für das Feld „Zu tun“ ist selbst ein Modell. Die Begründungen stehen in
  `traces/*.jsonl` und sollten stichprobenweise gelesen werden.
- Relative Fristen, die vom Zustelltag abhängen („ein Monat nach Bekanntgabe“), sind
  mehrdeutig.
- Die Baseline v0 beruht auf erfundenen Briefen und allgemeinen Behörden. Echte BAföG-Zahlen
  kommen in Phase 4.
- Die Behördenübersicht ordnet noch nicht nach Behörde und Vorgang.

---

## Entwicklungsweise: GSD × Superpowers

Das Projekt wird mit zwei Werkzeugen für Claude Code gebaut. **GSD** ist der Orchestrator,
**Superpowers** die Arbeitsweise des programmierenden Agenten.

- **GSD** plant und steuert. Es führt Roadmap, Phasen und Stand in `.planning/`, klärt eine
  Phase (`/gsd-discuss-phase`), schreibt und prüft die Pläne (`/gsd-plan-phase`), teilt sie in
  Wellen und startet für jeden Plan einen eigenen Executor-Agenten (`/gsd-execute-phase`). Am
  Ende prüft ein Verifier das Phasenziel gegen den Code.
- **Superpowers** legt fest, wie eine einzelne Aufgabe sauber programmiert wird:
  `test-driven-development` (zuerst ein fehlschlagender Test, dann der Code, dann
  aufräumen), `systematic-debugging` (erst die Ursache, dann die Änderung),
  `verification-before-completion` („fertig“ nur mit frisch ausgeführtem Prüfkommando) und
  `receiving-code-review`.

GSD entscheidet, *was* in welcher Reihenfolge gebaut wird. Superpowers bestimmt, *wie* der
Agent dabei arbeitet. Die beiden rufen sich nicht direkt auf, sondern sind über drei Stellen
verbunden:

1. **`.planning/config.json`, Schlüssel `agent_skills`:** Jeder GSD-Agent lädt beim Start seine
   Superpowers-Skills. Der Executor lädt TDD, Debugging und Verifikation.
2. **PLAN.md:** Der Planer schreibt die Aufgaben testgetrieben, und jedes Prüfkommando nennt,
   wann es fehlschlägt (`<fails_when>`).
3. **SUMMARY.md und VERIFICATION.md:** Die Belege aus `verification-before-completion`
   (Kommando mit Ausgabe, roter Lauf vor grünem) landen in der SUMMARY. Der Verifier prüft die
   Phase dagegen.

Die verbindlichen Regeln stehen in `.claude/CLAUDE.md`. Der eigene TDD-Modus von GSD bleibt
aus, damit TDD nur über Superpowers läuft.

---

## Projektaufbau

```
app.py            Weboberfläche (nur Routen)
core.py           gemeinsamer Kern, einzige Stelle mit Schreibtransaktionen
db.py             SQLite-Verbindung und Migrationen (data/lotse.db)
migrations/       nummerierte SQL-Dateien
web/templates/    Seiten (jinja2)
web/static/       Stile, Skript, Schriften
config.py / config.example.yaml   Einstellungen (config.yaml überschreibt, optional)
llm.py            Anthropic-Client, Kostenprotokoll (Tabelle usage)
ocr.py            Datei zu Text
privacy.py        Schwärzen
harness.py        versionierte Extraktion: Prompt, Regeln, Gedächtnis an oder aus
extractor.py      Extraktion
explainer.py      Erklärung
ics.py            Kalenderdatei
memory.py         Korrektur-Gedächtnis, Suche nach ähnlichen Fällen
pipeline.py       ein Brief von Anfang bis Ende (Kommandozeile)
correct.py        Korrektur (Kommandozeile)
import_memory.py  einmaliger Import des Altbestands
analysis.py       Kennzahlen und Wochenkosten
grader.py, sweep.py, compare.py, seed_memory.py, reflection.py, viewer.py   Evaluationswerkzeug
gold/             Goldset und Beispielbriefe (Evaluation, Online-Beispiele)
demo/bafoeg/      gespeicherte Antworten und Demobriefe für `--offline`
offline_replay.py Adapter, der diese Antworten statt des Modells liefert
testfaelle/       erfundene Briefpaare und Musterlösungen für die Testerinnen
runs/             Ergebnisse je Lauf (JSONL, Ausnahme des Evaluationswerkzeugs)
tests/            Offline-Tests
```

In git liegen Code, `gold/` und `runs/`. Erzeugt und neu herstellbar sind `traces/`,
`analysis/`, `comparisons/` und `dashboard/`. Privat ist `data/`.
