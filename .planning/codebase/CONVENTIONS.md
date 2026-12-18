---
last_mapped_commit: d3228b3a4cafe52e59af2847dae9f33339149971
last_mapped_at: 2026-12-18
---
# Coding Conventions

**Analysis Date:** 2026-12-18

## Naming Patterns

**Files:**
- Flat, single-word or snake_case module names at the repo root: `llm.py`, `privacy.py`, `grader.py`, `harness.py`, `extractor.py`, `explainer.py`, `pipeline.py`, `reflection.py`, `sweep.py`, `correct.py`, `compare.py`, `analysis.py`, `viewer.py`, `app.py`, `services.py`, `mcp_server.py`, `ics.py`, `ocr.py`, `memory.py`, `seed_memory.py`, `config.py`
- Tests live in `tests/`: `tests/conftest.py`, `tests/test_offline.py` (one offline test module, prefix `test_`)
- Gold data: `gold/letters.jsonl` plus `gold/samples/<authority>_<NN>.txt` (for example `gold/samples/finanzamt_01.txt`)
- Generated runtime output goes to `data/`, `traces/`, `runs/`, `comparisons/`, `dashboard/`, `rules/`, `harnesses/` and is git-ignored or tracked only in `runs/runs.jsonl`

**Functions:**
- snake_case verbs for actions: `read_letter`, `extract`, `explain`, `process`, `format_card`, `apply_correction`, `load_harness`, `save_harness`, `make_ics`, `grade`, `summarize`, `log_run`, `load_gold`, `load_traces`
- Private helpers are prefixed with a single underscore: `_merge` in `config.py`, `_rank` in `memory.py`, `_within_cap` in `extractor.py`, `_transcribe` and `_image_block` in `ocr.py`, `_escape` in `ics.py`, `_words` and `_entry` in `grader.py`
- Predicates and checks read as questions: `sender_correct`, `action_correct`, `_within_cap`
- Helper lambdas are used sparingly for one-off reducers (`overall = lambda key: ...` in `compare.py`)

**Variables:**
- snake_case throughout; module-level constants are UPPER_SNAKE: `DATA_DIR`, `USAGE_PATH`, `FALLBACK_BETA`, `HARNESS_DIR`, `BASE_PROMPT`, `SCHEMA`, `FIELDS`, `LETTER_TYPES`, `EXCERPT_CHARS`, `MAX_EDGE`, `MIN_PDF_TEXT`, `GOLD_PATH`, `TRACE_DIR`, `RUNS_PATH`, `RULES_DIR`, `MAX_MISTAKES`
- Path constants are built from `HERE = Path(__file__).parent` (see `config.py`, `harness.py`, `sweep.py`, `compare.py`, `app.py`)
- Short names are accepted for loop indices and tuples: `p`, `i`, `e`, `g`, `fh`, `db`
- The shared config dictionary is conventionally called `CONFIG` (imported from `config.py`); the config keys are read by string, e.g. `CONFIG["models"]["extraction"]`, `CONFIG["token_cap_per_letter"]`, `CONFIG["prices_usd_per_mtok"]`

**Types and classes:**
- PascalCase classes: `LLM`, `Reply`, `Harness`, `Memory`, `Handler`, `FakeLLM` (in tests)
- Dataclasses for plain data holders: `Reply` in `llm.py`, `Harness` in `harness.py` (`@dataclass` with `field(default_factory=list)`)
- Modern type hints are used selectively, with Python 3.10+ syntax: `dict | None`, `list[str]`, `str | None`, `dict[str, str | list[str]]` (`llm.py`, `harness.py`, `services.py`). Most helper functions have no annotations; add them only when the signature is public or non-obvious
- Schema constants are plain dicts named `SCHEMA` (`extractor.py`) and `JUDGE_SCHEMA` (`grader.py`); keep new JSON schemas in the same style: `"additionalProperties": False` and every property listed in `"required"`

## Code Style

**Formatting:**
- No formatter config is committed (no `pyproject.toml`, `setup.cfg`, `.editorconfig`, `ruff.toml` or `.flake8`). Follow the observed style:
  - 4-space indentation
  - Double quotes for strings; single quotes appear only inside f-strings or prompt text
  - Lines are wrapped near 100 characters (some lines run longer in prompts and `services.py`)
  - Trailing commas on multi-line literals and dict arguments
  - Backslash continuation is used sparingly for long chained expressions (`ics.py` `_escape`, `grader.py`)
