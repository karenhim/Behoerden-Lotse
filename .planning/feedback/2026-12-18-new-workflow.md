# New workflow and feedback (2026-12-18)

Source: the user's input to Codex, Codex's roadmap proposal, Claude's critique, and the user's decisions.

## 1. User input (original, given to Codex)

### Update
- App has a navbar:
  1. Upload Letter
  2. Behörde Übersicht
  3. Admin dashboard for self-learning (transparency: see how the agent gets better every time). Can also see logs / history of past inputs.
- The Brief-Zusammenfassung card gets one more column: goal / Ziel. It references what already exists in the Übersicht, or creates a new one if no mapping is found.
- Make the architecture SIMPLE and reduce complexity.
- Web app in German.
- Documentation in English for now.

### New user flow
(`*` = learning checkpoint for the learning loop, `%` = question for Codex)

Upload a letter → Behörden-Lotse reads it → outputs a summary and asks the user for confirmation* → AI maps the case to the Behörden-Übersicht → button to report an incorrect mapping, with user input of the correct Behörde*.
% Is a predefined Behörden list helpful / efficient to reduce errors and help mapping?
→ Dashboard shows the letter summary card and creates a next-steps plan until the user reaches the goal. The user can tick off a milestone.
→ If the user uploads a letter detected to belong to the next milestone, the AI maps it to the milestone and checks it off.
→ If the letter is a side task that does not belong to the milestone (e.g. Daten nachreichen), a new branch is created for it (if they share a goal).

### Architecture of the Behörden-Übersicht (highest to lowest)
Behörde → Ziel (goal confirmed) → Milestone → Letter summary cards (clear TODOs and deadlines)

## 2. Codex output (roadmap proposal)

| Phase | Deliverable |
|---|---|
| 1. Confirm and organize letters | German web app with Brief hochladen, Behördenübersicht, and Lern-Dashboard in the navbar. Add Ziel to the summary card. After confirmation, suggest an existing goal or a new one for the user to confirm. Let the user correct the assigned authority. |
| 2. Guide users to their goal | Start with BAföG. Show officially sourced next steps under Behörde → Ziel → Meilenstein → Briefkarten, with clear tasks and deadlines. Let users tick off milestones. A new letter can mark a milestone complete when it explicitly confirms completion, with an undo option. A request such as „Unterlagen nachreichen" becomes a side task under the same goal. |
| 3. Show what the agent learns | Admin history with redacted input records, summary confirmations, mapping corrections, and rule versions. Track summary accuracy and mapping accuracy separately. Compare rule versions on the same evaluation letters so the dashboard shows whether a change improved results. |

A small predefined Behörden list is helpful: canonical name, common sender aliases, jurisdiction where relevant, plus „Nicht in der Liste". One web app and one database for cases, milestones, and learning events. Letter reading, case matching, and official-source checks stay separate steps; MCP can expose them later. Docs in English, UI in German.

## 3. Claude critique (summary)

1. The uncommitted residence-registration pilot (`services.py`, `mcp_server.py`, `app.py` changes) conflicts with the BAföG-first flow.
2. AI-written next-step plans for a legal process risk invented steps and deadlines; nothing checks official sources today.
3. The BAföG authority depends on location (Studierendenwerk / Amt für Ausbildungsförderung), so jurisdiction matters from day one.
4. Auto-checking milestones gives no learning signal; suggest + confirm is simpler and produces labels.
5. Side-task branches add complexity; a follow-up request can be a card with a TODO under the same milestone.
6. Learning signals are weak: a quick "confirm" is a weak label, and no report ≠ correct. Mapping accuracy needs gold letters labelled with Behörde / Ziel / Meilenstein.
7. Known bugs must be fixed first: the consent bug in `correct.py`, non-atomic triple writes, imperfect masking, no access control.
8. "One database" is a migration from JSON + JSONL + SQLite to one SQLite file; move the inline HTML out of `app.py`.
9. The learning loop is the core idea; the Lern-Dashboard should not come last if it is what gets assessed.

## 4. User decisions (2026-12-18)

| # | Decision |
|---|---|
| 1 | **Drop the residence pilot.** |
| 2 | The AI always checks its recommendation against the official web source, and the user must confirm. Each confirmation or correction is learning material for the loop. |
| 3 | **Berlin only, for everything** (Behörden list, BAföG office, sources). |
| 4 | Suggest + confirm for milestones (no silent auto-check). |
| 5 | No side-task branches: Behörde → Ziel → Meilenstein → Briefkarte, with TODOs and deadlines on cards. |
| 6 | Learning signals accepted as described; testing plan needed before publishing. |
| 7 | Fix the known bugs as part of the next steps. |
| 8 | One SQLite database; split HTML out of `app.py`. |
| 9 | **Progress presentation on 2026-01-05**, graded against the course rubric. The deck must be ready ASAP so the team can review it first. |

### Presentation brief (2026-01-05)
Present the current state, speaking freely; questions follow; graded by the rubric. Possible content (set priorities, not all required):
- Problem and idea: for whom, which problem, what exists, what is new
- Goals since the last session: planned vs. achieved
- Evidence: demo, test results, metrics, user feedback
- Decisions: what and why, alternatives and trade-offs
- Changes and limits: what did not work, what changed, where the limits are
- Next steps: concrete, verifiable goals for the next presentation

## 5. Revised roadmap (input for GSD)

| Phase | Deliverable |
|---|---|
| 1. Foundation | Remove the residence pilot. Move data into one SQLite file. Fix the consent and correction-integrity bugs. German UI shell with three navbar tabs. |
| 2. Letter → Behörde → Ziel | Summary confirmation. Berlin Behörden list with aliases and „Nicht in der Liste". Goal suggestion confirmed by the user. Every confirmation or correction is logged as a learning event. |
| 3. BAföG milestones (Berlin) | Milestone template checked against official Berlin sources (URL + retrieval date). AI suggests the milestone for a new letter; the user confirms. Manual ticking. |
| 4. Lern-Dashboard | History, separate accuracy per checkpoint, rule-version comparison on a labelled Berlin BAföG gold set. |
