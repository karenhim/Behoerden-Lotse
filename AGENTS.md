# Behörden-Lotse (Repo: Behoerden-Lotse): Projektregeln für Codex

Antworten, Planungsdokumente, Oberfläche und Doku sind auf Deutsch. Code und Bezeichner bleiben auf Englisch.

Das gemeinsame Projektgedächtnis vor der Arbeit lesen und neue Entscheidungen, Prüfergebnisse und Übergaben anschließend automatisch ergänzen. Die Nutzerin hat diese Einträge dauerhaft beauftragt. Zum Anhängen ausschließlich die dafür vorgesehene Datei mit `Add-Content -Encoding utf8 -LiteralPath 'C:/Users/karen/.codex/shared-memory/BriefBuddy.md' -Value '…'` verwenden. Eine vorhandene dauerhafte Dateifreigabe wiederverwenden.

## Gegenseitiges Review beim Sitzungsstart

Codex und Claude Code dürfen beim ersten Arbeitsschritt jeder frischen Sitzung den von der jeweils anderen KI übergebenen Code prüfen und bei belegbarem Nutzen refaktorieren. Maßstab sind das Produktziel in `.planning/PROJECT.md`, der aktuelle GSD-Auftrag und das beobachtbare Verhalten. Beide lesen die letzte Übergabe im gemeinsamen Projektgedächtnis und prüfen Branch, Commits und Arbeitsbaum. Bei parallelen Sitzungen bearbeiten sie getrennte Aufgaben oder Worktrees und lassen laufende Änderungen der anderen Sitzung unangetastet.

Bewerte neutral, kritisch und ehrlich, unabhängig von der Urheberschaft. Nenne für jeden wesentlichen Befund die konkrete Stelle, Auswirkung und Belege. Kennzeichne Unsicherheit. Ergibt sich kein begründeter Änderungsbedarf, genügt dieser Befund. Für eine Änderung gelten der bestehende GSD-Ablauf und die Superpowers-Regeln: Verhalten beim Refactoring durch Tests absichern, bei einer Fehlerkorrektur zuerst den Fehler mit einem Test zeigen und das Ergebnis frisch verifizieren. Befunde, Änderungen und offene Punkte im gemeinsamen Projektgedächtnis übergeben.

## Workflow: GSD steuert, Superpowers sorgt für Disziplin

Bei jeder Aufgabe den GSD-Ablauf und die dazu passenden Superpowers-Skills anwenden. Jede Rückmeldung endet mit einem konkreten **Nächsten Schritt**. Direkt darunter stehen die kopierbaren Befehle mit den tatsächlichen Argumenten. Bei GSD-Schritten beide Varianten angeben: für Codex etwa `$gsd-discuss-phase 2`, für Claude Code `/gsd-discuss-phase 2`. Bei einem manuellen Schritt die genaue Aktion nennen und den anschließenden Fortsetzungsbefehl angeben.

Zwei Skill-Systeme arbeiten zusammen. Damit nichts doppelt läuft, hat jedes eine klare Rolle.

| Ebene | Zuständig | Werkzeug |
|---|---|---|
| Roadmap, Phasen, Zustand (`.planning/`) | GSD | `/gsd-*`-Befehle |
| Phase klären (Was bauen wir?) | GSD | `/gsd-discuss-phase` (ersetzt `superpowers:brainstorming`) |
| Plan schreiben und prüfen | GSD | `/gsd-plan-phase` (ersetzt `superpowers:writing-plans`) |
| Plan ausführen, Wellen, Subagenten | GSD | `/gsd-execute-phase` (ersetzt `superpowers:subagent-driven-development`, `executing-plans` und `dispatching-parallel-agents`) |
| Innerhalb einer Aufgabe: testgetrieben bauen | Superpowers | `superpowers:test-driven-development` |
| Fehler, rote Tests, unerwartetes Verhalten | Superpowers | `superpowers:systematic-debugging` |
| Bevor etwas als fertig, behoben oder grün gilt | Superpowers | `superpowers:verification-before-completion` |
| Review-Befunde umsetzen | Superpowers | `superpowers:receiving-code-review` |
| Review anfordern (Phasenende, vor Merge) | Beide | `/gsd-code-review` plus `superpowers:requesting-code-review` |
| Zweig abschließen | Beide | `/gsd-ship` plus `superpowers:finishing-a-development-branch` |

Kurz gesagt: GSD entscheidet, **was** in welcher Reihenfolge gebaut wird, und hält den Stand fest. Superpowers legt fest, **wie** eine einzelne Aufgabe sauber erledigt wird.

### Wie die beiden miteinander reden

Die Systeme rufen sich nicht direkt auf. Sie verständigen sich über drei Kanäle:

1. **`.planning/config.json` → `agent_skills`**: GSD lädt beim Start seiner Agenten die zugeordneten Superpowers-Skills über das Skill-Tool.
   - `gsd-executor`: test-driven-development, verification-before-completion, systematic-debugging
   - `gsd-debugger`: systematic-debugging
   - `gsd-verifier`: verification-before-completion
   - `gsd-code-fixer`: receiving-code-review, verification-before-completion
   - `gsd-nyquist-auditor`: test-driven-development
   - `gsd-planner`, `gsd-plan-checker`: test-driven-development (Pläne beginnen jede Aufgabe mit einem fehlschlagenden Test)
   - TDD liegt allein bei Superpowers; der GSD-eigene `workflow.tdd_mode` bleibt aus, damit nichts doppelt prüft.
2. **PLAN.md**: Der GSD-Planer schreibt Aufgaben testgetrieben. Zuerst kommt der fehlschlagende Test, dann die Umsetzung. Jedes `<automated>`-Prüfkommando hat ein `<fails_when>`. Damit hat der Executor die Vorgaben, die `test-driven-development` und `verification-before-completion` brauchen.
3. **SUMMARY.md / VERIFICATION.md**: Was `verification-before-completion` an Belegen erzeugt (Kommando plus Ausgabe), landet in der SUMMARY. Der GSD-Verifier prüft die Phase dagegen.

### Regeln für alle Agenten

- Kein Produktionscode ohne vorher fehlschlagenden Test, wo sich Verhalten testen lässt (Rot → Grün → Aufräumen).
- Keine Aussage „fertig“, „behoben“ oder „Tests grün“ ohne frisch ausgeführtes Prüfkommando und dessen Ausgabe.
- Bei einem Fehler zuerst die Ursache finden (`systematic-debugging`), dann erst ändern.
- Bei Konflikten zwischen den Systemen gilt für Ablauf und Dateien GSD und für die Arbeitsweise innerhalb einer Aufgabe Superpowers.
- Superpowers-Skills, die GSD-Schritte ersetzen würden (brainstorming, writing-plans, executing-plans, subagent-driven-development), werden in diesem Projekt nicht separat gestartet.
