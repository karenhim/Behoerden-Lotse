---
phase: 01-fundament
plan: 11
subsystem: data-import
tags: [import, legacy, memory-db, backup, fund-03, gap-closure]
status: complete

requires:
  - phase: 01-fundament
    provides: "Plan 01-04: import_memory.py, Lotse.import_legacy (eine Transaktion, ON CONFLICT DO NOTHING), dashboard()['legacy_corrections']"
provides:
  - "data/lotse.db enthält die 11 Altbestands-Korrekturen aus data/memory.db als origin='legacy'; ein zweiter Lauf fügt nichts ein (Roadmap-Erfolgskriterium 3, FUND-03)"
  - "Geprüfte Sicherung data/backup/lotse-20261219-133551.db (Stand vor dem Import) und data/backup/import-baseline.json (git-ignoriert)"
affects: []

actuals:
  tokens: 0
  tasks: 3
  commits: 0
plan_head_before: 3bd692a6656a54e98f8c0665557c0b04c62fedaa
plan_head_after: 3bd692a6656a54e98f8c0665557c0b04c62fedaa
commits: 0

tech-stack:
  added: []
  patterns:
    - "Sicherung einer WAL-Datenbank über die sqlite3-Sicherungs-API, danach journal_mode=DELETE auf der Kopie; Original nur über URI mode=ro geöffnet"
    - "Ausgangswerte vor einem schreibenden Lauf maschinenlesbar neben der Sicherung (import-baseline.json), Nachprüfung per Kommando dagegen"

key-files:
  created: []
  modified: []

key-decisions:
  - "Den schreibenden Import hat die Nutzerin selbst ausgeführt; der Executor hat import_memory.py nur mit --dry-run aufgerufen (D-10)"
  - "Original data/lotse.db für die Sicherung über URI mode=ro geöffnet statt mit sqlite3.connect(Pfad), damit die Sicherung nicht schreiben kann"

metrics:
  duration: "ca. 9 h 30 min Wandzeit, davon fast alles Warten auf den Checkpoint der Nutzerin"
  started: 2026-12-19T12:35:00Z
  completed: 2026-12-19T22:07:44Z
---

# Phase 01 Plan 11: Altbestand aus memory.db in die echte Nutzerdatenbank importiert Summary

Die 11 Korrekturen aus `data/memory.db` liegen jetzt als `origin = 'legacy'` in der echten Nutzerdatenbank `data/lotse.db`. Ein erneuter Trockenlauf meldet `inserted 0` bei `read 11`. Nutzerkorrekturen und Behördenübersicht sind unverändert (je 0), und `memory.db` ist byte-gleich. Vorher hat Claude eine geprüfte Sicherung angelegt. Den schreibenden Lauf hat die Nutzerin selbst gestartet. Damit ist Lücke 2 aus `01-VERIFICATION.md` geschlossen (Roadmap-Erfolgskriterium 3, FUND-03, FUND-02).

## Aufgaben

| Aufgabe | Name | Commit | Dateien |
|---|---|---|---|
| 1 | `data/lotse.db` gesichert, Trockenlauf geprüft (nur lesend) | keiner (nur git-ignorierte Dateien) | data/backup/lotse-20261219-133551.db, data/backup/import-baseline.json |
| 2 | Nutzerin führt den echten Import aus (`checkpoint:human-action`, `blocking-human`) | keiner | data/lotse.db (git-ignoriert) |
| 3 | Import lesend nachgeprüft | keiner (nur lesend) | – |

Es wurde keine versionierte Datei geändert, nur diese SUMMARY.

MAIN = `C:/Users/karen/.vscode/BriefBuddy`
Sicherung: `C:\Users\karen\.vscode\BriefBuddy\data\backup\lotse-20261219-133551.db`

## Belege Aufgabe 1 (vor dem Import, nur lesend)

