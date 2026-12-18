# External Integrations

**Analysis Date:** 2026-12-18

## APIs & External Services

**Hosted language model:**
- Anthropic Claude - vision transcription, structured letter extraction, plain-language explanation, reflection, and action judging.
  - SDK/Client: `anthropic` via `llm.LLM` in `llm.py`.
  - Auth: `ANTHROPIC_API_KEY` or Anthropic CLI authentication (value not inspected).
  - Models: configured in `config.example.yaml`; current defaults use Haiku for per-letter work and Sonnet for reflection.

**Residence-registration pilot (uncommitted working-tree code):**
- Berlin and Hamburg authority pages plus the federal registration portal - returned as published links by `services.py`.
  - SDK/Client: Python dictionaries and standard-library URL handling; no HTTP client call is made.
  - Auth: None.
- Servicesuche Bund - fallback link for municipalities outside the pilot in `services.py`.
  - SDK/Client: Static URL.
  - Auth: None.

**MCP connector (uncommitted working-tree code):**
- Model Context Protocol - exposes `find_residence_registration` as a read-only tool.
  - SDK/Client: `mcp.server.fastmcp.FastMCP` in `mcp_server.py`.
  - Auth: None in the local prototype; HTTP mode serves local `/mcp` on port 8001.

## Data Storage

**Databases:**
- SQLite (`data/memory.db`) - consented correction memory.
  - Connection: local filesystem path derived from `DATA_DIR` in `config.py`.
  - Client: Python `sqlite3` in `memory.py`.
- JSON files - masked results in `data/results/`, usage records in `data/usage.jsonl`, and evaluation traces/runs under `traces/` and `runs/`.
  - Connection: local filesystem only.
  - Client: Python `json` and `pathlib`.

**File Storage:**
- Local filesystem only. Uploads are written to a temporary file, processed, and deleted by `app.py`; derived masked results and calendar files remain locally.

**Caching:**
- None detected. Correction retrieval recomputes TF-IDF similarity from SQLite rows in `memory.py`.

## Authentication & Identity

**Auth Provider:**
- Anthropic API authentication only for the model dependency.
  - Implementation: SDK credential lookup in `llm.py`; the local web app has no user login or session authentication.

## Monitoring & Observability

**Error Tracking:**
- None detected.

**Logs:**
- Console request/error logging from `BaseHTTPRequestHandler` in `app.py`.
- Per-call model usage, token counts, purpose, model, and EUR estimate appended to `data/usage.jsonl` by `llm.py`.
- Evaluation scores and notes appended to `runs/runs.jsonl`; detailed evaluation records are written under `traces/`.

## CI/CD & Deployment

**Hosting:**
- None detected. The documented runtime is a local loopback demo (`app.py`); the MCP HTTP mode is also local by default.

**CI Pipeline:**
- None detected. Tests are run locally with `pytest`.

## Environment Configuration

**Required env vars:**
- `ANTHROPIC_API_KEY` for live Anthropic requests, unless the Anthropic CLI supplies authentication.
- No other environment variables are referenced by the application code.

**Secrets location:**
- External environment or Anthropic CLI credential store; secret files and values are not read or documented here.

## Webhooks & Callbacks

**Incoming:**
- Local HTTP routes in `app.py`: `/api/process`, `/api/correct`, `/api/residence-route`, `/ics/<id>`, and `/dashboard`.
- Uncommitted `mcp_server.py` exposes MCP stdio or streamable HTTP transport at local `/mcp` when launched with `--http`.

**Outgoing:**
- Anthropic SDK requests from `llm.py`.
- Browser navigation links to official registration sites; the pilot does not submit registrations or call those sites programmatically.

---

*Integration audit: 2026-12-18*
