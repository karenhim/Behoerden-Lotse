---
last_mapped_commit: d3228b3a4cafe52e59af2847dae9f33339149971
last_mapped_at: 2026-12-18
---
# Testing Patterns

**Analysis Date:** 2026-12-18

## Test Framework

**Runner:**
- pytest (`pytest>=8.0` in `requirements.txt`)
- No pytest config file (`pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini` absent). Test discovery uses defaults: `tests/test_*.py` and `test_*` functions
- Cache directory `.pytest_cache/` exists at the repo root and is git-ignored

**Assertion Library:**
- Plain `assert` statements (pytest rewriting). No `unittest` classes, no assertion helpers
- `pytest.raises` is not used in the current suite; `pytest` is imported only for the `@pytest.fixture` decorator

**Run Commands:**
```bash
.venv\Scripts\python.exe -m pytest -q                 # Run all offline tests (Windows, from repo root)
.venv\Scripts\python.exe -m pytest -q tests/test_offline.py::test_sweep_and_summary   # One test
python -m pytest -q                                    # Same, if the venv is activated
python sweep.py --limit 3                              # Live smoke test: 3 gold letters, needs ANTHROPIC_API_KEY
```
- Expected result on a clean run: `15 passed` (documented in `README.md`). Count matches the 15 test functions in `tests/test_offline.py`
- Watch mode: not configured
- Coverage: not configured (see Coverage)

## Test File Organization

**Location:**
- Separate from source: all tests in `tests/`. Source modules stay in the repo root
- There are no co-located `test_*.py` files

**Naming:**
- Module: `tests/test_offline.py` (describes the scope: tests that need no API key)
- Functions: `test_<subject>_<behaviour>` in snake_case, for example `test_normalize_date_formats`, `test_sender_match_is_normalised_and_allows_more_specific`, `test_null_deadline_matches_null`, `test_memory_search_finds_similar_and_excludes_source`, `test_reflection_strict_rejects_neutral_rule`
- Section headers in the test module use comment banners: `# --- grader ---...`, `# --- privacy ---...`, `# --- memory ---...`, `# --- calendar ---...`, `# --- sweep, reflection gate, corrections (fake LLM) ---...`. Keep this grouping when adding tests

**Structure:**
```
tests/
├── conftest.py          # sys.path setup, FakeLLM, `isolated` fixture
└── test_offline.py      # 15 tests grouped by module: grader, privacy, memory, extraction prompt, calendar, sweep/reflection/corrections
```

Shared test data is not in `tests/`. The real gold file `gold/letters.jsonl` (12 entries) and `gold/samples/*.txt` are read directly by tests (`load_gold()`, `test_gold_letters_keep_their_deadlines_after_masking`).

## Test Structure

**Suite Organization:**
```python
"""Tests that need no API key: scoring, masking, memory, calendar, rule gate."""
import json
from datetime import date

from correct import apply_correction
from grader import grade, normalize_date, sender_correct, word_overlap
from memory import Memory
# ... project imports come directly, after the stdlib block

# --- grader -----------------------------------------------------------------

def test_normalize_date_formats():
    assert normalize_date("15.01.2027") == "2027-01-15"
    assert normalize_date(None) is None
```

**Patterns:**
- Module docstring names what the file covers (see `tests/test_offline.py`)
- Setup: construct real objects with `tmp_path` (`Memory(tmp_path / "m.db")`) or a fixture
- Multiple related assertions per test are common; group them with a blank line and a comment when they check different sub-behaviours
- Test bodies build a small input inline, call one function, then assert on the output dict keys (`scores["deadline"]["correct"]`)
- No explicit teardown: `tmp_path` and `monkeypatch` clean up automatically

**Assertion style:**
- Equality for exact outputs: `assert normalize_date("15.01.2027") == "2027-01-15"`
- Membership for text containment in generated prompts or files: `assert "DTSTART;VALUE=DATE:20270115" in ics`
- Ordering for prompt construction: `assert content.index("bis zum") < content.index("Brieftext") < content.index("LETTER BODY")`
- Negative assertions for leakage checks: `assert secret not in masked` in `test_mask_removes_personal_data_but_keeps_deadline_and_sender`
- Loop-based assertions with a message on failure: `assert secret not in masked, secret` and `assert date...in mask(e["text"]), e["id"]`

## Mocking

**Framework:** No mocking library (no `unittest.mock`, no `pytest-mock`). Doubles are hand-written classes plus pytest `monkeypatch`

