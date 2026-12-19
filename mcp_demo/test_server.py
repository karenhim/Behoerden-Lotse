"""Spike: read-only MCP server on the shared core (no model call, no API cost)."""
import asyncio
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "mcp_demo"))

from mcp.shared.memory import create_connected_server_and_client_session  # noqa: E402

import core  # noqa: E402
import server  # noqa: E402

LETTER = ("Studierendenwerk Testhausen, Amt fuer Ausbildungsfoerderung\n"
          "Frau Erika Musterfrau, IBAN DE89370400440532013000\n"
          "Bitte reichen Sie die Immatrikulationsbescheinigung bis zum 15.01.2027 ein.\n")


@pytest.fixture
def setup(tmp_path):
    root = tmp_path / "briefe"
    root.mkdir()
    (root / "bafoeg.txt").write_text(LETTER, encoding="utf-8")
    (tmp_path / "geheim.txt").write_text("ausserhalb", encoding="utf-8")
    db_path = tmp_path / "lotse.db"
    core.Lotse.open(db_path, None).close()
    return server.build_server(db_path=db_path, brief_root=root), tmp_path


def call(mcp, name, args=None):
    async def run():
        async with create_connected_server_and_client_session(mcp._mcp_server) as client:
            tools = await client.list_tools()
            result = await client.call_tool(name, args or {})
            return tools, result
    return asyncio.run(run())


def text_of(result):
    return "".join(c.text for c in result.content if getattr(c, "text", None))


def test_tools_are_read_only(setup):
    mcp, _ = setup
    tools, _ = call(mcp, "lernstand")
    names = {t.name for t in tools.tools}
    assert names == {"brief_lesen", "behoerdenuebersicht", "lernstand"}
    assert all(t.annotations and t.annotations.readOnlyHint for t in tools.tools)


def test_brief_lesen_masks_personal_data(setup):
    mcp, _ = setup
    _, result = call(mcp, "brief_lesen", {"datei": "bafoeg.txt"})
    text = text_of(result)
    assert not result.isError
    assert "DE89370400440532013000" not in text
    assert "15.01.2027" in text


def test_brief_lesen_refuses_paths_outside_root(setup):
    mcp, _ = setup
    _, result = call(mcp, "brief_lesen", {"datei": "../geheim.txt"})
    assert result.isError
    assert "ausserhalb" not in text_of(result)


def test_brief_lesen_refuses_images_no_api_call(setup):
    mcp, tmp = setup
    (tmp / "briefe" / "foto.jpg").write_bytes(b"\xff\xd8\xff")
    _, result = call(mcp, "brief_lesen", {"datei": "foto.jpg"})
    assert result.isError


def test_overview_and_lernstand_come_from_core(setup):
    mcp, _ = setup
    _, over = call(mcp, "behoerdenuebersicht")
    assert json.loads(text_of(over)) == {"briefe": []}
    _, stand = call(mcp, "lernstand")
    data = json.loads(text_of(stand))
    assert data["briefe"] == 0 and "altbestand" in data
