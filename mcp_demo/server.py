"""Behörden-Lotse as a read-only MCP server (spike, not on main).

Claude Desktop or Claude Code starts it over stdio. It calls the same core.Lotse and
data/lotse.db as the web app (FUND-07) and never calls a model itself: Claude does the
reading in the user's own Claude plan, so this access costs no API budget.

    python mcp_demo/server.py                    # stdio
    LOTSE_BRIEF_DIR=gold/samples (default)       # only letters below this folder are read
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcp.server.fastmcp import FastMCP  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

import core  # noqa: E402
import db  # noqa: E402
import privacy  # noqa: E402

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
TEXT_TYPES = {".txt", ".pdf"}
MIN_PDF_TEXT = 50


def _read_text(path):
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8")
    from pypdf import PdfReader
    text = "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if len(text.strip()) < MIN_PDF_TEXT:
        raise ValueError("Gescanntes PDF ohne Textebene: das bräuchte das Bildmodell (API) "
                         "und ist im MCP-Zugang abgeschaltet.")
    return text


def build_server(db_path=None, brief_root=None):
    db_path = Path(db_path or db.DB_PATH)
    root = Path(brief_root or os.environ.get("LOTSE_BRIEF_DIR", ROOT / "gold" / "samples"))
    root = root.resolve()
    mcp = FastMCP("Behörden-Lotse")

    def with_lotse(fn):
        lotse = core.Lotse.open(db_path, None)  # no model: nothing here costs API budget
        try:
            return fn(lotse)
        finally:
            lotse.close()

    @mcp.tool(annotations=READ_ONLY)
    def brief_lesen(datei: str) -> str:
        """Liest einen Brief (.txt oder PDF mit Text) aus dem freigegebenen Ordner und gibt
        ihn geschwärzt zurück (Namen, IBAN, Adressen, Telefon, Steuer-ID). Fotos und Scans
        werden abgelehnt, weil sie das Bildmodell (API) bräuchten."""
        path = (root / datei).resolve()
        if root not in path.parents:
            raise ValueError("Nur Dateien im freigegebenen Briefordner sind erlaubt.")
        if path.suffix.lower() not in TEXT_TYPES:
            raise ValueError("Nur .txt und PDF mit Textebene; Fotos bitte in der Web-App.")
        if not path.is_file():
            raise ValueError("Datei nicht gefunden.")
        return privacy.mask(_read_text(path))

    @mcp.tool(annotations=READ_ONLY)
    def behoerdenuebersicht() -> str:
        """Gespeicherte Briefe (nur mit Speicher-Einwilligung), neueste zuerst: Absender,
        Frist, geforderte Handlung. Dieselben Daten wie der Reiter Behördenübersicht."""
        return json.dumps({"briefe": with_lotse(lambda l: l.overview())}, ensure_ascii=False)

    @mcp.tool(annotations=READ_ONLY)
    def lernstand() -> str:
        """Zahlen aus dem Lern-Dashboard: Briefe, Einwilligungen, Korrekturen, Altbestand,
        Korrekturquote und Kosten pro Brief."""
        def pick(lotse):
            d = lotse.dashboard()
            return {"briefe": d["letters"], "einwilligungen": d["consent"],
                    "eigene_korrekturen": len(d["user_corrections"]),
                    "altbestand": d["legacy_corrections"], "kennzahlen": d["stats"]}
        return json.dumps(with_lotse(pick), ensure_ascii=False)

    return mcp


if __name__ == "__main__":
    build_server().run()