**Fake model: `FakeLLM` in `tests/conftest.py`**
- Stands in for `llm.LLM` and is called with the same keyword signature: `__call__(self, *, model, messages, purpose="", **kw)`
- Dispatches by the `purpose` string used in production code (`extraction`, `judge`, `reflection`, `explainer`). An unknown purpose raises `AssertionError` so new model calls cannot slip through untested
- For `extraction`, it finds the gold entry by matching the first 40 masked characters of the letter inside the prompt, then returns the gold fields. It simulates a model that misses deadlines unless the prompt contains the rule text (`bis zum`), which is how the rule gate is tested
- Returns `Reply(text=..., data=..., usage=...)` the same way `llm.LLM` does
- `count_tokens` returns a constant `1000`, so the token-cap loop in `extractor.py` is exercised without the API

```python
class FakeLLM:
    def __init__(self, gold, proposals=None):
        self.gold = gold
        self.proposals = proposals or []
        self.calls = []

    def __call__(self, *, model, messages, purpose="", **kw):
        self.calls.append(purpose)
        content = messages[0]["content"]
        if purpose == "extraction":
            entry = next(e for e in self.gold if mask(e["text"])[:40] in content)
            ...
        raise AssertionError(f"unexpected purpose {purpose}")
```

**Fixture: `isolated` in `tests/conftest.py`**
- Redirects every file the code writes to `tmp_path` with `monkeypatch.setattr` on module attributes:
  - `harness.HARNESS_DIR`
  - `sweep.RUNS_PATH`
  - `reflection.RULES_DIR`
  - `llm.USAGE_PATH`
- Use it for any test that calls `sweep`, `reflect`, or anything that could write to `runs/`, `harnesses/`, `rules/` or `data/`
- Patch the module attribute where the code reads it. Patch `sweep.RUNS_PATH`, not `runs.jsonl` directly

**Fixture: `fake_llm_cls`**
- Returns the `FakeLLM` class (not an instance) so each test constructs it with its own gold list and proposals: `fake_llm_cls(gold, proposals)`

**What to Mock:**
- Anything that calls the network: `LLM` (Anthropic API), `count_tokens`, the reflection proposer, the judge
- File destinations under `DATA_DIR`, `runs/`, `harnesses/`, `rules/`, `traces/`: redirect with `monkeypatch` or pass `tmp_path`-based arguments (`trace_dir=`, `gold_path=`, `path`)

**What NOT to Mock:**
- Pure logic: `grader.py` scoring, `privacy.mask` (the regex masking is tested against real text), `ics.make_ics`, `memory.Memory` (real SQLite in `tmp_path`), `TfidfVectorizer` similarity in `Memory.search`
- Gold data: tests read the real `gold/letters.jsonl` so changes to labels or masking are caught

## Fixtures and Factories

**Test Data:**
- Inline dicts for small records. Example from `test_correction_with_and_without_consent`:
```python
result = {"id": "abc", "letter_type": "finanzamt", "masked_text": "Finanzamt ...",
          "prediction": {"sender": "Finanzamt X", "deadline": None, "action": "Pay"},
          "corrected": False}
```
- Inline German letter text for masking tests, covering each rule in `privacy.py` (Steuernummer, IBAN, Steuer-ID, phone, e-mail, birth date, street, PLZ, `Herr` name)
- Gold entries loaded from `gold/letters.jsonl`. Each JSON line has `id`, `letter_type`, `source` (`synthetic` or `user`), `text` and `gold` (`sender`, `deadline`, `action`)

**Location:**
- No factories module. Build fixtures inline or in `conftest.py`
- Shared helpers and fakes belong in `tests/conftest.py`; keep test-specific data in the test file

## Coverage

**Requirements:** None enforced. No coverage tool in `requirements.txt` and no threshold

**View Coverage:**
```bash
.venv\Scripts\python.exe -m pip install pytest-cov
.venv\Scripts\python.exe -m pytest -q --cov=. --cov-report=term-missing
```
(Coverage is not part of the project setup; the command above is only what to run if coverage is needed.)

**Modules with no direct test coverage in `tests/test_offline.py`:**
- `app.py` (HTTP handler, routes, upload handling)
- `services.py` (`residence_route`) and `mcp_server.py` (MCP tool wrapper)
- `ocr.py` (PDF text layer, image transcription, `read_letter` dispatch)
- `explainer.py`
- `llm.py` (except the `Reply` dataclass import): `cost_eur`, `log_usage`, `LLM.__call__` refusal and max-token branches
- `pipeline.py` (`process`, `format_card`), `extractor.py` only indirectly through `sweep`
- `analysis.py`, `viewer.py`, `compare.py`, `seed_memory.py`, `correct.py` (only `apply_correction` is tested)

Add tests for `services.residence_route` first: it is pure logic, returns fixed dicts, and has no network calls.

## Test Types

