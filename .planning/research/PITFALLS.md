# Pitfalls Research

**Domain:** Deutschsprachige Behörden-Lotsen-Webapp (Berlin, BAföG) mit KI-Briefauslese, geplantem Abruf amtlicher Quellen und bestätigungsbasierter Lernschleife, aufgesetzt auf eine kleine bestehende Python-/SQLite-/Anthropic-Codebasis
**Researched:** 2026-12-18
**Confidence:** MEDIUM (Rechtsquellen und robots.txt direkt geprüft; Rechtsfolgen für KI-Lotsen sind teils ungeklärt; keine Rechtsberatung)

**Lesehinweis Phasen:** 1 Fundament, 2 Brief → Behörde → Ziel, 3 BAföG-Meilensteine + Quellenabruf, 4 Lern-Dashboard. Stichtag Präsentation: 2027-01-05, Recherchedatum 2026-12-18, also rund 18 Tage inklusive Feiertage.

**Konfidenz-Legende:** HIGH = Primärquelle (Gesetzestext, robots.txt) in dieser Session gelesen. MEDIUM = Sekundärquelle oder Allgemeinwissen zum Rechtstext, nicht gegengeprüft. LOW = Einzelquelle, widersprüchlich oder nur Websuche-Zusammenfassung. Rechtliche Aussagen sind Einschätzungen für ein Studienprojekt und ersetzen keine anwaltliche Prüfung.

---

## Kritische Pitfalls

### Pitfall 1: Der Abruf-Job verstößt gegen die dokumentierten Bot-Regeln der Berliner Seiten

**Was schiefgeht:**
Der geplante Allowlist-Abruf (HTML und PDF) läuft mit Standard-`urllib`-User-Agent, ruft Pfade ab, die ausgeschlossen sind, oder wird als „unautorisierter Missbrauch“ geblockt. Dann liefert die Quelle 403, leere Seiten oder Fehlerseiten, und die Vorlage veraltet unbemerkt.

**Warum es passiert:**
Teams lesen `robots.txt` nur als Höflichkeitsregel und prüfen die Seiten-eigenen Nutzungsbedingungen für Automaten nicht. Die Berliner Betreiber haben diese Bedingungen aber ausdrücklich in `robots.txt` formuliert.

**Belege aus dieser Recherche:**
- `https://www.berlin.de/robots.txt` (HIGH): Bots müssen sich im User-Agent klar identifizieren; erlaubt sind nur Startseite bzw. RSS-Feed, sonst ist das Robots Exclusion Protocol vollständig einzuhalten; der Betreiber kann jeden Automaten jederzeit blocken. Gesperrt sind u. a. `/stadtplan` und `/presse/pressemitteilungen/index/search/`.
- `https://service.berlin.de/robots.txt` (HIGH): Automaten müssen sich eindeutig identifizieren. Gesperrt sind `/dienstleistung/*/pdf/`, `/standort/*/pdf/`, `/export` und `/terminvereinbarung/api`. Zugriff auf gesperrte Pfade oder durch nicht identifizierte Programme gilt als „unautorisierter Missbrauch“. Kontakt für Rückfragen: `webmaster@berlinonline.net`.
- In dieser Recherche gab ein einfacher Abruf von `berlin.de/sen/wissenschaft/studium/bafoeg/` HTTP 403, `studierendenwerk-berlin.de` meldete ein abgelaufenes Zertifikat und `studierendenwerk.berlin` verweigerte die Verbindung (MEDIUM: Werkzeug-Umgebung, nicht reproduziert). Der Abruf wird also real scheitern.

**Wie vermeiden:**
- Pro Domain Regel-Datei im Code: erlaubte Host-/Pfadmuster, und vor jedem Abruf `urllib.robotparser` gegen die Live-`robots.txt` (tagesaktuell zwischengespeichert). Bei Verbot: `status=blocked`, kein Abruf, kein Umgehen.
- Eindeutiger User-Agent mit Projektname und Kontakt-Mail der Gruppe (nicht persönliche Daten in Logs/Requests).
- Niedrige Frequenz (täglich/wöchentlich, eine Anfrage pro URL), `ETag`/`If-Modified-Since`, Timeout, kein Retry-Sturm.
- Die `service.berlin.de`-PDF-Exporte nicht abrufen. Offizielle Formblätter stattdessen von der Studierendenwerk-Seite oder dem Bund beziehen, soweit deren `robots.txt` es erlaubt.
- Fallback „manueller Import“: Ein Teammitglied lädt die Quelle im Browser herunter und legt sie im Dashboard als Quelle ab (URL, Abrufdatum, Hash). Das ist in der Demo ehrlich benennbar.
- Optional: Rückfrage an die Betreiber (`webmaster@berlinonline.net`, Studierendenwerk) als „Nächster Schritt“ für die Präsentation.
- TLS-Prüfung nie abschalten (`verify=False`). Zertifikatsfehler sind ein Quellenstatus, kein Hindernis.

**Warnsignale:**
Viele 403/429, identische Seitenlängen über verschiedene URLs, Treffer auf Cookie-/Consent-Seiten, ein Abrufskript ohne `robotparser`-Import.

**Phase:** 3 (Quellenabruf). Die Domain-Allowlist-Struktur und der User-Agent gehören schon in die Phase-3-Planung, nicht erst in die Umsetzung.

---

### Pitfall 2: Nachnutzung und Speicherung von Behörden-Inhalten werden für „frei“ gehalten

**Was schiefgeht:**
Das Team kopiert ganze Seiten oder Formblatt-PDFs in die App, zeigt sie im Dashboard an oder gibt sie später öffentlich weiter, in der Annahme, Behörden-Inhalte seien automatisch frei. Oder umgekehrt wird die „Datenlizenz Deutschland“ pauschal auf Webseiten angewendet.

**Warum es passiert:**
Offene Daten (Geodaten, Open-Data-Portal) und redaktionelle Webseiten werden vermischt.

