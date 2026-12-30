# Behörden-Lotse

Hilft Studierenden in Berlin, BAföG-Briefe zu verstehen: Brief hochladen, KI-Vorschlag prüfen,
bestätigen. Danach stehen Aufgabe, Frist und Belege in der Behördenübersicht, dazu gibt es eine
Kalenderdatei. Persönliche Daten werden vor dem Speichern geschwärzt.

Alle Befehle gelten für Windows PowerShell. Voraussetzung: Git und Python (getestet mit 3.14).
Auf macOS und Linux `.venv/bin/python` statt `.venv\Scripts\python.exe` und `/` statt `\`.

## Schnellstart (ohne API-Schlüssel, ohne Internet)

Einmalig einrichten, dafür ist Internet nötig:

```powershell
git clone -b spike/mcp-demo https://github.com/karenhim/Behoerden-Lotse.git
cd Behoerden-Lotse
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

App starten:

```powershell
.venv\Scripts\python.exe app.py --offline --db data\demo.db
```

Der Browser öffnet http://127.0.0.1:8000. Beenden mit `Strg+C`. Für einen leeren Neustart einen
neuen Namen nehmen, zum Beispiel `--db data\demo2.db`.

Offline funktionieren nur die vier erfundenen Briefe unter „Beispielbrief“, denn die Antworten sind
gespeichert. Sie zeigen den Ablauf, nicht die Trefferqualität eines echten Modells. Die Texte liegen
in `demo/bafoeg/briefe`.

| Fall | Erster Brief | Zweiter Brief |
|---|---|---|
| 1 | `fall-1-brief-1.txt` | `fall-1-brief-2.txt` |
| 2 | `fall-2-brief-1.txt` | `fall-2-brief-2.txt` |

## Testen

Ablauf: alle drei Einwilligungen ankreuzen, Beispielbrief wählen, „Brief prüfen“, Angaben lesen,
„Zusammenfassung und Zuordnung bestätigen“, dann die „Behördenübersicht“ öffnen.

| Nr. | Ausprobieren | Erwartet |
|---|---|---|
| 1 | Beide Fälle ganz durchgehen, zweiten Brief dem vorhandenen Antrag zuordnen | Wörtliche Zitate zu jedem Vorschlag, je Bestätigung genau eine Karte |
| 2 | „Ändern“ und „Änderung übernehmen“, mit Maus und mit Tastatur | Es ist immer nur der passende Knopf sichtbar |
| 3 | Vor dem Bestätigen die Behörde wechseln | Andere Eingaben bleiben, Antragsliste passt zur neuen Behörde |
| 4 | Denselben Brief in zwei Tabs öffnen, im zweiten ändern und bestätigen, dann im ersten bestätigen | Der erste Tab zeigt den aktuellen Stand |
| 5 | Bestätigungsknopf schnell doppelt klicken | Nur eine Karte |
| 6 | Kalenderdatei herunterladen und öffnen | Ganztägiger Termin an der Frist, Erinnerung drei Tage vorher |
| 7 | Aufklappbare Bereiche mit Maus und Tastatur öffnen | Auf- und zuklappbar, gut lesbar |
| 8 | Mit neuer `--db` nur den zweiten Brief hochladen, dann den ersten über den Link nachreichen | Erst „Keine Frist gefunden“, danach Frist mit beiden Zitaten |
| 9 | App beenden und mit derselben `--db` neu starten | Alles ist noch da |

Rückmeldung an Karen: Nummer, `ok` oder was nicht stimmt, bei Fehlern mit Screenshot.

## Eigene Briefe testen (mit API-Schlüssel)

Nur dafür braucht jede Person einen **eigenen** Schlüssel. Die Nutzung kostet Geld.

1. Unter https://platform.claude.com/keys/api-keys anmelden, „Create key“ wählen und den Schlüssel
   kopieren. Er wird nur einmal angezeigt.
2. Im selben PowerShell-Fenster setzen und die App ohne `--offline` starten:

```powershell
$env:ANTHROPIC_API_KEY = "<dein Schlüssel>"
.venv\Scripts\python.exe app.py --db data\online.db
```

Der Schlüssel gilt nur für dieses Fenster. Nie in Code, Chat oder Git einfügen. Bitte nur
**erfundene** Briefe verwenden, denn Brieftext oder Bild gehen an die Anthropic-API.

---

## Für die Entwicklung

Automatische Tests, ohne Schlüssel (die erste Zeile nur einmal nach dem Klonen):

```powershell
git branch pilot/residence origin/pilot/residence
.venv\Scripts\python.exe -m pytest -q
```

Bewertung mit erfundenen Briefen aus `gold/` (braucht einen Schlüssel):

```powershell
.venv\Scripts\python.exe sweep.py --note "baseline v0"
.venv\Scripts\python.exe viewer.py
```

| Ort | Inhalt |
|---|---|
| `app.py`, `web/` | lokaler Webserver und Seiten |
| `core.py`, `db.py`, `migrations/` | Kern und SQLite-Datenbank |
| `ocr.py` → `privacy.py` → `extractor.py` → `explainer.py` | Weg eines Briefs: lesen, schwärzen, auswerten, erklären |
| `evidence.py`, `ics.py` | Belege und Fristen, Kalenderdatei |
| `demo/`, `offline_replay.py` | Demobriefe und gespeicherte Antworten |
| `config.example.yaml` | Einstellungen, bei Bedarf als `config.yaml` kopieren |
| `.planning/` | Roadmap, Pläne und Prüfberichte |

## Daten und Grenzen

- Senden, Speichern und Lernen brauchen je eine eigene Einwilligung. Gespeichert wird nur
  geschwärzter Text, nie das Original.
- Alles liegt lokal in `data/` und ist von Git ausgenommen. **Ohne `--db` nutzt die App
  `data/lotse.db`, auch mit `--offline`.**
- Das Schwärzen arbeitet mit Mustern und kann etwas übersehen, zum Beispiel einen Namen allein in
  einer Zeile.
- Die Erklärungen sind KI-erzeugt und keine Rechtsberatung.