- `git -C MAIN check-ignore -q` für `data/backup/lotse-probe.db` und `data/backup/import-baseline.json` lief vor der ersten Datei unter `data/backup/` und endete mit Exit 0.
- SHA-256 von `data/memory.db` vorher: `bb29ddb81524d3ee9c8feb9804e8efa0d23c8419fbd494152c6ff361a6798e44`
- Sicherungs-Prüfkommando (zweites `<automated>`): Pragma-Liste `['ok', 1, 'delete']`; Zeilenzahlen `letter`, `usage`, `corrections` Sicherung `[0, 0, 0]` = Original `[0, 0, 0]` (keine `corrections`-Zeilen, also keine Gruppen je `origin`); Exit 0.
- Trockenlauf: `{"read": 11, "inserted": 11, "skipped": 0, "dry_run": true}`
- Baseline-Prüfkommando: `import-baseline.json` = `{"backup": "C:\\Users\\karen\\.vscode\\BriefBuddy\\data\\backup\\lotse-20261219-133551.db", "legacy_corrections": 0, "user_corrections": 0, "overview": 0}`, gleich dem Live-Stand, nennt die neueste Sicherung; Exit 0.

## Aufgabe 2: Ausgaben der Nutzerin

Ausgeführt von der Nutzerin in PowerShell im Repo-Hauptordner, App geschlossen. Rückmeldung „importiert“ mit diesen drei Zeilen:

```
> python import_memory.py --dry-run
{"read": 11, "inserted": 11, "skipped": 0, "dry_run": true}
> python import_memory.py
{"read": 11, "inserted": 11, "skipped": 0, "dry_run": false}
> python import_memory.py --dry-run
{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}
```

Der Executor hat `import_memory.py` in keinem Schritt ohne `--dry-run` aufgerufen.

## Belege Aufgabe 3 (nach dem Import, frisch ausgeführt am 19.12.2026, nur lesend)

Zuerst geprüft, ob aus Aufgabe 1–2 etwas zu committen ist: `git status --short` zeigt nur die vorbestehenden, nicht zum Plan gehörenden Dateien (`.claude/settings.json`, `.codex/`, `.planning/state.json`, `AGENTS.md`). Unter `data/` ist alles git-ignoriert, also gibt es nichts zu committen.

### 1. Trockenlauf: zweiter Lauf ändert nichts

```
$ wl="$(git worktree list --porcelain)" && main="$(printf '%s\n' "$wl" | sed -n '1s/^worktree //p')" && test -n "$main" && out="$(python import_memory.py --source "$main/data/memory.db" --target "$main/data/lotse.db" --dry-run)" && printf '%s\n' "$out" && grep -q '"inserted": 0,' <<<"$out" && grep -q '"read": 11,' <<<"$out"
{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}
exit=0
```

### 2. Kernprüfung gegen die Baseline

```
$ wl="$(git worktree list --porcelain)" && main="$(printf '%s\n' "$wl" | sed -n '1s/^worktree //p')" && test -n "$main" && python -c 'import sys,json,pathlib,core; m=pathlib.Path(sys.argv[1],"data"); j=json.loads(m.joinpath("backup","import-baseline.json").read_text(encoding="utf-8")); l=core.Lotse.open(str(m/"lotse.db")); d=l.dashboard(); o=l.overview(); l.close(); u,v=len(d["user_corrections"]),len(o); print("legacy",d["legacy_corrections"],"user",u,"overview",v,"baseline",j); sys.exit(0 if j["legacy_corrections"]==0 and d["legacy_corrections"]==11 and u==j["user_corrections"] and v==j["overview"] else 1)' "$main"
legacy 11 user 0 overview 0 baseline {'backup': 'C:\\Users\\karen\\.vscode\\BriefBuddy\\data\\backup\\lotse-20261219-133551.db', 'legacy_corrections': 0, 'user_corrections': 0, 'overview': 0}
exit=0
```

