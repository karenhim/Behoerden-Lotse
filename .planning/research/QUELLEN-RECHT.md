# Recherche: Quellenabruf-Erlaubnis und AI-Act-Fristen (18.12.2026)

Keine Rechtsberatung. Vor einer Veröffentlichung braucht es eine rechtliche Prüfung.

## 1. Dürfen wir bafög.de, stw.berlin und gesetze-im-internet.de automatisch abrufen?

### Befunde (Originalseiten am 18.12.2026 gelesen)

| Quelle | Herausgeber | Nutzungsbedingungen | robots.txt | Für uns relevant |
|---|---|---|---|---|
| bafög.de (`www.xn--bafg-7qa.de`) | Bundesministerium für Forschung, Technologie und Raumfahrt (BMFTR) | Impressum hat keine Regeln zu Weiterverwendung, keine Lizenz, keinen Vorbehalt gegen Text und Data Mining; nur „© BMFTR“ | Gesperrt nur `/bafoeg/de/services/` (und `/SiteGlobals/`); **erlaubt** sind `/bafoeg/de/bafoeg-foerderung/` und `/bafoeg/shareddocs/downloads/` (Formblätter); `Crawl-delay: 30` | Abruf unserer Pfade erlaubt, höchstens eine Anfrage alle 30 s |
| stw.berlin | studierendenWERK BERLIN, AöR | „Alle Rechte … liegen bei dem studierendenWERK BERLIN AdöR.“ „Auszüge aus Texten, auch in digitaler Form, dürfen nur unter Angabe der Quelle veröffentlicht werden.“ Komplette Texte nur mit schriftlicher Erlaubnis | `/finanzierung/` **nicht gesperrt** | Kurze Auszüge mit Quellenangabe zeigen ist ausdrücklich erlaubt; ganze Seiten nicht veröffentlichen |
| gesetze-im-internet.de | Bundesministerium der Justiz | – | Nichts gesperrt | Gesetze sind amtliche Werke ohne Urheberrechtsschutz (§ 5 Abs. 1 UrhG) |

### Rechtsrahmen

- **§ 44b UrhG (Text und Data Mining):** Kopien rechtmäßig zugänglicher Werke für automatisierte Analyse sind zulässig, außer der Rechteinhaber hat sich das **maschinenlesbar** vorbehalten (Abs. 3). Keine der drei Seiten hat einen solchen Vorbehalt für unsere Pfade (robots.txt erlaubt sie; im Impressum steht nichts). Die Kopien sind zu löschen, wenn sie für die Analyse nicht mehr nötig sind (Abs. 2 Satz 2).
- **§ 5 Abs. 2 UrhG:** Andere amtliche Werke, „die im amtlichen Interesse zur allgemeinen Kenntnisnahme veröffentlicht worden sind“, sind ebenfalls frei. Ob Infoseiten von bafög.de oder stw.berlin darunter fallen, ist **unsicher** (Gerichte legen das eng aus); wir verlassen uns nicht darauf.

### Folgerung für die Planung

1. **Abruf ist für unsere drei Domains vertretbar**: geringe Frequenz (täglich/wöchentlich, ≥ 30 s Abstand bei bafög.de), eindeutiger User-Agent mit Kontakt, robots.txt bei jedem Lauf neu prüfen.
2. **Speichern:** Für den Vergleich nur den aktuellsten Text pro Quelle plus Hash behalten; ältere Volltexte löschen, sobald die Änderung freigegeben oder verworfen ist (§ 44b Abs. 2). Dauerhaft in der Vorlage: Fakten, kurzes Zitat, URL, Abrufdatum.
3. **Anzeigen:** Nur kurze Auszüge mit Quellenangabe (entspricht den Bedingungen von stw.berlin), nie ganze Seiten.
4. **Nicht abrufen:** `service.berlin.de`, `berlin.de` (strenge Bot-Regeln, teils 403), `bafoeg-digital.de`, gesperrte `services/`-Pfade.
5. **Optional, empfohlen:** Kurze E-Mail an die Pressestelle des studierendenWERKs (Kontakt im Impressum) mit Bitte um Bestätigung. Das ersetzt keine Rechtsprüfung, schafft aber Klarheit für eine spätere Veröffentlichung.

## 2. AI-Act-Fristen (Transparenzpflichten, Art. 50)

EUR-Lex war beim Abruf nicht erreichbar (leere Antwort). Belegt sind die Punkte über die offizielle Seite der EU-Kommission bzw. eine Wiedergabe des Gesetzestexts (artificialintelligenceact.eu, nicht amtlich).

| Punkt | Stand | Quelle |
|---|---|---|
| Art. 50 (Transparenzpflichten) gilt ab **02.08.2026** | Gilt bereits | Art. 113, laut Wiedergabe (sekundär) |
| AI-Omnibus (Änderungsverordnung, Nr. 2026/1744) in Kraft seit **27.07.2026** | Ändert Art. 50 nicht | EU-Kommission (amtlich); Nummer aus Link, Titel und Amtsblatt-Datum ungeprüft |
| Hochrisiko-Systeme Anhang III erst ab **02.12.2027**, Anhang I ab **02.08.2028** | Verschoben | EU-Kommission (amtlich) |
| Übergangsfrist bis **02.12.2026** für Kennzeichnung synthetischer Inhalte (Art. 50 Abs. 2) bei Systemen, die vor dem 02.08.2026 auf dem Markt waren | Bereits abgelaufen | Art. 111 Abs. 4, laut Wiedergabe (sekundär), ungeprüft |

### Was das für uns heißt

- **Art. 50 Abs. 1:** Wer direkt mit Menschen interagiert, muss erkennbar machen, dass es eine KI ist, spätestens bei der ersten Interaktion (Abs. 5). → Unsere Anforderung DATA-05 (jede KI-Ausgabe gekennzeichnet) deckt das ab; zusätzlich ein Hinweis auf der Startseite.
- **Art. 50 Abs. 2** (maschinenlesbare Kennzeichnung) trifft vor allem Anbieter generativer Modelle (hier Anthropic), nicht uns als Nutzer der Schnittstelle.
- **Hochrisiko:** Anhang III nennt unter anderem KI, mit der Behörden Ansprüche auf öffentliche Leistungen prüfen. Wir sind keine Behörde und entscheiden nichts; nach unserer Einschätzung kein Hochrisiko-System (ungeprüft).

### Formulierung für die Präsentation (vorsichtig)

„Seit 02.08.2026 gelten die Transparenzpflichten des AI Act. Wir kennzeichnen jede KI-Ausgabe und zeigen bei der ersten Nutzung, dass eine KI arbeitet.“
→ Vor der Präsentation Art. 50 und Art. 113 einmal im Browser auf EUR-Lex gegenlesen (Verordnung (EU) 2024/1689).

## Quellen

- https://www.xn--bafg-7qa.de/bafoeg/de/services/impressum/impressum_node.html
- https://www.xn--bafg-7qa.de/robots.txt
- https://www.stw.berlin/impressum.html
- https://www.stw.berlin/robots.txt
- https://www.gesetze-im-internet.de/robots.txt
- https://www.gesetze-im-internet.de/urhg/__5.html
- https://www.gesetze-im-internet.de/urhg/__44b.html
- https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai (amtlich)
- https://artificialintelligenceact.eu/article/50/, /article/111/, /article/113/, /implementation-timeline/ (nicht amtlich)
- EUR-Lex, Verordnung (EU) 2024/1689 (nicht erreichbar am 18.12.2026)
