# Phase 2 · UI-Review (Brief, Behörde, Ziel und Karte)

**Audited:** 2026-12-26
**Baseline:** Abstrakte 6-Pillar-Standards (kein UI-SPEC.md für diese Phase). Ergänzend gelten die Vorgaben aus 02-CONTEXT.md (D-01 bis D-12) und die Abnahmebeispiele der Teamfälle.
**Screenshots:** nicht erfasst. Kein Dev-Server auf localhost:3000, 5173 oder 8080 erreichbar (Prüfung über curl ohne Antwort). Die App startet standardmäßig auf Port 8000 (`app.py --port`), dieser Port gehört nicht zur Standard-Sondierung. Es wurde kein Server gestartet. Die visuellen Pillar stützen sich daher auf Template-, CSS- und JS-Code (Code-only-Audit).
**Interaction captures:** off (`interaction_capture: false`)

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Konkrete, durchgehend deutsche CTAs und Zustände; Fallback-Fehlertext „Unbekannter Fehler“ bleibt generisch |
| 2. Visuals | 2/4 | `hidden` wirkt nicht: „Ändern“ und „Änderung übernehmen“ sowie das Feld „Name des neuen Antrags“ sind immer sichtbar |
| 3. Color | 3/4 | Tokenbasierte Palette, Kontrast dokumentiert; Rosa trägt Hinweise und Fehler gleichermaßen |
| 4. Typography | 3/4 | Zwei Gewichte, klare Hauptstufen; h5 ist kleiner als Fließtext, h3 bis h5 ohne eigene Regeln |
| 5. Spacing | 3/4 | Konsequente rem-Skala, 44px-Ziele; Upload-Übersichtstabelle mit 7 Spalten ohne mobile Lösung |
| 6. Experience Design | 2/4 | Gute Zustandsführung (Sperren, 409, Feldfehler mit Fokus), aber kein Lade-Feedback bei Upload und Bestätigung, sichtbarer Bedienfehler im Prüfschritt |

**Overall: 16/24**

Kein Pillar erreicht 1. Es gibt keinen Befund, der einen Abschluss der Aufgabe verhindert. Deshalb gibt es in diesem Review keinen BLOCKER im Sinn des Standards, nur WARNINGs. Die Browserprüfung, die das Team selbst als offen markiert (02-08 „Menschliche Prüfung“), ist nicht ersetzt worden. Die Scores gelten für den Code-Stand, nicht für ein gesehenes Layout.

---

## Top 3 Priority Fixes

1. **`hidden` ist wirkungslos, im Prüfschritt sind Bedienelemente doppelt sichtbar** — Der Nutzerin wird in jedem Bereich (Zusammenfassung, Behörde, Antrag) gleichzeitig „Ändern“ und „Änderung übernehmen“ angezeigt, und das Feld „Name des neuen Antrags“ steht immer da, auch wenn „Neuen Antrag anlegen“ nicht gewählt ist. Ursache: `button, .knopf { display: inline-block }` (app.css Z. 141–153) und `label { display: block }` (app.css Z. 110–114) überschreiben das UA-Attribut `[hidden]`. Die Umschaltung in app.js (Z. 162–163 und 181, 240) greift deshalb nicht. **Fix:** in app.css ergänzen: `[hidden] { display: none !important; }`. Danach mit dem Prüffall „Ändern → Änderung übernehmen“ und „Antrag: neuer Antrag“ im Browser nachprüfen.

2. **Kein Lade-Zustand bei Upload und Bestätigung** — Beim Hochladen (app.js Z. 84–99) wird nur der Knopf deaktiviert. Der Ergebnisbereich bleibt bis zur Antwort unverändert, und es gibt keine Meldung. Bei der Bestätigung (app.js Z. 289–305) ist es ähnlich: Das Statusfeld `.bestaetigung-status` bleibt leer. Gerade der Modellaufruf kann spürbar dauern. **Fix:** vor dem `fetch` einen Text in `#ergebnis` (Upload) beziehungsweise in `.bestaetigung-status` (Bestätigung) setzen, zum Beispiel „Der Brief wird geprüft. Das kann einen Moment dauern.“ Der Bereich ist bereits als `aria-live="polite"` markiert.

