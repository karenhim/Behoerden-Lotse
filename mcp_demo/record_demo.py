"""Records one real MCP session over stdio as JSON for the presentation page."""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent


async def main(out):
    params = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")],
                                   env={**os.environ, "LOTSE_BRIEF_DIR": str(HERE / "briefe"),
                                        "PYTHONIOENCODING": "utf-8"})
    log = {"recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "transport": "stdio", "steps": []}
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            log["server"] = {"name": init.serverInfo.name, "protocol": init.protocolVersion}
            tools = await session.list_tools()
            log["tools"] = [{"name": t.name, "description": t.description,
                             "readOnly": bool(t.annotations and t.annotations.readOnlyHint),
                             "input": t.inputSchema} for t in tools.tools]
            calls = [("brief_lesen", {"datei": "bafoeg_demo.txt"}),
                     ("brief_lesen", {"datei": "../../data/lotse.db"}),
                     ("behoerdenuebersicht", {}),
                     ("lernstand", {})]
            for name, args in calls:
                t0 = time.perf_counter()
                res = await session.call_tool(name, args)
                log["steps"].append({"tool": name, "args": args, "isError": res.isError,
                                     "ms": round((time.perf_counter() - t0) * 1000),
                                     "text": "".join(getattr(c, "text", "") for c in res.content)})
    Path(out).write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "demo_transcript.json"))
