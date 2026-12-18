# Behörden-Lotse

Behörden-Lotse guides residents in Germany from an administrative task to the responsible office and the official next step.

- **Pilot:** Register a new main residence after a move within Germany. Choose Berlin or Hamburg to get the responsible authority, an online registration link, and the in-person alternative. Other locations go to Servicesuche Bund. The pilot uses a small catalog of official links and needs no model for the lookup.
- **Letter assistant:** Upload an official letter for an explanation, extracted deadline and action, and a calendar file.

## MCP feasibility

- **Local prototype:** The optional read-only MCP server exposes the same pilot lookup as the web app. Install it with `python -m pip install -r requirements-mcp.txt`, then use `python mcp_server.py` for stdio or `python mcp_server.py --http` for `http://127.0.0.1:8001/mcp`.
- **Claude:** Claude can call remote custom connectors, including one on the Free plan. Claude web needs an internet-reachable HTTPS endpoint. The prototype returns structured results. An interactive card would require the MCP Apps UI extension. [Claude connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview)
- **Broader routing:** Use PVOG's public search API to resolve the municipality to an official regional key (ARS), then retrieve the matching service, responsible organizations, and online channels. Ask for clarification when municipality or service matches are ambiguous. [PVOG search API](https://docs.fitko.de/pvog/docs/suchdienst/technisches_design/schnittstellen/if_010_if_016/)
- **Submission:** Use the official portal for citizen identity checks and submission in the pilot. Direct submission through FIT-Connect would require a supported receiving authority, the service's data schema, and production onboarding. [Online residence registration](https://wohnsitzanmeldung.gov.de/) · [FIT-Connect onboarding](https://docs.fitko.de/fit-connect/docs/Anbindung/Anleitung/)

## Letter assistant

Turns a photo or PDF of a German official letter (Finanzamt, Bürgeramt, Krankenkasse,
Rundfunkbeitrag, Jobcenter, Landesamt für Einwanderung) into one result card:

| Field | Example |
|---|---|
| Sender | Finanzamt Berlin-Mitte |
| Deadline | 2027-01-15 (plus an `.ics` calendar file) |
| Required action | Submit the missing receipts for the 2025 income tax return |
| Plain explanation | 3 sentences in simple English or German, labelled as AI-generated |

It gets more accurate with every user correction. **We do not train or fine-tune a model.**
The letter assistant uses Claude (a hosted LLM) and improves it *in context*. Each letter request carries:
- a fixed instruction prompt,
- the 3 most similar past corrections (retrieved from memory),
- a few short rules, each kept only if it measurably improves the test score.

Built on the workshop template `09_Self_Improving_Agents`, with the same loop:
**measure → diagnose → mutate → re-measure → compare**, every step saved to disk.

---

## Quickstart (run the app locally)

Commands are for **Windows Command Prompt (cmd)**. On macOS/Linux, see the note under each step.

