"""Builds praesentation/index.html from template.html and the recorded MCP session."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = (HERE.parent / "mcp_demo" / "demo_transcript.json").read_text(encoding="utf-8")
html = (HERE / "template.html").read_text(encoding="utf-8")
(HERE / "index.html").write_text(html.replace("/*__DEMO__*/", data.replace("</", "<\\/")),
                                 encoding="utf-8")
print("wrote", HERE / "index.html")