- Files are UTF-8. German text and umlauts appear in code: `_UMLAUTS` and `_STOP` in `grader.py`, `AI_LABEL` in `explainer.py`, the regex in `privacy.py` (`_UPPER = "A-ZÄÖÜ"`)
- Always pass `encoding="utf-8"` to `read_text`, `write_text` and `open`; JSON writes use `ensure_ascii=False` (see `pipeline.py`, `harness.py`, `correct.py`)

**Linting:**
- Not configured. No linter, type checker or formatter runs in tooling or CI.
- Suppressions are inline and specific when they occur: `# noqa: E402` after `sys.path` manipulation in `tests/conftest.py` and `# noqa: E402` in `tests/test_offline.py`

## Import Organization

**Order (observed in `pipeline.py`, `extractor.py`, `app.py`, `tests/test_offline.py`):**
1. Standard library (`argparse`, `json`, `time`, `uuid`, `sqlite3`, `pathlib`, `dataclasses`)
2. Third-party packages (`anthropic` is imported lazily inside `LLM.client`; `yaml`; `pytest`; `mcp.server.fastmcp`; `PIL`, `pypdf`, `sklearn` are imported inside functions)
3. Local project modules, imported by name (`from config import CONFIG, DATA_DIR`, `from privacy import mask`)

**Patterns:**
- Local modules are imported with `from X import Y` (named imports), not `import X`. Exception: `tests/test_offline.py` imports modules directly when monkeypatching (`import harness, llm, reflection, sweep` inside the fixture in `tests/conftest.py`)
- Heavy or optional dependencies are imported inside the function that needs them to keep startup and offline paths light:
  - `anthropic` inside `LLM.client` (`llm.py`)
  - `sklearn` inside `_rank` (`memory.py`)
  - `PIL` inside `_image_block` (`ocr.py`)
- No path aliases; there is no package structure. Modules import each other directly because they sit in the repo root and `sys.path` includes it

## Error Handling

**Patterns:**
- Raise `RuntimeError` with a purpose prefix for model-level failures so the caller sees which step failed: `raise RuntimeError(f"{purpose}: model declined the request ({resp.stop_details})")` and the `max_tokens` cut-off case in `llm.py`
- Raise `ValueError` for unsupported input types: `ocr.py` (`Unsupported file type ...`)
- Use `SystemExit("message")` for user-facing CLI errors that should exit without a traceback: `compare.py`, `analysis.py`, `correct.py`
- Parse-tolerant helpers return `None` instead of raising: `normalize_date` in `grader.py` tries several date formats in a loop and falls through to `return None` for unknown values
- Validate and clamp model output rather than trust it: `extractor.py` clamps confidence to `[0, 1]` and normalizes the deadline with `normalize_date`
- Broad `except Exception` is used only at isolation boundaries, never to hide logic errors:
  - `sweep.py` around each letter, so one bad letter does not stop the sweep (prints `FAILED`)
  - `app.py` `Handler.do_POST`, which returns the error text as JSON with status 500 so the UI shows it
- Use `except ValueError:` (narrow) for parse fallbacks (`grader.py`)
- Config absence is not an error: `config.py` merges `config.yaml` over `config.example.yaml` only if it exists

**Logging/output:**
- Not used. No `logging` module. Use `print` for CLI progress and results (`sweep.py`, `reflection.py`, `pipeline.py`)
- Handler log lines in `app.py` go through `print("  " + fmt % args)`

## Logging

**Framework:** None (`print` only)

**Patterns:**
- CLI scripts print a human-readable line per step: `print(f"[{i}/{len(entries)}] {entry['id']:<22} {marks}  ({time.time() - started:.0f}s)")` (`sweep.py`)
- Cost and token accounting is written to a file, not the log: every model call appends one JSON line to `data/usage.jsonl` via `log_usage` in `llm.py`
- Do not add `print` calls inside library paths that tests exercise; return values or write to the trace/run files instead

## Comments

**When to Comment:**
- Explain *why* a rule exists, not what the code does. Examples: the Single-threaded note in `app.py` ("the SQLite memory connection is not shared across threads"), the leave-one-out note in `memory.py`, the "never cut the letter itself" note in `extractor.py`
- Inline comments are short and placed on the line they describe: `# ISO date string or None`, `# clearly under the cap: skip the counting call`, `# labelled identifiers: keep the label, mask the value`