Die Baseline stammt von vor dem Import (`legacy_corrections` 0). Live sind es 11 Altbestands-Korrekturen. Nutzerkorrekturen (0) und Behördenübersicht (0) sind gleich der Baseline, der Altbestand ist also weder Nutzerkorrektur noch in der Übersicht gelandet (D-10).

### 3. Quelle byte-gleich

```
$ wl="$(git worktree list --porcelain)" && main="$(printf '%s\n' "$wl" | sed -n '1s/^worktree //p')" && test -n "$main" && h="$(sha256sum "$main/data/memory.db")" && printf '%s\n' "$h" && grep -q '^bb29ddb81524d3ee9c8feb9804e8efa0d23c8419fbd494152c6ff361a6798e44 ' <<<"$h"
bb29ddb81524d3ee9c8feb9804e8efa0d23c8419fbd494152c6ff361a6798e44 *C:/Users/karen/.vscode/BriefBuddy/data/memory.db
exit=0
```

SHA-256 vorher und nachher gleich.

### Zusätzlich frisch

```
$ git -C "$main" check-ignore -q data/backup/lotse-probe.db && git -C "$main" check-ignore -q data/backup/import-baseline.json && echo ...
git-ignoriert in C:/Users/karen/.vscode/BriefBuddy: data/backup/lotse-probe.db data/backup/import-baseline.json
$ python -m pytest -q
154 passed in 45.96s
```

Das Sicherungs-Prüfkommando aus Aufgabe 1 wurde nach dem Import bewusst nicht wiederholt. Es vergleicht Sicherung und Original und würde jetzt erwartungsgemäß abweichen, weil das Original 11 `legacy`-Zeilen mehr hat.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Datensicherheit] Original für die Sicherung schreibgeschützt geöffnet**
- **Gefunden bei:** Aufgabe 1, Schritt 3
- **Problem:** Der Plan sah `sqlite3.connect(MAIN/data/lotse.db).backup(...)` vor. Eine normale Verbindung auf die echte Nutzerdatenbank hätte schreiben können.
- **Lösung:** Das Original wurde über die URI `file:...?mode=ro` geöffnet (`uri=True`) und dann gesichert. Die Prüfung ergab trotzdem `['ok', 1, 'delete']` und gleiche Zeilenzahlen.
- **Geänderte Dateien:** keine versionierten (nur die git-ignorierte Sicherung)
- **Commit:** keiner

## Threat Model

- T-01-45 (schreibender Import): umgesetzt. Die geprüfte Sicherung lag vor dem Import vor. Den schreibenden Lauf hat nur die Nutzerin gestartet, und der Import lief in einer Transaktion (01-04).
- T-01-46 (WR-03): wie geplant akzeptiert.
- T-01-47 (Sicherungsdatei): umgesetzt. `data/backup/` ist git-ignoriert, das wurde frisch geprüft. Die Baseline enthält nur drei Zahlen und einen Pfad.
- T-01-48 (Zurücksetzen): Die Anleitung ging an die Nutzerin. Zurückgesetzt werden musste nicht, weil alle Prüfungen grün sind.

Keine neue Angriffsfläche.

## Offen für das Phasenende (human-check)

`python app.py` starten, im Reiter „Lern-Dashboard“ sollte „Altbestand (importiert): 11“ stehen. Im Reiter „Behördenübersicht“ darf keine neue Zeile durch den Import auftauchen. Die App kann ab jetzt wieder benutzt werden, denn Aufgabe 3 ist bestanden.

## Known Stubs

Keine.

## Self-Check: PASSED

- FOUND: data/backup/lotse-20261219-133551.db, data/backup/import-baseline.json (git-ignoriert)
- FOUND: .planning/phases/01-fundament/01-11-SUMMARY.md
- Commits im Plan: 0 (gemessen `git rev-list --count 3bd692a..HEAD`), korrekt, da keine versionierte Datei außer der SUMMARY geändert wurde
