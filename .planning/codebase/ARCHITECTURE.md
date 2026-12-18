<!-- refreshed: 2026-12-18 -->
# Architecture

**Analysis Date:** 2026-12-18

## System Overview

```text
Browser / CLI / MCP client
        |
        +--> `app.py` (single-threaded stdlib HTTP server and inline HTML/JS)
        |       |--> residence pilot: `services.py` -> official links
        |       |--> letter API -> `pipeline.py`
        |       |                 -> `ocr.py` -> `privacy.py` -> `extractor.py`
        |       |                 -> `explainer.py` -> JSON result + `ics.py`
        |       |                 -> `memory.py` (SQLite corrections)
        |       +--> `/dashboard` serves generated `dashboard/index.html`
        |
        +--> `pipeline.py` CLI -> same letter processing path
        +--> `mcp_server.py` (optional read-only residence lookup) -> `services.py`

Evaluation path: `gold/` -> `sweep.py` -> `grader.py` -> `runs/` -> `viewer.py`
                                      |                  |
                                      +-> `reflection.py` / `harness.py` <- `memory.py`
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Web entry point | Serves UI, validates HTTP inputs, dispatches upload/correction/route requests | `app.py` |
| Residence catalog | Maps Berlin/Hamburg to official authority and registration URLs; falls back to Bund service finder | `services.py` |
| Letter orchestrator | Runs read, mask, extract, explain, persistence, and calendar generation | `pipeline.py` |
| OCR/input adapter | Reads text PDFs directly and sends scanned PDFs/images to vision model | `ocr.py` |
| Privacy boundary | Masks personal data before extraction, storage, and retrieval | `privacy.py` |
| Extraction agent | Builds rule/example/letter prompt and validates structured fields | `extractor.py` |
| Explanation agent | Produces the user-facing plain-language explanation | `explainer.py` |
| Correction store | Stores consented corrections in SQLite and retrieves similar examples with TF-IDF | `memory.py` |
| LLM adapter | Wraps Anthropic calls, usage accounting, and structured replies | `llm.py` |
| Evaluation | Runs gold letters, grades output, reflects rules, and renders dashboard | `sweep.py`, `grader.py`, `reflection.py`, `viewer.py` |
| MCP adapter | Exposes the residence catalog as a read-only tool over stdio or streamable HTTP | `mcp_server.py` |

## Pattern Overview

**Overall:** Small Python pipeline with adapter-style entry points and file-backed artifacts.

**Key Characteristics:**
- The web server and CLI share `pipeline.process`; business logic is not duplicated between them.
- Privacy masking is an explicit boundary immediately after `ocr.read_letter`.
- Harnesses provide versioned prompts, learned rules, memory settings, and model configuration to extraction/evaluation.
- The current working tree adds the Behörden-Lotse residence pilot on top of the original letter assistant. `app.py`, `README.md`, `ics.py`, and `viewer.py` are modified relative to HEAD; `services.py`, `mcp_server.py`, and `requirements-mcp.txt` are untracked pilot files.

## Layers

**Presentation and transport:**
- Purpose: Browser UI, JSON endpoints, CLI output, and MCP transport.
- Location: `app.py`, `pipeline.py`, `mcp_server.py`
- Depends on: service and domain modules.

**Letter application pipeline:**
- Purpose: Convert an input letter into a masked, structured result and optional calendar event.
- Location: `pipeline.py`, `ocr.py`, `privacy.py`, `extractor.py`, `explainer.py`, `ics.py`
- Depends on: `config.py`, `llm.py`, `memory.py`, `harness.py`.

**Learning and evaluation:**
- Purpose: Persist corrections, retrieve examples, measure model behavior, and accept/reject proposed rules.
- Location: `memory.py`, `correct.py`, `sweep.py`, `grader.py`, `reflection.py`, `analysis.py`, `compare.py`, `harness.py`
- Depends on: gold data and generated traces/runs.

**Pilot service catalog:**
- Purpose: Deterministic authority routing without an LLM.
- Location: `services.py`
- Used by: `/api/residence-route` in `app.py` and `find_residence_registration` in `mcp_server.py`.

## Data Flow

### Primary Letter Request

1. `app.Handler._process` accepts a sample or temporary upload (`app.py`).
2. `pipeline.process` calls `ocr.read_letter`, then `privacy.mask` before any model extraction or persistence (`pipeline.py`).
3. `extractor.extract` combines harness rules and up to `k` similar memory corrections, enforcing the token cap (`extractor.py`).
4. `explainer.explain` creates the language-specific explanation (`explainer.py`).
5. `pipeline.process` writes masked result JSON to `data/results/` and, for deadlines, an `.ics` file to `data/ics/` (`pipeline.py`).
6. The handler returns JSON; the inline browser code renders fields, confidence, explanation, and correction controls (`app.py`).

### Residence Route

1. Browser requests `/api/residence-route?municipality=...` (`app.py`).
2. The handler rejects empty or over-100-character municipality values.
3. `services.residence_route` performs a case-folded catalog lookup. Berlin and Hamburg return authority and official URLs; other values return the Bund service finder.
4. `mcp_server.find_residence_registration` exposes the same deterministic function to MCP clients.

**State Management:** Module-level `app.STATE` owns the process LLM, SQLite `Memory`, harness version, and offline flag. Durable results, corrections, harnesses, traces, and runs are file-backed under `data/`, `harnesses/`, `traces/`, and `runs/`.

## Entry Points

**Web app:** `app.py` — starts `HTTPServer`, serves the UI and APIs.

**Letter CLI:** `pipeline.py` — processes one path and prints a result card.

**MCP server:** `mcp_server.py` — starts stdio by default or streamable HTTP with `--http`.

**Evaluation CLI:** `sweep.py`, `reflection.py`, `viewer.py` — run evaluation, propose rules, and generate the dashboard.

## Architectural Constraints

- **Threading:** `app.py` intentionally uses single-threaded `HTTPServer` because the SQLite connection is not shared across threads.
- **Privacy:** Always call `privacy.mask` before extraction, storage, or memory retrieval; uploaded originals are temporary and deleted by `app.Handler._process`.
- **Global state:** `app.STATE` and module-level config/constants are shared within a process; do not introduce concurrent mutation without changing the server model.
- **External submission:** The residence pilot only links to official portals; `services.py` performs no registration submission.
- **Data isolation:** Evaluation writes should be redirected in tests via fixtures such as `tests/conftest.py`.

## Anti-Patterns

### Bypassing the pipeline

**What happens:** A new entry point reimplements OCR, masking, extraction, or persistence.
**Why it's wrong:** It can store unmasked text or diverge from the tested result schema.
**Do this instead:** Route letter work through `pipeline.process`, as both `app.py` and the CLI do.

### Calling the model for deterministic routing

**What happens:** Residence lookup is sent to the LLM.
**Why it's wrong:** The pilot is a small official-link catalog and needs predictable links and no API cost.
**Do this instead:** Extend `RESIDENCE_OFFICES` and `residence_route` in `services.py`.

## Error Handling

**Strategy:** Validate known request fields at the HTTP boundary; convert handler exceptions to JSON errors; allow lower layers to raise typed/runtime errors for CLI visibility.

**Patterns:** `app.Handler` returns 400 for invalid file/field/route inputs, 404 for missing artifacts, and 500 with exception type/message for processing failures. `ocr.read_letter` raises `ValueError` for unsupported suffixes.

## Cross-Cutting Concerns

**Logging:** HTTP requests use `BaseHTTPRequestHandler.log_message`; model usage is persisted by `llm.py`.
**Validation:** JSON schema and field normalization are in `extractor.py`; dates are normalized by `grader.py` helpers.
**Authentication:** Not detected; the local demo and MCP prototype are unauthenticated.

---

*Architecture analysis: 2026-12-18*
