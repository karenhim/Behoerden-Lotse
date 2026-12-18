# Phase 1: Fundament - Discussion Log

> **Nur Prüfprotokoll.** Nicht als Eingabe für Recherche, Planung oder Ausführung verwenden. Entscheidungen stehen in CONTEXT.md.

**Datum:** 2026-12-18
**Phase:** 1-Fundament
**Besprochen:** Einwilligungs-Dialog, Oberfläche und Reiter, Altbestand, Pilot-Reste

---

## Einwilligungs-Dialog

| Frage | Optionen | Gewählt |
|---|---|---|
| „Nicht senden“ gewählt | Hochladen gesperrt (empfohlen) / Nur Text-PDF lokal | Hochladen gesperrt |
| Vorauswahl | Nichts vorausgewählt (empfohlen) / Senden vorausgewählt | Nichts vorausgewählt |
| Häufigkeit | Bei jedem Brief (empfohlen) / Einmal, änderbar | Bei jedem Brief |
| Widerruf | Ja, ab Phase 4 (empfohlen) / Ja, schon in Phase 1 | Ab Phase 4 |

## Oberfläche und Reiter

| Frage | Optionen | Gewählt |
|---|---|---|
| Leere Reiter | Echte Leerzustände (empfohlen) / Platzhalter | Echte Leerzustände |
| Aussehen | Stil der Präsentation (empfohlen) / Heutiger Stil / Du entscheidest | Stil der Präsentation |
| Sprache der Erklärung | Einfaches Deutsch, Englisch wählbar (empfohlen) / Nur Deutsch | Deutsch, Englisch wählbar |
| Handy | Mobil zuerst (empfohlen) / Nur Laptop | Mobil zuerst |

## Altbestand

| Frage | Optionen | Gewählt |
|---|---|---|
| 12 alte Briefe | Importieren als Altbestand (empfohlen) / Neu anfangen | Importieren als Altbestand |
| Altes Dashboard | Im Lern-Dashboard erreichbar (empfohlen) / Abschalten | Bleibt erreichbar |
| Brieftypen auf BAföG | Erst Phase 2 (empfohlen) / Schon Phase 1 | Erst Phase 2 |

## Pilot-Reste

| Frage | Optionen | Gewählt |
|---|---|---|
| Name „Behörden-Lotse“ | Behalten (empfohlen) / Zurück zu BriefBuddy | Behalten |
| MCP-Notizen | Pilot-Branch + kurze Doku (empfohlen) / Nur Branch | Branch + Doku |

## Claude's Discretion

Technische Umsetzung nach Recherche: Jinja2, `db.py` mit Migrationen und WAL, `core.py` als Naht, `memory.py`-API bleibt, `.ics` bei Abruf, Korrekturen nicht mehr automatisch ins Gold-Set, Autoescape, Bindung an 127.0.0.1.

## Zurückgestellt

Widerruf/Löschen (Phase 4), LAN-/öffentlicher Zugriff (v2), MCP-Tool (v2).