3. **Übersichtstabelle der unbestätigten Briefe bricht auf dem Smartphone** — Die Tabelle in overview.html (Z. 153–178) hat sieben Spalten ohne Umbruchlösung. Die Vorgabe „mobil einspaltig“ (D-09, app.css-Kopf) gilt für den Rest der Seite, nicht für diese Tabelle. Bei 375px Breite entstehen sehr schmale Spalten mit Umbruch in jedem Wort. **Fix:** Tabelle in `<div>` mit `overflow-x: auto` setzen oder unter 40rem als Liste mit Beschriftungen je Feld darstellen. Die Spalte „Zu tun“ kann dafür in die Zeile darunter wandern.

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)

**Stärken (belegt):**
- CTAs sind spezifisch: „Brief prüfen“ (upload.html Z. 38), „Zusammenfassung und Zuordnung bestätigen“ (_review_form.html Z. 118), „Brief vom 8. April hinzufügen“ (overview.html Z. 32). Generische Labels wie „Submit“, „OK“ oder „Speichern“ als alleinige Beschriftung kommen in den Frontend-Dateien nicht vor (Grep über web/templates, app.js, app.py, core.py).
- Leere Zustände und Erklärungen sind konkret: „Noch keine gespeicherten Briefe.“, „Keine offene Aufgabe belegt. Keine Frist gefunden.“ (_result.html Z. 22, _confirmed.html Z. 41), „Nichts davon gilt, bis du unten ausdrücklich bestätigst.“ (_review_form.html Z. 16).
- Fehlertexte nennen den Ausweg: Nach core.py `NOT_STORED_MESSAGE` steht da, was der Nutzer tun kann.

**Befunde:**
- WARNING: Fallback-Fehlertext ist generisch. app.js Z. 23 und 211 liefern „Unbekannter Fehler.“ beziehungsweise „Unbekannter Fehler (Status …).“, wenn der Server keinen `error`-Text liefert. **Fix:** eine Meldung mit Handlung: „Das hat nicht geklappt. Bitte versuche es noch einmal. Wenn das wieder passiert, lade die Seite neu.“
- Hinweis: Der leere erste Eintrag im Beispielbrief-Auswahlfeld (upload.html Z. 27) hat keine Beschriftung. Die Auswahl wirkt dadurch unklar. **Fix:** „Bitte wählen“ als Text eintragen.

### Pillar 2: Visuals (2/4)

**Stärken:** Ein klarer Schwerpunkt pro Seite (h1 plus ein primärer Knopf). Die Prüfansicht trennt Bereiche über `fieldset` und `legend`. Der Zustand „Von dir geändert“ steht vor dem aufklappbaren KI-Ursprung. Die Übersicht hat eine saubere Hierarchie aus h2 (Behörde), h3 (Antrag), h4 (Abschnitte) mit Briefkarten und Kalenderlinks.

**Befunde:**
- BLOCKER-Kandidat, hier als WARNING eingestuft, weil der Ablauf weiter funktioniert: Die `hidden`-Attribute an `button[data-apply]` (_area_buttons.html Z. 3), an `label.neuer-antrag` (_goal_area.html Z. 22) und die Umschaltung in app.js werden durch author-CSS überschrieben (siehe Top-Fix 1). Die Oberfläche zeigt in der Prüfansicht zu viele Knöpfe, und die Bereichsauswahl ist nicht eindeutig. Eine Aktion „Änderung übernehmen“ im gesperrten Zustand sendet unveränderte Werte, der Server markiert sie nicht als Änderung, also bleibt die Datenlage korrekt.
- Die Stellen für Icons oder Symbolknöpfe fehlen komplett. Das ist unkritisch, weil es keine Icon-only-Buttons gibt (Grep auf `<button>` ohne Text: keine Treffer).

