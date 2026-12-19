# MCP-Spike: Behörden-Lotse in Claude

Zweig `spike/mcp-demo`, nicht in `main`. Ein schreibgeschützter MCP-Server auf demselben Kern
(`core.Lotse`, `data/lotse.db`) wie die Web-App. Er ruft selbst kein Modell auf: Das Lesen
übernimmt Claude im eigenen Claude-Tarif, deshalb verbraucht dieser Zugang kein API-Budget.

## Werkzeuge

| Werkzeug | Was es tut |
|---|---|
| `brief_lesen(datei)` | .txt oder PDF mit Text aus dem freigegebenen Ordner, geschwärzt zurück; Fotos/Scans abgelehnt |
| `behoerdenuebersicht()` | gespeicherte Briefe wie im Reiter Behördenübersicht |
| `lernstand()` | Zahlen aus dem Lern-Dashboard |

## Prüfen

```
.venv\Scripts\python.exe -m pytest -q mcp_demo
.venv\Scripts\python.exe mcp_demo\record_demo.py
```

## In Claude Code einbinden

```
claude mcp add lotse -e LOTSE_BRIEF_DIR=C:\Users\<du>\.vscode\BriefBuddy\mcp_demo\briefe -- C:\Users\<du>\.vscode\BriefBuddy\.venv\Scripts\python.exe C:\Users\<du>\.vscode\BriefBuddy\mcp_demo\server.py
```

## In Claude Desktop einbinden (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "lotse": {
      "command": "C:\\Users\\<du>\\.vscode\\BriefBuddy\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\<du>\\.vscode\\BriefBuddy\\mcp_demo\\server.py"],
      "env": {"LOTSE_BRIEF_DIR": "C:\\Users\\<du>\\.vscode\\BriefBuddy\\mcp_demo\\briefe"}
    }
  }
}
```

Den Skill `skill/bafoeg-berlin/` als ZIP in Claude unter Einstellungen → Skills hochladen (oder
für Claude Code nach `.claude/skills/` kopieren).

## Bewusste Grenzen

- `tests/test_pilot_removed.py` verbietet `mcp`-Importe in `*.py` im Wurzelordner und in `tests/`.
  Der Spike liegt deshalb in `mcp_demo/`. Wird MCP beschlossen, muss diese Schutzregel bewusst
  geändert werden, statt sie zu umgehen.
- Nur lesen. Speichern und Bestätigen (Einwilligung, Lernereignis) gibt es nur in der Web-App.