**Module docstrings (required pattern):**
- Every Python module starts with a docstring. It states purpose, lists the CLI usage with examples, and describes the data written. Examples: `pipeline.py`, `sweep.py`, `reflection.py`, `correct.py`, `app.py`, `mcp_server.py`
- Keep the usage block as an indented code example (`    python sweep.py --harness v1`). `argparse` uses `description=__doc__` with `formatter_class=argparse.RawDescriptionHelpFormatter` so the docstring is the `--help` text (`pipeline.py`, `reflection.py`, `mcp_server.py`)

**Function docstrings:**
- Short, one line, only when the return value or contract is not obvious: `"""The k stored corrections whose letter is most similar to `text`."""` (`memory.py`), `"""Returns (prediction, info). ..."""` (`extractor.py`), `"""Score one prediction against one gold label."""` (`grader.py`)
- Docstrings and comments are written in English. Prompts and user-facing strings are in German (app UI, letter types) or English (explainer output, prompts) depending on the surface; the app's public copy is German

**JSDoc/TSDoc:** Not applicable (Python project)

## Function Design

**Size:** Functions are small and single-purpose, usually under 30 lines. The longest are `Handler` routes in `app.py` and `reflect` in `reflection.py`

**Parameters:**
- Keyword-only arguments for multi-field records and options, marked with `*` after the required positional args: `def add(self, *, source_id, letter_type, masked_text, field, wrong, right)` (`memory.py`), `def __call__(self, *, model, messages, system=None, ...)` (`llm.py`), `def apply_correction(result, field, value, consent, memory, gold_path=GOLD_PATH)`
- Dependencies are passed in, not created inside: `process(path, harness, llm, memory, language)` in `pipeline.py`, `sweep(harness, llm, memory, ...)` in `sweep.py`. This is what makes the offline tests possible (see `TESTING.md`)
- Default paths are module constants that tests override by monkeypatching or passing explicit paths (`trace_dir=`, `gold_path=`)

**Return Values:**
- Return plain `dict` records for results and traces; they are JSON-serialized directly
- Return tuples for `(value, info)` pairs: `extract` returns `(pred, info)`, `explain` returns `(explanation, usage)`
- Dataclass `Reply` for model replies: `.text`, `.data` (parsed JSON when a schema was given), `.usage`

## Module Design

**Exports:**
- No `__all__`. Public names are those without a leading underscore
- Each module owns one stage of the pipeline: `ocr.py` (letter to text), `privacy.py` (mask), `extractor.py` (prompt and extract), `explainer.py` (plain-language text), `ics.py` (calendar file), `memory.py` (corrections store), `grader.py` (scoring), `harness.py` (versioned prompt and rules)

**Barrel Files:** Not used. There is no `__init__.py` at the root; `tests/` has no `__init__.py` either

**Data-file conventions:**
- JSON is written with `indent=2` and `ensure_ascii=False`. JSONL is appended one record per line with `json.dumps(record) + "\n"` (`llm.py`, `sweep.py`, `correct.py`)
- Dates are ISO strings (`YYYY-MM-DD`) inside data and `time.strftime("%Y-%m-%dT%H:%M:%S")` for timestamps
- Configurable behaviour belongs in `config.example.yaml` (defaults, committed) with overrides in an uncommitted `config.yaml`
- Prompt texts are module-level constants named `PROMPT`, `BASE_PROMPT` or `JUDGE_PROMPT`, filled with `str.format` (`explainer.py`, `grader.py`) or concatenated lists of blocks (`extractor.py` `build_messages`)

## Patterns to Follow for New Code

- New pipeline stage: add a module at the repo root with a module docstring, a `process`-style function that takes `llm` and `memory` as parameters, and a `SCHEMA` dict if it calls the model with structured output
- New model call: go through `LLM.__call__` in `llm.py` with a `purpose=` string (this drives usage logging and the offline `FakeLLM` dispatch in `tests/conftest.py`); never call `anthropic` directly
- New persisted artifact: write under `DATA_DIR` (from `config.py`), use `encoding="utf-8"`, and keep only masked text (call `privacy.mask` before storing; see `pipeline.py`)
- New CLI entry point: `argparse` with `description=__doc__` and `RawDescriptionHelpFormatter`; `main()` under `if __name__ == "__main__":`
- New web route in `app.py`: add a branch in `do_GET` or `do_POST`, return through `self._json(...)`, and keep error responses as `{"error": "..."}`
- New MCP tool in `mcp_server.py`: decorate with `@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))` and put the logic in a plain function in `services.py` so it can be tested without the MCP server
