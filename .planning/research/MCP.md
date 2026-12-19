# MCP-Erkenntnisse aus dem Pilot Wohnsitz-Anmeldung

**Quelle:** Branch `pilot/residence`, Commit `e12b7d6` (nach origin gepusht). Dort liegen `services.py`, `mcp_server.py` und `requirements-mcp.txt` unverändert. Diese Notiz entstand in Phase 1 (Plan 01-01, D-13 bis D-15), bevor der Pilot aus `main` entfernt wurde.

## Zweck der Notiz

Der Pilot war ein früher Machbarkeitsversuch: Lässt sich der Behörden-Lotse als MCP-Server an Claude anbinden? Der Pilot selbst ist aus `main` entfernt (FUND-01). Das Wissen daraus bleibt hier erhalten, damit ein späterer MCP-Zugang nicht bei null anfängt.

## Was der Pilot gebaut hat

- Ein schreibgeschützter MCP-Server mit FastMCP (`mcp.server.fastmcp.FastMCP`), Name „Behörden-Lotse“.
- Konfiguration: `stateless_http=True`, `json_response=True`, Port 8001. Lokal startbar über stdio (`python mcp_server.py`) oder über HTTP (`python mcp_server.py --http`, Adresse `http://127.0.0.1:8001/mcp`).
- Ein einziges Werkzeug `find_residence_registration(municipality)`, mit den Annotationen `readOnlyHint=True` und `openWorldHint=False`. Es ruft `services.residence_route` auf und liefert amtliche Links für die Anmeldung der Hauptwohnung nach einem Umzug. Es reicht nichts ein und verändert nichts.
- Der Pilot deckte nur Berlin und Hamburg ab; andere Orte wurden an die Servicesuche Bund verwiesen. Der Nachschlag brauchte kein Modell.

## Anbindung an claude.ai und MCP Apps

- Claude kann entfernte Custom Connectors aufrufen, auch im Free-Tarif. Claude im Web braucht dafür eine öffentlich erreichbare HTTPS-Adresse; ein lokaler Server auf `127.0.0.1` genügt nicht.
- Der Prototyp lieferte strukturierte Ergebnisse. Eine interaktive Karte in Claude würde die UI-Erweiterung MCP Apps verlangen.
- Links: [Claude-Connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview)

## Amtliche Quellen aus dem Pilot

- Breitere Zuständigkeitssuche: der öffentliche Suchdienst des PVOG löst die Gemeinde in einen amtlichen Regionalschlüssel (ARS) auf und liefert dann Leistung, zuständige Stellen und Online-Kanäle. Bei mehrdeutiger Gemeinde oder Leistung nachfragen. [PVOG-Suchdienst](https://docs.fitko.de/pvog/docs/suchdienst/technisches_design/schnittstellen/if_010_if_016/)
- Einreichung: Für Identitätsprüfung und Antrag bleibt das amtliche Portal zuständig. Eine direkte Einreichung über FIT-Connect bräuchte eine unterstützende empfangende Behörde, das Datenschema der Leistung und ein Produktiv-Onboarding. [Wohnsitzanmeldung online](https://wohnsitzanmeldung.gov.de/) · [FIT-Connect-Anbindung](https://docs.fitko.de/fit-connect/docs/Anbindung/Anleitung/)

## Versionsstand

Der Pilot pinnte `mcp>=1.12,<2`. Laut `.planning/research/STACK.md` steht `mcp` auf PyPI inzwischen bei 2.3.0 (Stand 18.12.2026). Bei einer Wiederaufnahme die Version und die FastMCP-Schnittstelle neu prüfen, bevor etwas übernommen wird.

## Wie ein MCP-Zugang an den neuen Kern anschließt

Ein späterer MCP-Zugang soll keine eigene Logik tragen. Er würde denselben Kern `core.Lotse` aufrufen wie die Weboberfläche und dieselbe Datei `data/lotse.db` nutzen (FUND-07). Das Werkzeug bliebe schreibgeschützt, gäbe amtliche Links zurück und reichte nichts selbst ein. Ob und wann das gebaut wird, ist offen und kein Teil von Phase 1.
