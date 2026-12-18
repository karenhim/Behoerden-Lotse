"""Read-only Behörden-Lotse connector for the residence registration pilot."""

import argparse

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from services import residence_route


server = FastMCP("Behörden-Lotse", port=8001, stateless_http=True, json_response=True)


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def find_residence_registration(municipality: str) -> dict[str, str | list[str]]:
    """Find the official route for main-residence registration after a move within Germany.

    Ask for the new municipality if it is missing. Use only its name, such as Berlin
    or Hamburg. This tool provides official links and never submits a registration.
    """
    return residence_route(municipality)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--http", action="store_true", help="Serve /mcp locally on port 8001")
    args = parser.parse_args()
    server.run(transport="streamable-http" if args.http else "stdio")