### Pillar 3: Color (3/4)

**Stärken:**
- Die Palette besteht aus vier Tokens in app.css (Z. 22–28): `--dunkel`, `--hell`, `--rot`, `--rosa`. Templates enthalten keine Hex-Werte und kein `style=`-Attribut (Grep ohne Treffer in web/templates).
- Die Verteilung ist grob 60/30/10: Hell als Fläche, Dunkel als Text, Rot als Akzent für Links, primären Knopf, aktiven Reiter, Fokusring und den Rahmen „Von dir geändert“.
- Kontrastwerte stehen im Kommentar (Z. 20–21). Rot auf Hell mit 6,4:1 und Hell auf Rot mit 6,4:1 liegen über der WCAG-AA-Schwelle für normalen Text.
- Der Zustand „Von dir geändert“ ist nicht nur farbig, sondern wird durch Text und einen 4px-Rahmen gezeigt (.geaendert, app.css Z. 292–296).

**Befunde:**
- WARNING: Rosa trägt drei verschiedene Bedeutungen. `.hinweis`, `.ki-hinweis` und `.fehler` haben denselben Hintergrund (app.css Z. 195–203). Nur `.fehler` hat den roten Rahmen. Hinweise zur Zuständigkeit und Fehlermeldungen wirken dadurch ähnlich laut. **Fix:** `.hinweis` und `.ki-hinweis` auf Hell mit dunklem Rahmen legen, Rosa nur für `.fehler`.

### Pillar 4: Typography (3/4)

**Stärken:** Es gibt nur zwei Schriftgewichte (400 und 700, app.css Z. 4–18). Die Schrift Public Sans ist lokal eingebunden (`/static/fonts/`, beide Dateien vorhanden). Die Hauptstufen h1 (1.75rem), h2 (1.25rem), Fließtext (1rem) und `.beleg` (0.9375rem) sind klar getrennt.

**Befunde:**
- WARNING: h3, h4 und h5 haben keine eigene Regel. Sie nutzen die Browser-Standards (h3 1.17em, h4 1em, h5 0.83em). h5 ist damit kleiner als der Fließtext. Betroffen sind „Frist noch zu klären“ (overview.html Z. 69) und „Briefkarte vom …“ (Z. 126). **Fix:** in app.css `h3 { font-size: 1.125rem }`, `h4 { font-size: 1rem }`, `h5 { font-size: 1rem; font-weight: 700 }` ergänzen, damit die Stufen definiert sind.
- Gezählt im CSS: fünf verschiedene Schriftgrößen (0.875, 0.9375, 1, 1.25, 1.75rem). Das liegt innerhalb der üblichen Obergrenze, aber die Größen für Kopf- und Abschnittsstufen sind nicht als Skala angelegt.
- Hinweis: Die Schrift `Public Sans` ist im Lizenzordner mit OFL.txt belegt. Das ist in Ordnung.

### Pillar 5: Spacing (3/4)

**Stärken:**
- Alle Abstände sind rem-Werte aus einer erkennbaren Skala (0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3rem). Keine Pixelwerte im Stylesheet, keine `style=`-Attribute in den Templates.
- Bedienelemente haben `min-height: 44px` (app.css Z. 120), was den Touch-Zielen entspricht.
- Der Abstand der Abschnitte im Prüfschritt ist über `fieldset` und `.aufgabe` gegliedert.

**Befunde:**
- WARNING: Die Übersichtstabelle (siehe Top-Fix 3) hat auf dem Smartphone keinen Rahmen für Überlauf. `table { width: 100% }` plus `overflow-wrap: anywhere` in Zellen führt zu Umbrüchen mitten im Wort.
- Gering: `.beleg` nutzt 0.25rem und 0.5rem, `details` 1rem oben. Die Abstände zwischen Zitat und Frist wirken dadurch uneinheitlich. Kein Blocker.

### Pillar 6: Experience Design (2/4)