**Unit Tests:**
- Pure functions and small classes: `normalize_date`, `sender_correct`, `word_overlap`, `mask`, `make_ics`, `build_messages`, `Memory`, `apply_correction`, `grade`
- Scope: one function or class, no network, no real `data/` writes

**Integration Tests (offline):**
- Sweep and reflection run end to end with `FakeLLM` over the whole gold set: `test_sweep_and_summary`, `test_reflection_keeps_helpful_rule_and_rejects_harmful`, `test_reflection_strict_rejects_neutral_rule`
- These check behaviour, not exact numbers: for example `assert s["accuracy"]["sender"] == 1.0` and `assert s["accuracy"]["deadline"] < 1.0` (the fake drops deadlines that need a rule)
- They write traces and run logs into `tmp_path` through `isolated`

**Live evaluation (not pytest):**
- `sweep.py` runs the real model over `gold/letters.jsonl` and appends a summary to `runs/runs.jsonl` (tracked in git). This is the accuracy curve, not a unit test
- `reflection.py` uses the larger model to propose rules, then accepts only rules that do not reduce accuracy (`--strict`: only ones that raise it)
- `compare.py` compares two traced runs on the letters both traced; writes `comparisons/<a>_vs_<b>.json`
- `grader.py` scores with an LLM judge for `action` when `judge` is passed; offline tests use word overlap (`>= 0.5`) instead

**E2E Tests:**
- Not used. Manual check: run `python app.py --offline` for canned answers on the samples, or `python app.py` for the live path

## Gold Set as Evaluation Data

- `gold/letters.jsonl` (12 letters) is the regression set for extraction. Changing a label or the masking rules can change scores, so re-run `python sweep.py` and check `runs/runs.jsonl`
- Corrections given with consent are appended to this file by `correct.py` with `source: "user"` and id `user-<result id>`. Review them before using the set for a final evaluation
- `sweep.py` excludes a letter's own correction from memory while testing that letter (`exclude_source=entry["id"]`). Keep this when changing `Memory.search`; a test (`test_memory_search_finds_similar_and_excludes_source`) covers the exclusion
- Test letters must stay anonymised. `gold/samples/*.txt` contain synthetic names (`Max Mustermann`, `Beispielweg 12`)

## Common Patterns

**Testing a masking rule:**
```python
def test_mask_removes_personal_data_but_keeps_deadline_and_sender():
    masked = mask(text)
    for secret in ("Mustermann", "Beispielweg 12", "10115"):
        assert secret not in masked, secret
    assert "15.01.2027" in masked   # what must survive
```

**Testing a rule gate (fake model + harness rules):**
```python
llm = fake_llm_cls(gold, proposals)
log = reflect("v0", "v1", llm, Memory(isolated / "m.db"), trace_dir=isolated / "traces",
              gold_path=GOLD_PATH)
kept = [t["rule"] for t in log["trials"] if t["kept"]]
assert proposals[1]["rule"] in kept
```

**Testing persistence (SQLite memory):**
```python
def test_memory_search_finds_similar_and_excludes_source(tmp_path):
    m = Memory(tmp_path / "m.db")
    m.add(source_id="a", letter_type="finanzamt", masked_text="...", field="deadline",
          wrong=None, right="2027-01-15")
    hits = m.search("Finanzamt: fehlende Belege zur Steuererklärung", k=1)
    assert hits[0]["source_id"] == "a"
```

**Testing consent-gated writes:**
```python
apply_correction(dict(result), "deadline", "15.01.2027", False, memory, gold_path)
assert memory.count() == 0 and gold_path.read_text(encoding="utf-8") == ""
```
Always test both the consent-false path (nothing stored) and the consent-true path.

**Error testing:**
- Not established in the suite. For new error paths, use `pytest.raises(RuntimeError, match="max_tokens")` against a `FakeLLM`-style double that returns a stop reason, or `pytest.raises(SystemExit)` for CLI-facing errors such as `compare.py`

**Async Testing:** Not applicable; the codebase is synchronous (`http.server` is single-threaded by design in `app.py`)

## Adding Tests

1. Add the test to `tests/test_offline.py` under the matching banner, or create `tests/test_<area>.py` for a new area
2. Use `tmp_path` for any file; use the `isolated` fixture for anything that calls `sweep`, `reflect` or writes to `runs/`, `harnesses/`, `rules/` or `data/`
3. Never call the live API in a test. Route model calls through the `llm` argument so `FakeLLM` can answer them, and add a `purpose` branch to `FakeLLM` for any new purpose
4. Keep the expected count in `README.md` ("15 passed") in step with the number of test functions
5. Run `.venv\Scripts\python.exe -m pytest -q` before and after a change