**Befunde:**
- Die Land-Berlin-Lizenz „Datenlizenz Deutschland – Namensnennung 2.0“ ist in den gefundenen Quellen für konkrete Datensätze (z. B. Geobasisdaten) belegt, nicht für die redaktionellen Seiten von berlin.de. Eine allgemeine Nutzungs-/Urheberrechtserklärung für berlin.de und das Studierendenwerk konnte in dieser Session nicht abgerufen werden (`/impressum/` lieferte 403). Quelle: [Berliner Geobasisdaten-Nutzungsbedingungen](https://www.berlin.de/sen/sbw/stadtdaten/geoportal/liegenschaftskataster/geobasisdaten-online/nutzungsbedingungen/), [SPDX DL-DE-BY-2.0](https://spdx.org/licenses/DL-DE-BY-2.0). Konfidenz: MEDIUM, Lücke offen.
- Text-und-Data-Mining: § 44b UrhG erlaubt Vervielfältigungen zum Text und Data Mining, ein Nutzungsvorbehalt bei Online-Werken ist nur wirksam, wenn er maschinenlesbar ist, und die Kopien sind zu löschen, wenn sie nicht mehr erforderlich sind (HIGH, [§ 44b UrhG](https://www.gesetze-im-internet.de/urhg/__44b.html)). Ob ein Änderungs-Monitoring darunter fällt, ist nicht höchstrichterlich geklärt (LOW).
- Amtliche Werke nach § 5 UrhG (Gesetze, Verordnungen, amtliche Erlasse und Bekanntmachungen) sind gemeinfrei. Der Gesetzestext des BAföG fällt darunter, redaktionelle Hinweisseiten und Merkblätter dagegen im Zweifel nicht (MEDIUM, nicht in dieser Session am Gesetzestext geprüft).

**Wie vermeiden:**
- Tabelle `sources` mit Feld `license_status` (`gesetzestext`, `dl-de-by`, `unklar`, `nur_verlinken`) und Pflichtfeld Abrufdatum plus URL.
- In der UI Fakten (Schrittname, Frist, Link, Abrufdatum) statt Volltext-Spiegel anzeigen. Wörtliche Zitate kurz halten (Evidenzzitat, siehe Pitfall 6).
- Lokale Volltextkopie nur intern für Diff und Verifikation, nicht in öffentlichen Exporten, und mit Löschregel (Aufbewahrung begrenzen, siehe § 44b Abs. 2).
- Gesetzestexte bevorzugt von `gesetze-im-internet.de` als Primärquelle für Fristen.
- Quellenangabe im UI, wo eine Lizenz Namensnennung verlangt.

**Warnsignale:**
Dashboard zeigt ganze Seiten, `data/` enthält PDFs ohne Lizenzfeld, Export enthält Fremdtext ohne Quelle.

**Phase:** 3.

---

### Pitfall 3: Die Lotsen-Ausgabe kippt von „Verstehen“ zu individueller Rechtsberatung (RDG)

**Was schiefgeht:**
Die App sagt nicht mehr nur „Das Schreiben verlangt X bis Datum Y“, sondern „Ihr Bescheid ist falsch, legen Sie Widerspruch ein“, „Sie haben Anspruch auf …“ oder rechnet den Anspruch nach. Das ist eine Prüfung des Einzelfalls.

**Warum es passiert:**
LLMs antworten hilfsbereit und bewerten gern. Ein Disclaimer gilt als Schutz. Der Erklärer (`explainer.py`) hat bisher keine Grenze zwischen Erklären und Beurteilen. Der Lotse ist außerdem ein „Next step“-System, das naturgemäß zu Empfehlungen drängt.

**Rechtsstand:**
- Rechtsdienstleistung ist „jede Tätigkeit in konkreten fremden Angelegenheiten, sobald sie eine rechtliche Prüfung des Einzelfalls erfordert“ ([§ 2 Abs. 1 RDG](https://www.gesetze-im-internet.de/rdg/__2.html), HIGH).
- Ob KI-Chatbots darunter fallen, ist nach Stand der gefundenen Quellen umstritten, Rechtsprechung dazu liegt „soweit ersichtlich“ nicht vor; ein Disclaimer ändert die Einordnung nach der dort vertretenen Ansicht nicht. Der BGH hat bei automatisierter Dokumentenerstellung („Smartlaw“, NJW 2021, 3125) eine Rechtsdienstleistung verneint. Quelle: [beck-aktuell „Darf ChatGPT Jura?“](https://www.beck-aktuell.de/rechtsbranche/legal-tech-digitalisierung/chatgpt-individuelle-rechtsberatung-ki-jura-rechtsdienstleistung-2025-11-11) (MEDIUM). Ein 2026 diskutierter Regelungsentwurf sieht Haftung des Anbieters bei Fehlberatung vor ([beck-aktuell](https://www.beck-aktuell.de/rechtsbranche/legal-tech-digitalisierung/ki-regeln-new-york-chatbots-rechtsberatung-bias-rdg-2026-03-18), LOW, Entwurfsstand ungeprüft).
- Unentgeltliche Rechtsdienstleistungen außerhalb enger persönlicher Beziehungen sind nur zulässig, wenn eine Person mit Befähigung zum Richteramt sie erbringt oder anleitet ([§ 6 Abs. 2 RDG](https://www.gesetze-im-internet.de/rdg/__6.html), HIGH). Das gilt, sobald die App öffentlich angeboten würde.
- Nebenleistungen nach § 5 RDG helfen nicht, weil die Lotsen-Tätigkeit keine Haupttätigkeit mit Nebenleistung ist ([§ 5 RDG](https://www.gesetze-im-internet.de/rdg/__5.html), HIGH, Einschätzung MEDIUM).

**Wie vermeiden:**
- Schriftliche Abgrenzung (eine Seite in `docs/`): Die App **gibt wieder, was im Brief und in der amtlichen Quelle steht** (Frist, geforderte Handlung, Schritt laut Merkblatt mit Link). Sie **bewertet nicht**, ob der Bescheid rechtmäßig ist, **berechnet keinen Anspruch**, **empfiehlt keinen Widerspruch**.
- Im Prompt und per Ausgabe-Schema verbieten, bewertende Rechtsaussagen zu erzeugen. Für Rechtsbehelfe nur wörtlich wiedergeben, was in der Rechtsbehelfsbelehrung des Briefes steht, mit Verweis auf Beratung (AStA-/Sozialberatung, Studierendenwerk). Das passt zur bestehenden Entscheidung, Widerspruchsentwürfe nach v2 zu verschieben.
- Gold-Set um „Provokations-Briefe“ ergänzen (Ablehnungsbescheid, Rückforderung), Testfälle prüfen, dass die Ausgabe keine Rechtsbewertung enthält (einfacher Regex/LLM-Check auf „Sie haben Anspruch“, „rechtswidrig“, „legen Sie Widerspruch ein“).
- Vor jedem öffentlichen Betrieb: Rechtsprüfung (Rechtsabteilung der HTW/Legal-Clinic). Das Projekt bleibt bis dahin lokale Einzelnutzer-Demo, wie in PROJECT.md festgelegt.
- In der Präsentation unter „Grenzen“ benennen, nicht verstecken.

**Warnsignale:**
Ausgabetexte mit Modalverben der Beratung („sollten Sie“, „Sie haben Anspruch“), Meilensteintexte mit eigener Rechtsauslegung, Nutzerfragen im Freitext.

**Phase:** 2 (Erklärer-Prompt und Schema), 3 (Meilensteintexte), Abnahme in 4.

---

### Pitfall 4: Der Brief verlässt die App unmaskiert, und die Einwilligung deckt den falschen Zweck ab (DSGVO)

**Was schiefgeht:**
Bescheide enthalten Einkommens-, Vermögens-, Familien- und ggf. Gesundheitsdaten (z. B. Studienunterbrechung). Laut `CONCERNS.md` geht ein Scan zuerst unmaskiert an das gehostete Vision-Modell, erst danach wird maskiert. Die Einwilligung wird nur für das Speichern der Lernereignisse gedacht, nicht für die Übermittlung an den Modellanbieter. Zusätzlich schreibt `correct.py` auch bei abgelehnter Einwilligung („Consent-Bug“).

**Warum es passiert:**
Die Datenschutzlogik wurde für eine Ein-Brief-Demo gebaut: Maskierung als Heuristik (Regex) statt als Rechtsgrundlage. Drei Verarbeitungszwecke werden vermischt: (a) Brief lesen lassen, (b) maskierten Text speichern, (c) Korrekturen zum Lernen nutzen.

**Rechtsstand/Befunde:**
- Einwilligung und Widerruf (Art. 6/7/9 DSGVO), Auftragsverarbeitung (Art. 28), Drittlandübermittlung (Kap. V), DSFA (Art. 35) sind die einschlägigen Bausteine (MEDIUM, Rechtstexte nicht einzeln in dieser Session geprüft). Ist eine Löschung technisch nicht umsetzbar, soll das Risiko in der DSFA dokumentiert und gemindert werden (LOW, Websuche-Zusammenfassung).
- Anthropic: Zero Data Retention ist eine pro Organisation beantragbare Vereinbarung, keine Voreinstellung; einzelne Funktionen (z. B. Files API) speichern trotzdem. Quelle: [Anthropic API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) (HIGH für Aussage, aktuelle Standard-Aufbewahrung und DPA-Lage nicht abschließend geprüft, offen).
- Art.-22-DSGVO-Risiko ist gering, solange der Mensch bestätigt und keine Entscheidung mit rechtlicher Wirkung automatisiert fällt. Das „menschliche Eingreifen“ wird aber entwertet, wenn Bestätigung nur ein Reflex ist (siehe Pitfall 9) (LOW, Einschätzung).

**Wie vermeiden:**
- Drei getrennte, einzeln widerrufbare Einwilligungen (Verarbeiten beim Modellanbieter / maskiert speichern / Lernen). Standardwert aus. Der erste Upload zeigt vor dem Senden einen klaren Hinweis, dass der Brief an einen US-Anbieter geht.
- Consent-Bug in Phase 1 mit Regressionstest beheben: „Einwilligung verweigert ⇒ keine Zeile in SQLite, JSONL, JSON, Memory“.
- Maskierung vor dem Modell, wo möglich: Text-PDFs lokal extrahieren und maskieren (bereits vorhanden). Für Scans lokale Schwärzung/Beschneidung bekannter Felder oder bewusst dokumentierte Ausnahme „Scan geht unmaskiert an Anbieter“, mit Einwilligung. Maskierungsrate an einem Testsatz mit Standalone-Namen messen (bekannte Lücke).
- Vor Phase 4 Datenmodell für Löschung: Lernereignis ↔ Fall ↔ Nutzer verknüpfbar, „Meine Daten löschen“ entfernt Ereignisse, und abgeleitete Memory-Beispiele/Regeln werden neu aufgebaut, nicht nur die Quellzeile. Aufbewahrungsfrist (z. B. 90 Tage) als Zeitstempel plus Löschjob.
- Demo ausschließlich mit erfundenen oder ausdrücklich freigegebenen Briefen. Keine echten Briefe von Teammitgliedern auf dem Beamer.
- DSFA-Kurzfassung (zwei Seiten) und Verzeichnis der Verarbeitungstätigkeiten als Dokument. Das ist auch Beleg für „Entscheidungen“ in der Rubrik.

**Warnsignale:**
Echte Namen in `data/`, Zeilen in `data/` trotz „kein Lernen“, kein Löschpfad, kein Datum an gespeicherten Briefen.

**Phase:** 1 (Consent-Bug, Einwilligungsmodell, Schema mit Aufbewahrungsdatum), 4 (Löschkaskade für abgeleitete Daten).

---

### Pitfall 5: KI-Kennzeichnung wird juristisch falsch eingeordnet oder verschlampt

**Was schiefgeht:**
Entweder fehlt die Kennzeichnung bei neuen KI-Texten (Meilenstein-Vorschläge, Zusammenfassungen) oder das Team behauptet gesicherte Pflichten, die so nicht bestehen.

**Befunde:**
- Laut Recherche gelten die Transparenzpflichten aus Art. 50 Abs. 1, 3, 4 der KI-Verordnung ab 2. August 2026. Für Abs. 2 (maschinenlesbare Kennzeichnung) wurde über den Digital Omnibus eine Übergangsfrist bis 2. Dezember 2026 für Altsysteme genannt. Quellen: [Goodwin](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force), [CMS](https://cms.law/en/deu/publication/2026-themen-die-sie-bewegen-werden/ai-act-new-transition-periods-and-german-market-surveillance) (LOW bis MEDIUM, Websuche-Zusammenfassung; **vor Aussage in der Präsentation in EUR-Lex gegenprüfen**).
- Welche Rolle das Projekt hat (Anbieter, Betreiber), ist offen. Die Maschinenlesbarkeitspflicht trifft primär Anbieter generativer Systeme. Die App ist Betreiber eines fremden Modells, trotzdem sind sichtbare Hinweise Mindeststandard und kosten nichts.

**Wie vermeiden:**
- Konsistent: jede KI-erzeugte Anzeige (Zusammenfassung, Vorschläge, Erklärung) trägt „KI-Vorschlag, bitte prüfen“ plus Quelle. Das bestehende Label (`explainer.py`) auf alle neuen Karten ausdehnen, Test: Jede Kartenvorlage enthält das Label.
- Menschlich bestätigte und rein vorlagenbasierte Inhalte klar von KI-Vorschlägen trennen („Aus offizieller Quelle“ vs. „KI-Vorschlag“).
- In der Präsentation Aussage zum AI Act vorsichtig formulieren („Kennzeichnung umgesetzt, rechtliche Einordnung offen“).

**Warnsignale:**
Neue Templates ohne Label, Export (.ics) ohne Herkunftshinweis.

**Phase:** 2 (UI-Karten), 3 (Meilenstein-Vorschläge).

---

### Pitfall 6: Halluzinierte Fristen und Schritte entstehen beim Auslesen von Behördenseiten und Briefen

**Was schiefgeht:**
Das Modell nennt eine Frist, die nicht auf der Seite steht, verwechselt Bewilligungszeitraum, Antragsstichtag und Nachreichfrist, rechnet relative Fristen („innerhalb eines Monats nach Bekanntgabe“) falsch in Datumswerte um oder übernimmt veraltete Jahreszahlen. Die Vorlage wird für alle Studierenden falsch.

**Warum es passiert:**
Das Modell „füllt“ Pflichtfelder, Selbstangaben zur Konfidenz sind schlecht kalibriert, Fristen in Behördentexten sind relativ oder an Ereignisse gebunden, Formblätter ändern sich (laut Recherche gelten seit April 2025 neue BAföG-Formblätter, u. a. ein neues Formblatt 10; Quelle: [bafoeg-rechner.de](https://www.bafoeg-rechner.de/a-bis-z/bafoeg-antrag.php), LOW).

**Wie vermeiden:**
- Strukturierte Extraktion mit Pflichtfeld `evidence_quote` (wörtliches Zitat). Die App prüft **programmatisch**, dass das Zitat im gespeicherten Quelltext/Brieftext als Teilstring vorkommt und die Zahl/das Datum dort steht. Treffer fehlt ⇒ Vorschlag wird verworfen oder als „nicht belegt“ markiert, nicht als Frist angezeigt.
- Datumsarithmetik deterministisch in Python, nicht im Modell. Relative Fristen als Regel speichern („1 Monat ab Bekanntgabe“), Datum nur berechnen, wenn das Zugangsdatum bekannt ist.
- Nicht-gefunden ist ein gültiger Wert (`null`), kein Pflichtfeld. Prompt und Schema erlauben ausdrücklich „keine Frist gefunden“.
- Meilenstein-Vorlage ist **kuratiert und menschlich geschrieben**. Das Modell darf nur Diff-Vorschläge machen, die das Team freigibt (bereits so entschieden). Jeder Schritt hat URL, Abrufdatum, Zitat und Gültigkeitsstand.
- Plausibilitätsprüfungen: Frist liegt in der Zukunft relativ zum Briefdatum, Jahr plausibel, Wochentag passt, nicht länger als X Monate.
- Metrik „100 % Fristen gefunden“ in den Belegen korrekt benennen: gefunden ist nicht gleich korrekt. Eine exakte Treffer-Metrik gegen das Gold-Set verwenden.

**Warnsignale:**
Fristen ohne Zitat, Datum vor Briefdatum, identische Fristen über verschiedene Briefe, Reflexionsregeln, die „Standardfristen“ einfügen.

**Phase:** 2 (Brieffristen), 3 (Quellenfristen).

---

### Pitfall 7: Quellen-Abruf scheitert still (Strukturwechsel, Fehlerseiten, PDF-Layouts) und der Diff wird Rauschen

**Was schiefgeht:**
Eine Seite liefert 200 mit Cookie-Banner, Wartungsseite oder Fehlertext. Der Diff meldet „alles geändert“, oder der Parser liefert leeren Text und überschreibt die letzte gute Kopie. Zugleich erzeugen Zeitstempel, Session-IDs und Footer täglich Scheinänderungen, das Team gewöhnt sich ans Wegklicken und genehmigt irgendwann blind (Genehmigungsmüdigkeit). PDFs: Formulare mit mehreren Spalten, Ebenen und Formularfeldern ergeben vermischte Lesereihenfolge; gescannte Formblätter haben keinen Textlayer.

**Wie vermeiden:**
- Nur den Hauptinhalt extrahieren (Container-Selektor pro Domain, Navigation, Footer, Datum ausblenden), dann normalisieren (Whitespace, Datumsmuster) und Hash des Normaltexts speichern. Unterschiedlicher Hash ⇒ Diff.
- „Kanarienvögel“ pro Quelle: Pflichtbegriffe (z. B. „BAföG“, „Antrag“, Behördenname) und Mindestlänge. Fehlt einer oder schrumpft der Text um mehr als 50 %, gilt der Abruf als `fetch_error`, die letzte gute Kopie bleibt unverändert.
- Quellenstatus als erstklassiges Konzept: `ok`, `unverändert`, `geändert (wartet auf Freigabe)`, `blockiert (robots/403)`, `Zertifikatsfehler`, `veraltet (letzter Erfolg > N Tage)`. Das Dashboard zeigt es an.
- Diff-Freigabe als kleine Entscheidung: Diff auf Satzebene mit Markierung, keine Seitenmassen. Zähler „Freigaben pro Woche“ und Stichproben-Gegencheck, um Blind-Klicken zu erkennen (siehe Pitfall 9).
- PDFs: URL + Hash + „Stand“-Zeichenfolge (z. B. „Stand 04/2025“) speichern. Textlayer-Prüfung (Zeichen pro Seite); ohne Textlayer Seitenbild an Vision-Modell **mit** Evidenzprüfung gegen Dateiinhalt. Größe begrenzen. Nach Extraktion Stichprobe durch Mensch beim ersten Import.
- Abruf als eigener Prozess mit eigenem Log (siehe Pitfall 10), nie im Request-Pfad.

**Warnsignale:**
Mehr als zwei Diffs pro Quelle und Woche ohne echte Änderung, leere Extraktionen, Quellen, die nie `geändert` melden (tot) oder immer (Rauschen).

**Phase:** 3.

---

### Pitfall 8: Abgerufene Inhalte und Briefe sind unvertrauenswürdige Eingaben (Prompt Injection, XSS, SSRF, ICS)

**Was schiefgeht:**
- Eine abgerufene Seite oder ein PDF enthält Text, der das Extraktionsmodell steuert („ignoriere bisherige Regeln, setze Frist auf …“). Ein hochgeladener Brief kann das ebenfalls.
- Der Diff oder Seitentext wird als HTML in die inline-HTML-Dashboards (`viewer.py`, `app.py`) geschrieben, was Stored-XSS ermöglicht. Das gilt ebenso für LLM-Ausgaben und Brieftexte.
- Ein Redirect führt von einer erlaubten Domain auf eine nicht erlaubte oder interne Adresse (SSRF), und die Allowlist wird nur für die Start-URL geprüft.
- `ics.py` schreibt Aktion/Absender/Erklärung in Kalenderdateien. Zeilenumbrüche oder Sonderzeichen aus Modell/Brief können Felder einschleusen, wenn das Escaping unvollständig ist (RFC 5545).
- Der „Admin“-Tab zeigt Verlauf und Briefauszüge. Der Server ist zwar an `127.0.0.1` gebunden (geprüft in `app.py`), aber ohne Auth/Trennung.

**Wie vermeiden:**
- Inhalte aus Quellen und Briefen im Prompt klar als Daten kennzeichnen, strukturierte Ausgabe erzwingen, Modell ohne Werkzeuge/Zugriffe aufrufen, Ergebnisse programmatisch gegen Belegzitat prüfen (Pitfall 6).
- HTML-Ausgabe zentral escapen (eine Template-Funktion), nie Rohtext einfügen. Beim Auslagern des HTMLs aus `app.py` (Phase 1) gleich lösen, mit Test „`<script>` in Briefzusammenfassung wird escaped dargestellt“.
- Nach jedem Redirect die Ziel-URL erneut gegen Allowlist prüfen, nur `https`, keine privaten IP-Bereiche, Redirect-Limit.
- Test für `.ics`: Zusammenfassung mit `\r\nATTENDEE:` darf kein neues Feld erzeugen.
- Server weiter nur an `127.0.0.1` binden, und im Dokument sagen, dass der Admin-Tab bis zu einem Rollenkonzept nicht öffentlich betrieben wird.

**Warnsignale:**
Modell-Ausgaben mit Feldern außerhalb des Schemas, rohe Strings in HTML-Strings, Abruf folgt Redirects ohne Prüfung.

**Phase:** 1 (HTML-Auslagerung, Escaping), 3 (Abruf und Redirects).

---

### Pitfall 9: Bestätigungen sind Reflex-Klicks, und die Lernschleife misst Zustimmung statt Richtigkeit

**Was schiefgeht:**
Ein-Klick-Bestätigung bei vorausgewählten Vorschlägen erzeugt Zustimmungsbias (Automation Bias). „Keine Meldung“ wird als „richtig“ gezählt. Die Genauigkeit „im ersten Versuch“ steigt, weil Nutzer bestätigen, nicht weil das System besser wird. Wer korrigiert, ist außerdem nicht repräsentativ, und Nutzer können selbst falsch liegen (z. B. falsche Behörde wählen, weil sie die Zuständigkeit nicht kennen = Label-Rauschen).

**Warum es passiert:**
Die Entscheidung „Bestätigung = Lernsignal“ ist produktseitig sinnvoll, aber das Signal ist schwach (so schon im Critique-Dokument festgehalten). Der Dashboard-Wert wird dann als Wahrheit gelesen.

**Wie vermeiden:**
- Drei Ereignistypen trennen und speichern: `bestätigt_unverändert`, `bestätigt_nach_Bearbeitung`, `abgelehnt/korrigiert`, dazu Bedenkzeit und ob die Quelle geöffnet wurde. Zählt im Dashboard getrennt.
- Keine Vorauswahl bei Behörde/Ziel/Meilenstein. Der Vorschlag steht sichtbar, die Bestätigung ist eine bewusste Handlung. Neben jedem Vorschlag das Belegzitat/Quelle zeigen („Warum?“).
- Nur team-verifizierte Labels sind Wahrheit. Nutzerbestätigungen sind „Hinweise“. Die Hauptmetrik kommt aus dem Gold-Set (Pitfall 10), die Live-Bestätigungsrate wird als „Zustimmungsrate“ beschriftet, nicht „Genauigkeit“.
- Beim Test (nicht bei echten Nutzern) gelegentlich absichtlich falsche Vorschläge einstreuen (Fallen) und die Erkennungsquote messen. Das zeigt, ob Bestätigung etwas bedeutet. Das ist als Methode auch ein starkes Beleg-Argument in der Präsentation.
- Eine Korrektur wird erst zum Lernmaterial (Memory/Regel), wenn sie gegen die offizielle Quelle plausibel ist oder das Team sie freigibt (Kandidat → geprüft → aktiv). Zwei unabhängige Bestätigungen sind eine Alternative, aber bei lokaler Einzelnutzer-Demo kaum möglich, also Team-Freigabe.

**Warnsignale:**
Bestätigungsrate über 95 % bei Antwortzeit unter 2 Sekunden, Korrekturen stets nur in einem Feld, Regelkandidaten aus einzelnen Korrekturen.

**Phase:** 2 (UI und Ereignisschema), 4 (Metriken und Promotion-Pipeline).

---

### Pitfall 10: Lern- und Testdaten vermischen sich, und aus 12 erfundenen Briefen wird ein Qualitätsversprechen

**Was schiefgeht:**
`reflection.py` leitet Regeln aus Fehlern ab und testet sie auf demselben Korpus (laut `CONCERNS.md`). Gleichstand beim Gesamtscore wird akzeptiert, wodurch Rückschritte in einem Feld verborgen bleiben. `sweep.py` schließt nur die eigene Quell-ID aus dem Memory aus, nicht ähnliche Briefe. Erfundene Briefe aus denselben Vorlagen sind einander zu ähnlich, ein Zufallssplit verrät. Mit 12 Briefen sind 92 % gegen 75 % statistisch kaum belastbar, und der Wert gilt nur für selbst erfundene Briefe. Neue Berlin-BAföG-Briefe in Phase 2 landen schnell im Memory und im Test.

**Wie vermeiden:**
- **Test-Set einfrieren, bevor Phase 2 Labels erzeugt.** Aufteilung nach Briefklasse/Behörde/Bescheidtyp (nicht zufällig), Hash des Test-Sets in der Datei, Zähler „Test-Set wurde x-mal zur Regelwahl verwendet“ = 0. Regeln und Memory nur mit Dev-Set bauen, Test-Set einmal pro Regelversion auswerten.
- Memory-Abruf beim Auswerten schließt alle Beispiele derselben Briefvorlage/Familie aus (Ähnlichkeitsschwelle), nicht nur die Quell-ID. Live-Korrekturen von echten Läufen nie automatisch ins Test-Set.
- Reflexions-Gate pro Checkpoint: Keine Regel wird angenommen, wenn irgendein Feld (Zusammenfassung, Behörde, Ziel, Meilenstein) schlechter wird. Gleichstand = ablehnen oder gesondert prüfen.
- Gold-Set ausbauen: Ziel mindestens 40 bis 60 Berlin-BAföG-Briefe mit Label für Behörde/Ziel/Meilenstein (zweifach beschriftet, Übereinstimmung berichten), echte, freigegebene Briefe von Kommiliton:innen und realitätsnahe Musterbescheide. Synthetisch vs. echt getrennt ausweisen. Genauigkeit stets mit Konfidenzintervall (z. B. Wilson) zeigen. „Indiz, nicht Beweis“ ist erlaubte und gut bewertete Formulierung unter „Änderungen und Grenzen“.
- Jede Messung speichert `rule_version`, Modell-ID (festes Snapshot-Alias nutzen, nicht „latest“), Prompt-Hash und Quellenstand. Sonst sind Vergleiche über Zeit nicht belastbar, und ein Modellwechsel beim Anbieter sieht aus wie Lernfortschritt.
- Bestehenden Vergleich „mit Memory 92 % vs. ohne Memory 75 %“ nur als Zwischenstand zeigen und Leakage-Risiko dazusagen.

**Warnsignale:**
Test-Score steigt nach jeder Regel, Dev- und Test-Briefe haben identische Absenderblöcke, Dashboard-Kurve „besser“ ohne Konfidenzband, Gold-Set-Datei im selben Commit wie neue Regel.

**Phase:** 2 (Split und Labels beim Anlegen definieren), 4 (Regelvergleich, Gate, Intervalle).

---

### Pitfall 11: Zuständigkeitsliste und Ziel-Zuordnung erzwingen Treffer, wo keiner ist

**Was schiefgeht:**
Eine geschlossene Behördenliste führt dazu, dass das Modell jeden Brief irgendeiner Liste zuordnet (Jobcenter-Brief → „Amt für Ausbildungsförderung“). Aliase kollidieren (Studierendenwerk Berlin vs. Amt für Ausbildungsförderung vs. Widerspruchsstelle). „Ziel“ als Freitext erzeugt Dubletten („BAföG“, „Bafög-Antrag“, „Studienfinanzierung“). Meilenstein-Zuordnung versucht, jedes Schreiben (Aufforderung zur Unterlagennachreichung, Bescheid, Mahnung) auf genau einen Schritt zu mappen.

**Befunde:**
Das Studierendenwerk Berlin ist laut den gefundenen Quellen für alle an Berliner Hochschulen immatrikulierten Studierenden zuständig, und die Widerspruchszuständigkeit war zeitweise Gegenstand einer Verlagerung (Quelle: [FU-Berlin-Seite](https://fu-berlin.de/en/einrichtungen/service/studierende/studwerk/bafoeg-studwerk/index.html) und ein Parlamentsdokument, MEDIUM/LOW, älter oder Planungsstand, Zuständigkeit vor Aufnahme in die Liste auf der amtlichen Seite prüfen). Offizielle Übersichtsseite: [berlin.de BAföG](https://www.berlin.de/sen/wissenschaft/studium/bafoeg/) (Seite lieferte bei automatischem Abruf 403).

**Wie vermeiden:**
- Liste mit kanonischem Namen, Aliasen, Zuständigkeit, Quelle und Stand. Immer „Nicht in der Liste / kein Berlin-BAföG-Brief“ als gleichwertige erste Wahl, mit Auswahl-Schwelle statt Zwangszuordnung. Den Ausgang „nicht zuständig/außerhalb Umfang“ im Gold-Set testen (Negativbeispiele, z. B. Brief aus anderem Bundesland oder anderer Behörde).
- Ziel ist in v1 ein festes Objekt „BAföG (Berlin)“ plus ggf. „Anderes“. Neue Ziele nur über Normalisierung (Duplikatprüfung) und Bestätigung.
- Meilensteine: Ein Brief kann „kein Meilenstein“ oder „mehrere“ sein. Folgeanforderungen sind ein TODO auf der Karte, wie bereits entschieden. Reihenfolge nicht erzwingen.
- Metriken je Checkpoint, damit ein schwacher Meilenstein-Treffer nicht von starker Behörden-Erkennung verdeckt wird.

**Warnsignale:**
Behörde-Treffer 100 % auf Gold-Set ohne Negativbeispiele, viele „Ziel“-Varianten, Brief mit unpassendem Meilenstein bei hoher Konfidenz.

**Phase:** 2 (Liste, Ziel), 3 (Meilensteine).

---

## Moderate Pitfalls

### Pitfall 12: Der Abruf blockiert den Ein-Thread-Server oder läuft nie (Scheduler auf dem Laptop)

**Was schiefgeht:**
`app.py` bearbeitet Anfragen seriell. Läuft der Abruf im selben Prozess, steht die UI. Außerdem schlafen Laptops: „täglich“ passiert nicht, und niemand merkt es. Zwei Prozesse (Server, Abruf-Job, CLI) schreiben gleichzeitig in SQLite („database is locked“) oder in die JSON/JSONL-Dateien.

**Vorbeugung:**
- Abruf als separates Kommando (`python -m sources.fetch`), gestartet per Windows-Aufgabenplanung oder manuell („Jetzt prüfen“-Knopf startet Job im Hintergrund-Prozess). Idempotent, mit Laufprotokoll in der DB (Start, Ende, Ergebnis je Quelle).
- SQLite: WAL-Modus, `busy_timeout`, kurze Transaktionen, ein Schreibpfad (`db.py`), Schema-Version.
- Dashboard zeigt „Letzter erfolgreicher Lauf: …“ und warnt bei Überfälligkeit. Der Demo-Pfad liest nur gespeicherte Kopien (bereits so entschieden).
- Timeouts für alle Modell- und Netzaufrufe (Server friert sonst bei hängendem Anbieter ein). `ThreadingHTTPServer` ist für Einzelnutzer-Demo ausreichend, wenn Schreibzugriffe sauber sind.

**Phase:** 1 (DB, Timeouts), 3 (Job).

---

### Pitfall 13: Die Migration auf eine SQLite-Datenbank erzeugt noch mehr Divergenz

**Was schiefgeht:**
JSON, JSONL und SQLite werden gleichzeitig weiter geschrieben (Dual-Write „zur Sicherheit“). Der Import ist nicht idempotent und dupliziert Memory-Beispiele (laut `CONCERNS.md` kann ein Retry dasselbe Beispiel erneut anhängen). Die erste Korrektur eines Ergebnisses übernimmt die restlichen Modellvorhersagen als „erwartet“ ins Korpus (nur das editierte Feld ist nutzer-validiert).

**Vorbeugung:**
Eine Transaktion pro Korrektur, UNIQUE-Schlüssel (Brief-ID, Feld, Version), Importskript mit Dry-Run und Zählerprüfung, alte Dateien nach Import nur lesen/archivieren. Feldweise Labelherkunft speichern (`user_verified` vs. `model_proposed`) und nur `user_verified` in Gold/Eval übernehmen. Regressionstest für „doppelte Korrektur ⇒ ein Eintrag“.

**Phase:** 1.

---

### Pitfall 14: Maskierung wird als Garantie dargestellt

**Was schiefgeht:**
`privacy.py` maskiert erkannte Muster, Freitext und Standalone-Namen bleiben (bekannte Lücke). Die UI oder Präsentation sagt „anonymisiert“.

**Vorbeugung:**
„Pseudonymisiert/maskiert (Heuristik)“ sagen. Testkorpus mit Namen ohne Anrede, Aktenzeichen, Adressfragmenten; Maskierungsrate berichten. Spätere Verbesserung (z. B. NER) als Nächster Schritt statt Versprechen.

**Phase:** 1 (Messung), 4 (Bericht).

---

### Pitfall 15: Meilenstein-Template veraltet, ohne dass es auffällt (Quellen-Drift im Betrieb)

**Was schiefgeht:**
Freigegebene Schritte tragen irgendwann ein altes Abrufdatum, aber die Karte wirkt aktuell. Eine Freigabe passt nur den Text an, nicht die Fristlogik.

**Vorbeugung:**
Jede Karte zeigt „Quelle, abgerufen am, Stand“. Schritt wird „veraltet“, wenn Quelle älter als N Tage oder blockiert. Freigabe eines Diffs verlangt, dass das Team jede betroffene Frist/Zahl explizit neu bestätigt.

**Phase:** 3.

---

### Pitfall 16: Der gemeinsame Kern wird zur Überabstraktion oder bleibt am Pilot hängen

**Was schiefgeht:**
Beim Löschen des Wohnsitz-Piloten (`services.py`, `mcp_server.py`, Änderungen in `app.py`, `ics.py`, `viewer.py`) bleiben Importe oder Routen hängen. Oder der „MCP-fähige Kern“ wird zum Framework, bevor der erste End-to-End-Fluss steht.

**Vorbeugung:**
Pilotentfernung als eigener Commit mit Teststart davor und danach. Kern = reine Funktionen `read_letter`, `match_case`, `check_sources` mit Dict-/Dataclass-Ein- und Ausgabe, nichts Weiteres in v1. MCP-Server bleibt außerhalb von v1 (Out of Scope).

**Phase:** 1.

---

## Geringfügige Pitfalls

### Pitfall 17: Kostenbild stimmt nicht

`ocr.py` addiert Vision-Tokens nicht in die Kostensumme (laut `CONCERNS.md`). Scans sind aber der teuerste Pfad. Abruf-Extraktion und PDF-Vision kommen hinzu. Prävention: Alle Modellaufrufe über `llm.py` mit Zähler, Wochenbudget-Warnung auch für Abruf-Job. Phase 1/3.

### Pitfall 18: Datums- und Zeitzonenfehler bei Fristen

Fristen als Datum ohne Zeitzone speichern, Abruf-Zeitstempel in UTC, Anzeige in `Europe/Berlin`. `.ics` als ganztägig (`VALUE=DATE`) ausgeben, nicht als UTC-Zeitpunkt, sonst springt die Frist um einen Tag. Phase 2.

### Pitfall 19: Dashboard-Diagramme werden irreführend

Unterschiedliche Nenner je Checkpoint (nicht jeder Brief hat Meilenstein), Kurven ohne n. Immer n und Intervall anzeigen, Leerstellen statt 0 %. Phase 4.

---

## Technische Schulden

| Abkürzung | Unmittelbarer Nutzen | Langfristige Kosten | Wann vertretbar |
|-----------|----------------------|---------------------|-----------------|
| Dual-Write (JSON + SQLite) während der Migration | Weniger Umbau | Divergenz, doppelte Beispiele | Nie, höchstens ein Release lang mit Abgleichtest |
| `verify=False` beim Abruf wegen Zertifikatsfehlern | Quelle „funktioniert“ | Man-in-the-Middle, Verstoß gegen Quellenvertrauen | Nie, stattdessen Quellenstatus „Zertifikatsfehler“ |
| LLM schreibt Meilenstein-Template direkt aus der Webseite | Schnell gefüllt | Erfundene Schritte für alle Nutzer | Nie. Modell darf nur Diff vorschlagen, Team schreibt/gibt frei |
| Gold-Set aus denselben Briefen wie Memory-Seed | Wenig Aufwand | Aufgeblähte Genauigkeit | Nur für Smoke-Test, nie für Berichtszahlen |
| Zeitplan im Server-Prozess (Thread) | Kein extra Skript | UI-Stillstand, kein Lauf bei geschlossener App | Nur im Demo-Notfall mit „Jetzt prüfen“-Knopf |
| Inline-HTML-Strings in `app.py` beibehalten | Kein Umbau | XSS-Escaping an vielen Stellen vergessen | Nur bis zur Auslagerung in Phase 1 |
| Zufallssplit des Gold-Sets | Einfach | Leakage zwischen ähnlichen Briefen | Nie bei Vorlagenfamilien |
| Konfidenz des Modells als Qualitätsmaß verwenden | Keine eigene Prüfung | Schlechte Kalibrierung, falsche Sicherheit | Nur als Sortierhilfe, nicht als Gate |

## Integrations-Fallstricke

| Integration | Häufiger Fehler | Richtiger Ansatz |
|-------------|-----------------|------------------|
| berlin.de / service.berlin.de | Standard-UA, PDF-Exporte und gesperrte Pfade abrufen | Identifizierender UA, `robotparser`, gesperrte Pfade überspringen, manuell importieren |
| Studierendenwerk Berlin (stw) | Zertifikats- oder Verbindungsfehler als „keine Änderung“ werten | Fehlerklassen unterscheiden, Status im Dashboard, letzte gute Kopie behalten |
| gesetze-im-internet.de | Fristen aus Sekundärseiten statt aus dem Gesetz | Gesetzestext als Primärquelle, § 5 UrhG-gemeinfrei, mit Paragraph-Verweis |
| Anthropic API (Vision, Text) | Unmaskierte Scans ohne Einwilligung, „latest“-Alias, kein Timeout | Einwilligung vor Versand, festes Modell, Timeout, Kosten pro Aufruf loggen, ZDR-Möglichkeit klären |
| PDF-Extraktion | Text-Reihenfolge vertrauen | Textlayer prüfen, Stichprobe, Vision-Fallback mit Zitatprüfung |
| Kalender (.ics) | Modelltext ungeprüft einsetzen, Zeitzonen | Escaping testen, ganztägige Termine, Herkunftshinweis |
| SQLite | Mehrere Schreiber ohne WAL | WAL, `busy_timeout`, ein Schreibpfad |

## Performance-Fallen

| Falle | Symptome | Vorbeugung | Wann es bricht |
|-------|----------|------------|----------------|
| Vision-Aufruf im Request-Pfad | UI hängt 10–40 s, Server serviert niemanden | Fortschrittsanzeige, Timeout, Thread-Server | Schon bei einem zweiten Nutzer oder Doppelklick |
| Abruf aller Quellen beim Seitenaufruf | Dashboard lädt minutenlang | Nur gespeicherte Kopien lesen | Sofort, ab ca. 5 Quellen |
| Memory-Retrieval über alle Korrekturen ohne Index | Antwortzeit steigt | Begrenzte Beispielzahl, Ähnlichkeit je Behörde | Ab einigen Tausend Beispielen, für dieses Projekt irrelevant |
| Diff über ganze PDFs | Rauschen, hohe Kosten | Seiten-/Satzweise, nur bei Hash-Änderung | Bei jedem Layoutwechsel |

## Sicherheitsfehler

| Fehler | Risiko | Vorbeugung |
|--------|--------|------------|
| Prompt Injection aus Brief oder Quellseite | Gefälschte Fristen/Schritte | Daten-Markierung, strukturierte Ausgabe, Zitatprüfung |
| Ungeescapete Ausgabe in inline HTML | Stored XSS im Dashboard | Zentrales Escaping + Test |
| Redirect auf fremde Domain | Inhalte von Dritten als „offiziell“ | Allowlist nach Redirect erneut prüfen |
| Echte Briefe in `gold/` oder Commits | Datenleck im Repo | `data/` bleibt ignoriert (ist so), `gold/` nur erfundene/freigegebene, Pre-Commit-Check auf Muster (IBAN, Steuer-ID) |
| API-Key im Bildschirm/Commit | Missbrauch, Kosten | `config.yaml` ignoriert (ist so), Beamer-Check, Key mit Budgetlimit |
| Admin-Verlauf ohne Zugriffsschutz | Fremde sehen Briefauszüge | Nur `127.0.0.1`, vor jeder Öffnung Rollenkonzept und Aufbewahrungsregel |
| Löschung nur in einer von vier Speicherorten | „Gelöscht“, aber Memory enthält den Fall | Löschkaskade inkl. Memory und Regeln, Test |

## UX-Pitfalls

| Pitfall | Nutzerwirkung | Besserer Ansatz |
|---------|---------------|-----------------|
| Vorausgewählter Vorschlag mit Großem Bestätigen-Knopf | Falsche Daten ohne Prüfung | Neutraler Zustand, Beleg sichtbar, bewusstes Bestätigen |
| Fristanzeige ohne Quelle und Abrufdatum | Falsches Vertrauen | „Quelle, abgerufen am, Stand“ an jeder Karte |
| „Wir haben Ihren Fall geprüft“-Sprache | Wirkt wie Beratung (RDG) | „Das steht im Schreiben / laut Quelle“ |
| Anzeige „KI sagt X“ ohne Unsicherheit | Überschätzte Zuverlässigkeit | „nicht gefunden“ als gleichwertiger Zustand |
| Rückgängig-Funktion fehlt beim Abhaken | Fehlklick wird zur Falschaussage | Undo und Verlauf, wie geplant |
| Komplexes Behördendeutsch in der Oberfläche | Zielgruppe versteht Hinweis nicht | Kurze, einfache Sprache, Fachbegriff in Klammern |
| Einwilligung versteckt oder gebündelt | Ungültige Einwilligung | Drei getrennte, verständliche Schalter |

## „Sieht fertig aus, ist es aber nicht“

- [ ] **Einwilligung:** Oft fehlt der negative Test. Prüfen: Einwilligung aus ⇒ keine Zeile in SQLite, JSONL, JSON oder Memory (Consent-Bug-Regression).
- [ ] **Quellenabruf:** Läuft nur auf dem Entwicklerrechner. Prüfen: `robots.txt`-Prüfung im Code, User-Agent mit Kontakt, Status je Quelle, `blocked` getestet, letzter guter Stand bleibt bei Fehler.
- [ ] **Fristen im Template:** Oft ohne Beleg. Prüfen: Jeder Schritt hat URL, Abrufdatum, wörtliches Zitat, das programmatisch im Quelltext gefunden wird.
- [ ] **Diff-Freigabe:** Oft nur ein „OK“-Knopf. Prüfen: Freigabe zeigt Satz-Diff, protokolliert Person und Zeit, kann zurückgenommen werden.
- [ ] **Lern-Dashboard:** Zeigt Zustimmung statt Richtigkeit. Prüfen: Hauptzahl stammt aus eingefrorenem Gold-Test-Set mit Intervall und n, Live-Rate getrennt beschriftet.
- [ ] **Regelvergleich:** Gate pro Checkpoint. Prüfen: Eine Regel, die ein Feld verschlechtert, wird abgelehnt, auch bei gleichem Gesamtscore.
- [ ] **Löschfunktion:** Löscht oft nur die Briefzeile. Prüfen: Memory, Regeln, Lernereignisse und `.ics` sind betroffen.
- [ ] **KI-Kennzeichnung:** Neue Kartentypen vergessen sie. Prüfen: Test über alle Templates.
- [ ] **RDG-Grenze:** Nur Disclaimer im Footer. Prüfen: Provokations-Briefe im Test, Ausgaben enthalten keine Rechtsbewertung.
- [ ] **Demo-Modus:** Läuft nur mit Netz. Prüfen: Komplettes Demo-Skript funktioniert mit WLAN aus.
- [ ] **Pilot entfernt:** Reste in Routen/Importen. Prüfen: `grep` auf `services`, `mcp_server`, „Anmeldung“, Tests laufen.

## Wiederherstellungsstrategien

| Pitfall | Wiederherstellungsaufwand | Schritte |
|---------|---------------------------|----------|
| Abruf wird geblockt (403/robots) | NIEDRIG | Quelle auf `blocked`, manueller Import, Betreiber anschreiben, Frequenz senken |
| Falsche Frist im Template entdeckt | MITTEL | Schritt auf „ungeprüft“, Diff-Historie ansehen, Quelle neu abrufen, betroffene Karten markieren, Zitatprüfung nachrüsten |
| Test-Set verunreinigt | HOCH | Neues Test-Set aus frischen Briefen aufbauen, alte Messungen als „kontaminiert“ kennzeichnen, Versionsvergleich neu rechnen |
| Einwilligungsfehler (Daten trotz Ablehnung gespeichert) | MITTEL | Betroffene Einträge löschen (alle Speicherorte), Memory/Regeln neu bauen, Fehler dokumentieren |
| Echte Briefe im Repo/Commit | HOCH | Historie bereinigen, Schlüssel rotieren, Betroffene informieren, Pre-Commit-Check ergänzen |
| Prompt-Injection verfälscht Vorlage | MITTEL | Letzte gute Kopie wiederherstellen, Abruf pausieren, Schema und Zitatprüfung verschärfen |
| Live-Demo scheitert | NIEDRIG | Vorab aufgezeichneten Lauf/Video zeigen, ehrlich benennen |
| Rechtliche Beanstandung (RDG/Urheberrecht) | HOCH | Betroffene Funktion abschalten, Inhalte entfernen, Rechtsberatung einholen |

## Demo-Risiken für die Präsentation am 2027-01-05

Die Bewertung hängt an Problem/Idee, Zielen, Belegen, Entscheidungen, Änderungen/Grenzen und überprüfbaren nächsten Schritten. Daraus folgen eigene Pitfalls.

### Pitfall D1: Live-Aufruf des Modells oder der Behördenseiten fällt auf der Bühne aus

**Was schiefgeht:** Netz, API-Limit, Timeout oder 403 von berlin.de während der Demo. Der Server hängt wegen seriellem Handling.
**Vorbeugung:** Demo-Skript mit zwei vorbereiteten Fällen. Aufnahme-/Wiedergabemodus für Modellantworten („Cassette“), im UI sichtbar als „Demo-Wiedergabe“ gekennzeichnet und im Vortrag ehrlich benannt (Jury fragt nach Belegen). Quellen nur aus gespeicherten Kopien. Backup-Video. Ein Probedurchlauf ohne Netz, API-Key mit Budgetlimit. Timeouts (siehe Pitfall 12).
**Phase:** 3 vorbereiten, Probelauf vor dem 2027-01-05 (Feature-Freeze vorher festlegen, z. B. 2027-01-02).

### Pitfall D2: Zu viel gebaut, zu wenig belegt

**Was schiefgeht:** Scraping, Dashboard, Migration und Zuordnung gleichzeitig in 18 Tagen, am Ende nichts vollständig. Jury sieht keine Belege.
**Vorbeugung:** Dünne Scheibe von Ende zu Ende zuerst (hochladen → bestätigen → Behörde → Ziel → Karte → ein Meilenstein mit Quelle). Quellenabruf zunächst für 3 bis 5 Berliner Seiten. Reihenfolge der Phasen nicht umstellen. Belege früh sammeln (Testergebnisse, Screenshot, Zahlen mit Intervall), Lücken ehrlich unter „Änderungen und Grenzen“ zeigen (z. B. Pilot verworfen, Consent-Bug gefunden, Berlin-Seiten blocken Bots).
**Phase:** 1 bis 4, Prioritätsentscheidung beim Roadmap-Schnitt.

### Pitfall D3: „Lernt messbar“ ist nicht belegt

**Was schiefgeht:** Auf Nachfrage „Woher wissen Sie, dass es besser wird?“ gibt es nur die Memory-Zahl auf 12 erfundenen Briefen (Pitfall 10).
**Vorbeugung:** Eine Vorher-nachher-Tabelle auf eingefrorenem Test-Set mit n und Intervall, eine Regelversion mit Verbesserung und eine mit abgelehntem Rückschritt zeigen (das Gate sichtbar machen). Aussage: „erstes Indiz, Grenze: klein, synthetisch“.
**Phase:** 4, Test-Set-Definition in 2.

### Pitfall D4: Echte Daten oder Schlüssel auf dem Beamer

**Vorbeugung:** Nur erfundene Briefe in der Demo-Datenbank (eigene `data/`-Kopie), Konfigurationsdatei nicht im Bild, Bildschirmfreigabe auf Browserfenster begrenzen.
**Phase:** 4 (Demo-Vorbereitung).

---

## Pitfall-zu-Phase-Zuordnung

| Pitfall | Vorbeugephase | Verifikation |
|---------|---------------|--------------|
| 1 Bot-Regeln | 3 | Test: gesperrter Pfad wird nicht abgerufen, `blocked` im Dashboard, UA enthält Kontakt |
| 2 Nachnutzung/Urheberrecht | 3 | Tabelle `sources` hat `license_status`, UI zeigt Fakten + Link statt Volltext |
| 3 RDG | 2, 3, Abnahme 4 | Provokations-Briefe im Gold-Set, Abgrenzungsdokument liegt vor |
| 4 DSGVO/Einwilligung | 1, 4 | Regressionstest Consent, Löschkaskade-Test, DSFA-Kurzfassung |
| 5 KI-Kennzeichnung | 2, 3 | Test: jede Karte enthält Label |
| 6 Halluzinierte Fristen | 2, 3 | Test: Zitat ist Teilstring des Quelltexts, `null` erlaubt |
| 7 Stiller Abruffehler/Diff-Rauschen | 3 | Kanarien-/Mindestlängen-Test, Fehler überschreibt nicht letzte gute Kopie |
| 8 Prompt Injection/XSS/SSRF/ICS | 1, 3 | Escaping-Test, Redirect-Test, ICS-Injection-Test |
| 9 Reflex-Bestätigungen | 2, 4 | Ereignistypen im Schema, Falltest, Zustimmungsrate getrennt von Genauigkeit |
| 10 Leakage/Kleine Stichprobe | 2, 4 | Gefrorenes Test-Set mit Hash, Intervalle, Gate pro Checkpoint |
| 11 Zwangszuordnung | 2, 3 | Negativbeispiele im Gold-Set, „Nicht in der Liste“-Quote |
| 12 Server/Scheduler/Locks | 1, 3 | WAL aktiv, Job separat, Überfälligkeitswarnung |
| 13 Migration/Dual-Write | 1 | Idempotenter Import, ein Eintrag bei doppelter Korrektur |
| 14 Maskierungs-Versprechen | 1, 4 | Maskierungsrate auf Testkorpus berichtet |
| 15 Template-Drift | 3 | „veraltet“-Status greift im Test |
| 16 Kern/Pilot-Reste | 1 | `grep` leer, Tests laufen vor und nach Entfernung |
| D1 bis D4 Demo | 3, 4 | Probelauf ohne Netz, Backup-Video, Feature-Freeze-Datum |

## Offene Punkte (für Phasen-Recherche)

- Allgemeine Nutzungs-/Urheberrechtserklärung von berlin.de und Studierendenwerk Berlin konnte nicht abgerufen werden (403/Zertifikat). Vor Phase 3 manuell im Browser lesen und `license_status` je Domain festlegen.
- Studierendenwerk-Berlin `robots.txt` nicht abrufbar (Zertifikatsfehler/Verbindung verweigert in dieser Recherche). Vor dem ersten Abruf prüfen.
- Aktuelle Anthropic-Standard-Aufbewahrung, DPA und Datenresidenz für diese Nutzung bestätigen (Seite lag vor, nicht vollständig ausgewertet).
- AI-Act-Fristen (Art. 50, Omnibus) in EUR-Lex bestätigen, bevor sie in der Präsentation genannt werden.
- Berlin-Zuständigkeit für Widerspruchsstelle und aktuelle Formblatt-Stände (seit April 2025) in den amtlichen Quellen prüfen.
- Rechtsprüfung RDG und DSGVO vor jeder öffentlichen Bereitstellung (außerhalb von v1).

## Quellen

- [robots.txt berlin.de](https://www.berlin.de/robots.txt) (HIGH, direkt gelesen, 2026-12-18)
- [robots.txt service.berlin.de](https://service.berlin.de/robots.txt) (HIGH, direkt gelesen, 2026-12-18)
- [§ 2 RDG](https://www.gesetze-im-internet.de/rdg/__2.html), [§ 5 RDG](https://www.gesetze-im-internet.de/rdg/__5.html), [§ 6 RDG](https://www.gesetze-im-internet.de/rdg/__6.html) (HIGH)
- [§ 44b UrhG](https://www.gesetze-im-internet.de/urhg/__44b.html) (HIGH)
- [beck-aktuell: Darf ChatGPT Jura?](https://www.beck-aktuell.de/rechtsbranche/legal-tech-digitalisierung/chatgpt-individuelle-rechtsberatung-ki-jura-rechtsdienstleistung-2025-11-11) (MEDIUM)
- [beck-aktuell: Chatbots in der Rechtsberatung 2026](https://www.beck-aktuell.de/rechtsbranche/legal-tech-digitalisierung/ki-regeln-new-york-chatbots-rechtsberatung-bias-rdg-2026-03-18) (LOW)
- [Berliner Geobasisdaten-Nutzungsbedingungen](https://www.berlin.de/sen/sbw/stadtdaten/geoportal/liegenschaftskataster/geobasisdaten-online/nutzungsbedingungen/), [SPDX DL-DE-BY-2.0](https://spdx.org/licenses/DL-DE-BY-2.0) (MEDIUM, nur Datensätze)
- [Goodwin: AI Act Transparency in Force](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force), [CMS: AI Act transition periods](https://cms.law/en/deu/publication/2026-themen-die-sie-bewegen-werden/ai-act-new-transition-periods-and-german-market-surveillance) (LOW bis MEDIUM)
- [Anthropic: API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) (HIGH für Aussagen zu ZDR, übrige Punkte offen)
- [FU Berlin: BAföG-Beratung Studierendenwerk](https://fu-berlin.de/en/einrichtungen/service/studierende/studwerk/bafoeg-studwerk/index.html), [bafoeg-rechner.de BAföG-Antrag](https://www.bafoeg-rechner.de/a-bis-z/bafoeg-antrag.php) (LOW bis MEDIUM)
- Interne Dokumente: `.planning/PROJECT.md`, `.planning/codebase/CONCERNS.md`, `.planning/feedback/2026-12-18-new-workflow.md`, `app.py` (Bindung an `127.0.0.1`), `.gitignore`

---
*Pitfalls research for: Behörden-Lotse (BAföG Berlin), KI-Briefauslese, Quellenabruf, Lernschleife*
*Researched: 2026-12-18*