**Stärken (belegt im Code):**
- Zustände: Einwilligungsschalter sperren das Lernen, solange Speichern aus ist (app.js Z. 41–46). Der Doppelklick auf die Bestätigung ist über `button.disabled` gesperrt (app.js Z. 288–289).
- Bereichsbezogene Fehler: `CoreError.area` wird geöffnet und fokussiert (app.js Z. 212–216). Bei 409 wird die Ansicht durch den aktuellen Stand ersetzt und der Fokus auf die Meldung gesetzt (Z. 199–208).
- Sperrmodell: Bereiche starten `readonly` oder `disabled` und werden nur über „Ändern“ geöffnet (Z. 157–167).
- Leere Zustände sind in der Übersicht, im Lern-Dashboard und in der Prüfansicht vorhanden.
- Keine destruktive Aktion im Frontend, deshalb entfällt die Bestätigungsprüfung.
- Keine Registry-Bausteine im Einsatz (Vanilla JS, Jinja2-Templates). Die Registry-Prüfung entfällt.

**Befunde:**
- WARNING: Kein Lade-Feedback (siehe Top-Fix 2). Das betrifft den Upload mit dem Modellaufruf und die Bestätigung.
- WARNING: Der sichtbare Bedienfehler im Prüfschritt (Top-Fix 1) macht die Entscheidung „Ändern oder übernehmen“ unklar. Das ist der zentrale Schritt von D-09 bis D-11.
- Browserverhalten (Fokus nach 409, Sperrzustand, Ausklappen per Tastatur) ist nicht belegt; siehe Abschnitt „Offene Punkte zur Prüfung im Browser“.
- Der Fallback des Kalenderlinks ist korrekt: vor Bestätigung kein Link (Teamprüfung in 02-04 und 02-06 belegt).
- Gering: In der Übersichtstabelle (overview.html Z. 156–162) fehlen `scope="col"` an den Kopfzellen. Das wirkt sich auf Screenreader aus.

---

## Registry Safety

Nicht zutreffend. Das Frontend ist server-gerendertes Jinja2 mit Vanilla JavaScript. Es wurde kein shadcn-Registry-Einsatz gefunden, deshalb entfällt die Prüfung.

---

## Offene Punkte zur Prüfung im Browser

Diese Punkte konnte der Code-Audit nicht bestätigen. Sie decken sich mit der manuellen Prüfliste in 02-08:
1. Nach dem Fix in Top-Fix 1 die Sichtbarkeit von „Ändern“, „Änderung übernehmen“ und „Name des neuen Antrags“ mit Tastatur und Maus durchgehen.
2. Fokusführung nach „Ändern“, nach der Fehlermeldung (Bereich öffnet, Fokus im Feld) und nach 409.
3. Die Übersichtstabelle bei 375px und 768px Breite (Screenshot oder DevTools).
4. Die `<details>`-Blöcke „Ursprünglicher KI-Vorschlag“ und „Wofür ist welche Stelle zuständig?“ mit Tastatur öffnen.

---

## Files Audited

- web/templates/base.html
- web/templates/upload.html
- web/templates/_result.html
- web/templates/_review_form.html
- web/templates/_confirmed.html
- web/templates/_goal_area.html
- web/templates/_area_buttons.html
- web/templates/overview.html
- web/templates/review.html
- web/templates/learn.html
- web/static/app.js
- web/static/app.css
- web/static/fonts/ (Vorhandensein der beiden woff2-Dateien und OFL.txt geprüft)
- app.py (CSP-Header, Port-Standard, Offline-Modus, nur gezielt gelesen)
- core.py (NOT_STORED_MESSAGE, Fehlertexte, nur gezielt gelesen)
- Quellen: 02-CONTEXT.md, 02-01 bis 02-08 SUMMARY.md, 02-06 SUMMARY (Offene Punkte zur Übersicht)

Nicht geprüft: src/ (existiert in diesem Projekt nicht; das Frontend liegt unter web/). Keine Screenshots, kein Browserlauf, kein Ausführen von Tests.
