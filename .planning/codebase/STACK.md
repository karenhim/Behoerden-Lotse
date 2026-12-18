# Technology Stack

**Analysis Date:** 2026-12-18

## Languages

**Primary:**
- Python 3 (version not pinned) - web app, LLM pipeline, OCR, evaluation, persistence, and CLI tools in `app.py`, `pipeline.py`, `llm.py`, and related modules.

**Secondary:**
- HTML/CSS/JavaScript - inline browser UI in `app.py` and generated dashboard in `viewer.py`.
- YAML - default and optional configuration in `config.example.yaml` and `config.yaml` (the latter is ignored and not inspected).

## Runtime

**Environment:**
- Local Python virtual environment (`.venv`) - development and demo runtime.
- Python standard-library `http.server` - single-threaded local web server in `app.py`.

**Package Manager:**
- `pip` - dependencies are installed from `requirements.txt` and the optional `requirements-mcp.txt`.
- Lockfile: missing; requirements use minimum/version-range constraints.

## Frameworks

**Core:**
- Python standard library - HTTP server, CLI parsing, temporary files, SQLite access, and filesystem operations.
- Anthropic Python SDK (`anthropic>=1.0`) - hosted Claude calls through `llm.py`.
- Optional MCP Python SDK (`mcp>=1.12,<2`, uncommitted pilot) - read-only connector in `mcp_server.py`.

**Testing:**
- `pytest>=8.0` - offline tests in `tests/`, using the fake model defined in `tests/conftest.py`.

**Build/Dev:**
- No compile or bundling step detected. Run scripts directly with Python; `viewer.py` writes `dashboard/index.html`.

## Key Dependencies

**Critical:**
- `anthropic` - OCR vision, extraction, explanation, reflection, and optional judge calls in `llm.py`, `ocr.py`, `extractor.py`, and `reflection.py`.
- `PyYAML` - loads defaults and optional local overrides in `config.py`.
- `pypdf` - extracts text from digital PDFs in `ocr.py`.
- `Pillow` - normalizes and downsizes images before vision OCR in `ocr.py`.
- `scikit-learn` and `numpy` - TF-IDF character n-gram similarity in `memory.py`.

**Infrastructure:**
- SQLite via Python `sqlite3` - correction memory at `data/memory.db` in `memory.py`.
- `pytest` - test runner; no external test service is configured.

## Configuration

**Environment:**
- `config.example.yaml` contains all defaults; an ignored `config.yaml` is deep-merged over it by `config.py`.
- Anthropic authentication is supplied to the SDK through `ANTHROPIC_API_KEY` or the Anthropic CLI login; no secret values are committed.
- Model names, prices, token cap, memory count, weekly budget, and explanation language are configurable under `config.example.yaml`.

**Build:**
- No build configuration detected.
- `requirements.txt` is the primary dependency declaration; `requirements-mcp.txt` is only for the uncommitted MCP pilot.

## Platform Requirements

**Development:**
- Python with pip and a writable project directory; the README documents `.venv` setup and Windows commands.
- Network access and an Anthropic credential are required for live OCR/LLM operation; `--offline` and pytest use canned/fake responses.

**Production:**
- No production deployment target detected. The app binds to loopback (`127.0.0.1`) and is explicitly a local demo.

---

*Stack analysis: 2026-12-18*