### 1. One-time setup
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
```
`pytest` runs offline tests with a fake model, so it needs no API key. Expected result: `15 passed`.
*macOS/Linux:* `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`

### 2. API key (every teammate needs their own)
Create a key at console.anthropic.com → API Keys. Ask the account owner to invite you to the
team organisation so billing stays in one place. Then run this **once**:
```
setx ANTHROPIC_API_KEY "sk-ant-..."
```
**Close the terminal and open a new one** (in VS Code: trash-can icon, then a new terminal).
Programs that are already running keep the old key until you restart them.
Check: `echo %ANTHROPIC_API_KEY:~0,10%` should print the start of your key.
*macOS/Linux:* add `export ANTHROPIC_API_KEY="sk-ant-..."` to `~/.zshrc` or `~/.bashrc`.
*PowerShell:* `[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY","sk-ant-...","User")`.

Never paste the key into chat, code or git. `401 invalid x-api-key` means the key is wrong, or
the program was started before you set the key: restart it.

### 3. Start the web app
```
.venv\Scripts\python.exe app.py
```
Your browser opens **http://localhost:8000**. Then:
1. Drop a photo, PDF or `.txt` letter, or pick a sample letter, and click **Read letter**.
2. You get the result card: sender, deadline and action, each with a confidence bar, the
   3-sentence explanation and an **Add to calendar (.ics)** link.
3. Something wrong? Enter the right value, tick the consent box and click **Save correction**.
   Similar letters will now get this correction as an example.
4. **📈 Evaluation dashboard** in the header shows the test results (see below).

Options: `--port 8080`, `--no-open` (don't open the browser), `--offline` (no API calls; canned
answers for the sample letters only, shown with a red "OFFLINE MODE" badge; a backup if the
Wi-Fi fails during a demo).

### Command-line alternative
```
.venv\Scripts\python.exe pipeline.py gold\samples\finanzamt_01.txt
.venv\Scripts\python.exe pipeline.py C:\Users\you\Downloads\brief.jpg --lang de
.venv\Scripts\python.exe correct.py <result_id> --field deadline --value 2027-01-15
```

---

## Architecture

```
 ┌──────────────────────────── USING THE APP (one letter) ─────────────────────────────┐
 │                                                                                     │
 │  Browser ──upload──► app.py (local web server, http://localhost:8000)               │
 │                        │                                                            │
 │                        ▼                                                            │
 │   ocr.py ──► privacy.py ──► extractor.py ──────────► explainer.py ──► result card   │
 │   photo/PDF   mask names,    sender, deadline,        3 plain            + .ics     │
 │   → text      IBAN, IDs …    action + confidence      sentences                     │
 │   (Haiku       (no AI,       (Haiku)                  (Haiku)                       │
 │    vision)     regex)          ▲            ▲                                       │
 │                                │            │                                       │
 │                    3 similar   │            │ learned rules                         │
 │                  corrections   │            │ (harnesses/v1.json …)                 │
 │                                │            │                                       │
 │   "Save correction" ──► correct.py ──► memory.py (SQLite, data/memory.db)           │
 │    (with consent)                                                                   │
 └────────────────────────────────┬────────────────────────────┬───────────────────────┘
                                  │                            │
 ┌──────────────────────── TESTING / IMPROVING (the "exam") ───┼───────────────────────┐
 │                                 │                            │                      │
 │  gold/letters.jsonl ──► sweep.py ──► grader.py ──► runs/runs.jsonl ──► viewer.py    │
 │  (12 test letters      (runs every   (right or      (one line of       (dashboard,  │
 │   with known right      letter)       wrong per      scores per run)    📈 in app)  │
 │   answers)                            field)                                        │
 │                             │                                                       │
 │                             └──► seed_memory.py: mistakes → memory (as if users     │
 │                                  had corrected them)                                │
 │                             └──► reflection.py (Sonnet): proposes rules, re-runs    │
 │                                  the exam, keeps a rule only if the score holds     │
 └─────────────────────────────────────────────────────────────────────────────────────┘
```

| Part | File | Model |
|---|---|---|
| Web app | `app.py` | none (Python standard library server) |
| OCR | `ocr.py` | `claude-haiku-5-5` vision (digital PDFs: text read directly, no AI) |
| Privacy masking | `privacy.py` | none (regex) |
| 1. Extraction agent | `extractor.py` | `claude-haiku-5-5`, structured JSON output, confidence per field |
| 2. Explainer agent | `explainer.py` | `claude-haiku-5-5` |
| 3. Memory | `memory.py` | none (SQLite + TF-IDF text similarity) |
| 4. Reflection agent | `reflection.py` | `claude-sonnet-5-5` |
| 5. Exam / evaluation | `sweep.py`, `grader.py`, `analysis.py`, `compare.py`, `viewer.py` | `claude-haiku-5-5` only as the judge for the free-text action field |

Which model runs where is set in `config.example.yaml`.

---

## Testing: what each test means and how to read it

There are two kinds of tests:

| Test | Question it answers | Needs API key? |
|---|---|---|
| `pytest` | Does the code work? (fake model, no internet) | No |
| `sweep.py` and the rest | How *good* is the AI, and does it get better? | Yes (costs ~€0.01 per run) |

### Key ideas
- **Gold set** (`gold/letters.jsonl`): 12 test letters where we already know the right
  sender, deadline and action. It's the exam with an answer key.
- **Sweep**: one full exam run. The AI reads all 12 letters, and every field is graded right or wrong.
- **Baseline**: the first sweep, before any improvement. Every later score is compared to it.
- **Memory on vs. off**: in the app, memory is **always on**. Turning it off only in the exam
  gives a control group. Same letters, same prompt, with and without memory: the difference
  (the **learning gain**) is what memory contributes. Without it, we couldn't tell whether
  memory helps or Claude would have been right anyway.
- **No cheating** (leave-one-out): while a letter is tested, its own corrections are hidden.
  Memory can only help through *other, similar* letters.
- **Harness version** (`v0`, `v1`, …): `v0` is the base prompt; `v1` = `v0` + rules from the
  reflection step.

### Ready-to-paste: the full test run
Run these one at a time, in order (cmd, project folder). The order matters: step 2 uses step 1's
results, and `--fresh` makes a sweep re-test letters it has already done.
```
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe sweep.py --fresh --note "baseline v0"
.venv\Scripts\python.exe seed_memory.py --harness v0
.venv\Scripts\python.exe sweep.py --no-memory --note "v0 memory off"
.venv\Scripts\python.exe sweep.py --fresh --note "v0 memory on (seeded)"
.venv\Scripts\python.exe compare.py --learning-gain v0
.venv\Scripts\python.exe analysis.py --harness v0
.venv\Scripts\python.exe viewer.py
```
| Step | What it does |
|---|---|
| `pytest` | checks the code with a fake model |
| `sweep.py` (1st) | **baseline**: exam with today's prompt |
| `seed_memory.py` | turns the baseline's mistakes into memory entries, as if users had corrected them |
| `sweep.py --no-memory` | exam with memory **off** (control group) |
| `sweep.py --fresh` (memory on) | exam with memory **on** |
| `compare.py --learning-gain` | on minus off = what memory adds |
| `analysis.py` | lists every mistake, cost per letter, budget warning |
| `viewer.py` | writes `dashboard/index.html` (also under 📈 in the app) |

Optional, about 10 minutes: let the AI write its own rules, then test them.
```
.venv\Scripts\python.exe reflection.py --from v0 --to v1
.venv\Scripts\python.exe sweep.py --harness v1 --note "v1 learned rules"
.venv\Scripts\python.exe compare.py --baseline v0 --candidate v1
.venv\Scripts\python.exe viewer.py
```
Quick smoke test with only 3 letters: `.venv\Scripts\python.exe sweep.py --limit 3`.

### How to read a sweep result
```
12 letters  overall 75.0%  sender 83.3%  deadline 100.0%  action 41.7%  deadline miss 0.0  EUR/letter 0.00017
```
| Part | Meaning |
|---|---|
| `12 letters` | how many test letters were graded |
| `sender 83.3%` | right sender in 10 of 12. Graded by exact match after normalising spelling. |
| `deadline 100.0%` | right deadline date in 12 of 12 (or correctly "no deadline") |
| `action 41.7%` | the "what to do" sentence matched in 5 of 12. Graded by an AI judge, see below. |
| `overall` | average of the three fields |
| `deadline miss` | share of letters that *have* a deadline where we found none or the wrong one. **The most important number**: a missed deadline is the worst failure for a user. 0.0 = never missed. |
| `EUR/letter` | API cost per letter for extraction (here €0.00017, about 6,000 letters per €1) |

With 12 letters, **one letter = about 8 percentage points**. Treat small differences as an early
sign, not proof. Use `--strict` in `reflection.py` and grow the gold set (up to 50 real
letters) for firmer numbers.

**Always read the reasons, not just the score.** Every graded field has a `reason` in
`traces/<version>.jsonl`. Our first baseline scored action at 41.7%. The reasons showed the AI's
answers were correct but *more detailed* than the answer key ("…and bring your old ID"), and
the judge counted that as wrong. We fixed the judge prompt in `grader.py` so that correct
extra details are accepted, and re-ran the baseline.

### How to read the dashboard (📈 in the app, or `dashboard/index.html`)
- **Accuracy curve**: one point per sweep, in order. It should go up as memory and rules are added.
- **Latest numbers**: the newest run's accuracy per field, deadline miss rate, cost.
- **Learning gain**: memory on vs. off for the same version. Positive = memory helps.
- **Rule decisions**: every rule the reflection step proposed, with its measured score and
  whether it was **kept** or **rejected**.
- **All runs**: table of every sweep with its note (the `--note` text).

Each sweep adds one line to `runs/runs.jsonl`. It holds only numbers, never letter text,
so **commit it**: it's the history for the progress presentations.

---

## Gold set

`gold/letters.jsonl` has one letter per line:

```json
{"id": "finanzamt_01", "letter_type": "finanzamt", "source": "synthetic",
 "text": "Finanzamt Berlin-Mitte\n...",
 "gold": {"sender": "Finanzamt Berlin-Mitte", "deadline": "2027-01-15",
          "action": "Submit the missing receipts for the 2025 income tax return"}}
```

- `deadline` is an ISO date or `null` (nothing to do). `action` is in English and starts with
  a verb. If there is no task, it is `"No action required"`.
- The 12 letters shipped here are **synthetic and fictitious** (made-up people, IDs and
  insurer). Replace or extend them with up to 50 real letters, **anonymised by hand** before
  they are committed. The automatic masking is a safety net, not a guarantee.
- `gold/samples/*.txt` are the same letters as plain files, for trying the app.
- A correction saved with consent (app or `correct.py`) appends the letter to the gold set with
  `"source": "user"`. Review these entries before the final evaluation: only the corrected field
  was checked by a person.

## Privacy (DSGVO) and AI Act

- **Masking first.** `privacy.mask()` runs right after OCR, before extraction, storage or
  retrieval. It masks names after Herr/Frau, the recipient address block, street addresses,
  postcodes, IBAN, tax numbers and IDs, file numbers, e-mail, phone numbers and birth dates.
  It is regex-based and cannot catch a bare name on its own line.
- **Originals are never stored.** The app writes an upload to a temp file, processes it and
  deletes it. Only the masked text and the result are kept (`data/results/`).
- **Consent.** A correction is used for learning or testing only after explicit consent.
  Without consent it only counts toward the correction rate.
- **Transparency (Art. 50 AI Act).** Every explanation carries an "AI-generated, not legal
  advice" label.
- **Data leaves the machine.** The letter text and image go to the Anthropic API. Before a
  pilot with real users, check the data-processing terms and EU processing options
  (`inference_geo`) and record the decision.
- Everything under `data/` is git-ignored.

## Token budget

- One letter costs about 1,400 tokens for extraction. Memory adds at most 3 short excerpts
  (`memory_examples`), so the prompt does not grow with the number of corrections.
- Hard cap per extraction prompt (`token_cap_per_letter`, default 4000). If the prompt is too
  long, retrieved examples are dropped first. The letter itself is never cut: a prompt still
  over the cap is flagged `over_cap`.
- Every request is logged with tokens and € in `data/usage.jsonl`. `analysis.py` warns when the
  last 7 days cost more than `weekly_budget_eur`.

To change a setting, copy `config.example.yaml` to `config.yaml` and edit only the keys you
need. `config.yaml` is git-ignored.

## Project layout

```
app.py          web app (upload, result card, correction, dashboard link)
config.py / config.example.yaml   settings (config.yaml overrides, optional)
llm.py          Anthropic client wrapper, usage + cost log
ocr.py          file -> text
privacy.py      masking
harness.py      versioned extraction setup: base prompt, rules, memory on/off, k
extractor.py    extraction agent
explainer.py    explainer agent
ics.py          calendar file
memory.py       corrections store + similarity search
pipeline.py     one letter end to end (CLI)
correct.py      user correction with consent (CLI)
grader.py       field scoring (incl. the AI judge for "action")
sweep.py        exam runner -> traces/, runs/runs.jsonl
analysis.py     metrics, mistakes, pilot correction rate, budget
reflection.py   rule proposal + gold-set gate -> harnesses/, rules/
compare.py      paired comparison, learning gain
seed_memory.py  bootstrap memory from gold-set mistakes
viewer.py       dashboard/index.html
tests/          offline tests with a fake LLM
```

Tracked in git: code, `gold/`, `harnesses/`, `rules/`, `runs/`. Derived and regenerable:
`traces/`, `analysis/`, `comparisons/`, `dashboard/`. Private: `data/`.

## Known limits

- The model's output varies from run to run. On 12 letters, one letter is about 8 percentage
  points per field, so treat single-letter changes as noise, or use `--strict` in the rule gate.
- The action judge is itself a model. Spot-check its verdicts in `traces/*.jsonl` (`reason`).
- Relative deadlines that depend on delivery ("ein Monat nach Bekanntgabe") are ambiguous.
  The gold set labels them `null` when the reader doesn't have to act.
- Some gold labels are a judgement call, e.g. sender "Bürgeramt Mitte" when the letterhead
  says "Bezirksamt Mitte von Berlin".

## Next steps

React frontend and FastAPI backend in place of `app.py`, PostgreSQL + pgvector in place of
SQLite + TF-IDF (`memory.Memory` keeps the same interface), login, Tesseract as an offline OCR
fallback, and a gold set of 50 real, anonymised letters.
