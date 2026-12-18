# Codebase Structure

**Analysis Date:** 2026-12-18

## Directory Layout

```text
BriefBuddy/
├── `app.py`, `pipeline.py`, `mcp_server.py`   # web, CLI, and optional MCP entry points
├── `ocr.py`, `privacy.py`, `extractor.py`, `explainer.py`, `llm.py` # letter pipeline
├── `memory.py`, `correct.py`, `harness.py`    # corrections and prompt learning
├── `sweep.py`, `grader.py`, `reflection.py`, `analysis.py`, `compare.py`, `viewer.py` # evaluation
├── `services.py`                              # uncommitted residence-route catalog
├── `tests/`                                   # pytest suite and fake LLM fixtures
├── `gold/`                                    # synthetic gold letters and sample inputs
├── `harnesses/`                               # versioned prompt/rule files when generated
├── `data/`                                    # runtime results, ICS files, memory, usage (ignored)
├── `runs/`, `traces/`                         # evaluation history and per-letter traces
├── `dashboard/`                               # generated HTML dashboard
├── `requirements.txt`, `requirements-mcp.txt` # core and pilot dependencies
└── `config.example.yaml`, `config.py`         # defaults and optional local override
```

## Directory Purposes

**Root Python modules:** The project is intentionally flat; application layers are modules at the repository root rather than packages. Put new letter-domain behavior beside its nearest existing module and keep transport code in `app.py`/`mcp_server.py`.

**`tests/`:** Pytest tests are separate from implementation. `tests/conftest.py` installs the root on `sys.path`, supplies `FakeLLM`, and redirects runtime outputs into `tmp_path`.

**`gold/`:** `gold/letters.jsonl` is the evaluation answer key; `gold/samples/` contains sample text inputs used by the UI and demos.

**`data/`:** Runtime artifacts include `data/memory.db`, `data/results/*.json`, `data/ics/*.ics`, and usage logs. Treat this directory as user/runtime data; it is git-ignored.

**`harnesses/`:** Versioned prompt/rule JSON files are loaded by `harness.py`; `v0` is the base harness and later versions can be produced by `reflection.py`.

**`runs/` and `traces/`:** Evaluation history and detailed traces. `viewer.py` consumes them to create `dashboard/index.html`.

**`dashboard/`:** Generated static dashboard output, served at `/dashboard` by `app.py`.

## Key File Locations

**Entry Points:**
- `app.py`: local HTTP server and browser UI.
- `pipeline.py`: single-letter command-line path.
- `mcp_server.py`: optional read-only residence lookup transport (untracked pilot addition).
- `sweep.py`, `reflection.py`, `viewer.py`: evaluation lifecycle commands.

**Configuration:**
- `config.example.yaml`: checked-in defaults for models, token cap, budget, and language.
- `config.py`: merges optional untracked/local `config.yaml` over defaults.
- `requirements.txt`: letter assistant dependencies.
- `requirements-mcp.txt`: pilot MCP dependency declaration (untracked).

**Core Logic:**
- `pipeline.py`: canonical letter orchestration and result schema.
- `ocr.py`, `privacy.py`, `extractor.py`, `explainer.py`: sequential processing stages.
- `memory.py` and `correct.py`: correction persistence and learning input.
- `services.py`: deterministic residence routing catalog (untracked pilot addition).

**Testing:**
- `tests/conftest.py`: shared fake model and isolated-output fixture.
- `tests/test_offline.py`: offline scoring, privacy, memory, prompt, calendar, sweep, reflection, and correction coverage.

## Naming Conventions

**Files:** Root modules use lowercase `snake_case.py`; generated JSONL/JSON artifacts use descriptive lowercase names. Tests use `test_*.py`.

**Functions:** Lowercase `snake_case` (`process`, `read_letter`, `residence_route`); classes use `PascalCase` (`Handler`, `Memory`, `LLM`). Constants use uppercase (`RESULTS_DIR`, `FIELDS`, `RESIDENCE_OFFICES`).

**Directories:** Lowercase semantic names (`gold/samples`, `data/results`, `dashboard`).

## Where to Add New Code

**New letter feature:** Add domain logic to the closest root module and invoke it from `pipeline.process`; expose it in `app.py` only through a thin handler/UI adapter. Add tests in `tests/` and redirect all writes through the `isolated` fixture.

**New residence service:** Extend the deterministic catalog and response shape in `services.py`; reuse it from both the web endpoint and MCP tool. Do not duplicate routing tables in `app.py` or `mcp_server.py`.

**New component/module:** Keep the flat root-module layout unless a cohesive subsystem warrants a package; update the corresponding entry point and `README.md` architecture section.

**Utilities:** Put reusable pure helpers in a focused root module (`privacy.py`, `grader.py`, or `ics.py` by concern), not inside the inline HTML string in `app.py`.

**Tests:** Add behavior tests to `tests/test_*.py`; use `FakeLLM` from `tests/conftest.py` for offline model paths and `tmp_path`/`isolated` for artifacts.

## Special Directories

**`.planning/`:** GSD planning and codebase-map documents; committed workflow documentation when orchestrated.

**`.codex/`:** Local agent/workflow configuration; not application runtime code.

**`data/`:** Generated and potentially sensitive runtime data; ignored and not suitable for source changes.

**`dashboard/`:** Generated dashboard HTML; regenerate with `viewer.py` rather than hand-editing.

**Pilot status:** `services.py`, `mcp_server.py`, and `requirements-mcp.txt` are untracked in the current working tree; `app.py` and related documentation/UI files contain uncommitted pilot changes. Preserve these changes when adding code.

---

*Structure analysis: 2026-12-18*
