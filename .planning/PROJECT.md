# Behörden-Lotse (repo: BriefBuddy)

## What This Is

Behörden-Lotse is a German-language web app that guides students in Berlin through their BAföG process, from the first letter to the goal. A student uploads an official letter; the app reads it automatically, proposes a summary, the responsible authority (Behörde), the goal (Ziel) and the next milestone, each checked against curated official Berlin sources, and the student confirms or corrects every proposal with one click. Every confirmation or correction is a learning event, and a Lern-Dashboard shows whether the agent gets measurably better.

## Core Value

A letter goes in, and the student gets a correct, source-backed next step inside their BAföG case, confirmed by them, with every confirmation making the agent measurably better.

## Requirements

### Validated

<!-- Inferred from the existing codebase (.planning/codebase/). -->

- ✓ Read photos and PDFs of letters (text PDFs directly, scans via the vision model) — existing (`ocr.py`)
- ✓ Mask personal data (names, IBAN, addresses, phone, tax ID) before extraction and storage — existing (`privacy.py`), with known gaps
- ✓ Extract sender, deadline and required action with per-field confidence — existing (`extractor.py`)
- ✓ Plain-language explanation in German or English, labelled as AI-generated — existing (`explainer.py`)
- ✓ Calendar file (.ics) for each detected deadline — existing (`ics.py`)
- ✓ Correction memory with similar-example retrieval — existing (`memory.py`, `correct.py`)
- ✓ Evaluation loop: gold set, grading, rule reflection accepted only after a gold-set test, versioned harnesses, dashboard — existing (`sweep.py`, `grader.py`, `reflection.py`, `harness.py`, `viewer.py`)
- ✓ Token and cost logging per request — existing (`pipeline.py`, `llm.py`)
- ✓ Offline test suite (15 tests) with a fake model — existing (`tests/`)

### Active

<!-- v1 scope. Hypotheses until shipped. -->

- [ ] German web app with three tabs: Brief hochladen, Behördenübersicht, Lern-Dashboard
- [ ] Summary card with sender, deadline, action and Ziel; the student confirms or corrects it
- [ ] Authority assignment from a predefined Berlin Behörden list (canonical name, aliases, jurisdiction) with „Nicht in der Liste“
- [ ] Goal assignment: suggest an existing Ziel or a new one; the student confirms
- [ ] Behördenübersicht hierarchy: Behörde → Ziel → Meilenstein → Briefkarte (TODOs and deadlines on cards)
- [ ] BAföG (Berlin) milestone template built from official sources, each step with URL and retrieval date
- [ ] AI suggests the milestone for a new letter; the student confirms; manual ticking with undo
- [ ] Automated source fetching on a schedule (daily/weekly) from an allowlist of official domains, including PDFs; changes are flagged
- [ ] Team approves or discards flagged source changes in the Lern-Dashboard before the template changes
- [ ] Every confirmation and correction is stored as a learning event, only with consent
- [ ] Lern-Dashboard: learning-event history, first-try accuracy per checkpoint (summary, Behörde, Ziel, Meilenstein), source status
- [ ] Rule-version comparison on a labelled Berlin BAföG gold set with a held-out split
- [ ] One SQLite database for cases, milestones, sources and learning events
- [ ] Shared Python core that a future MCP server can call without duplicating logic
- [ ] Fix the consent bug and make correction writes consistent
- [ ] Remove the residence-registration pilot

### Out of Scope

- Cities other than Berlin — focus; sources and gold set stay checkable
- Life situations other than BAföG in v1 — focus; one goal type done well
- AI ticking milestones or adopting source changes without confirmation — no learning signal, and invented steps or deadlines have real consequences
- Side-task branches — a follow-up request (e.g. Unterlagen nachreichen) is a TODO on a card under the same milestone
- Mode for older people (Review I) — not part of the new flow; revisit in v2
- Counselling services (Beratungsstellen) as correctors — v2
- Reply and objection drafts (Antwortentwürfe, Widerspruch) — v2
- Public deployment, multi-user accounts — local single-user demo until access control and retention exist
- MCP tool in Claude Desktop / claude.ai connector — after the v1 slice; v1 only keeps the core MCP-ready
- Live fetching during a request — slow and fragile; checks run against the stored copy

## Context

- Capstone project (USW Capstone, HTW Berlin), team of four. Project Review I was on 2026-12-15; the progress presentation is on **2027-01-05**, graded on problem/idea, goals achieved, evidence, decisions, changes/limits and verifiable next steps.
- The codebase began as BriefBuddy (single-letter understanding with a self-improving extraction loop). An uncommitted residence-registration pilot (`services.py`, `mcp_server.py`) proved that the web app and an MCP server can share one function; it is being removed.
- Current evidence: 12 invented letters from six authorities; baseline v0 at about 92 % correct fields with memory vs 75 % without; 100 % deadlines found; about 0.03 cents per letter.
- Known issues (`.planning/codebase/CONCERNS.md`): consent bug in `correct.py`; triple writes (SQLite, JSONL, JSON) can diverge; masking misses standalone names and happens after vision OCR; single-threaded server; no user separation.
- Decision record: `.planning/feedback/2026-12-18-new-workflow.md`. Presentation draft: https://claude.ai/artifact/3qkk38N82kDazetKy2BLdE
- Shared memory for Codex: `~/.codex/shared-memory/BriefBuddy.md` mirrors the GSD state.

## Constraints

- **Timeline**: Demo-able thin slice by 2027-01-05 (upload → confirm → Behörde → Ziel → card in Übersicht; milestones displayed) — the progress presentation is graded
- **Tech stack**: Python, standard-library HTTP server, SQLite, Anthropic SDK; no new framework — keep the architecture simple and build on existing modules
- **Scope**: Berlin only, BAföG only — sources and test set must be checkable by a small team
- **Language**: UI in German, documentation in English
- **Privacy**: Store only masked text and only with consent; original photos are never stored
- **Sources**: Fetch only from an allowlist of official domains, at low frequency, respecting robots.txt and terms of use
- **Budget**: Hosted model usage stays small (weekly cost warning already exists)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Own web app first, Claude via MCP as a second entry point on the same core | Confirmation flow and Lern-Dashboard need their own UI; demo independent of a Claude plan | — Pending |
| Berlin only, BAföG only | Few responsible offices, checkable sources, feasible gold set | — Pending |
| Automate the work, not the decision: AI proposes, student confirms | Confirmations are the learning signal and the safety net | — Pending |
| Milestones from a curated, source-backed template, not a free AI plan | Invented deadlines have real consequences | — Pending |
| Scheduled source fetching plus stored copies; team approves changes in the Lern-Dashboard | Automated and current, without unchecked changes or demo risk | — Pending |
| No side-task branches | Simpler hierarchy; follow-ups are TODOs on cards | — Pending |
| One SQLite database; HTML moved out of `app.py` | Today data is split over JSON, JSONL and SQLite | — Pending |
| Drop the residence-registration pilot | Two products at once was too much | — Pending |
| Thin end-to-end slice for the 05.01 demo | Jury sees the new direction working | — Pending |
| GSD runs in Claude Code; Superpowers brainstorming style for design questions; Codex reads shared memory | One planning source of truth across tools | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-18 after initialization*
