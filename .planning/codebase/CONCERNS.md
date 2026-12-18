# Codebase concerns

**Analysis date:** 2026-12-18

## Letter handling and retention

- `ocr.py` sends images and PDFs with little extracted text to the hosted vision model. The masking step in `pipeline.py` happens after transcription.
- `privacy.py` masks recognized patterns. Free text and unusual identifiers can survive those rules.
- `pipeline.py` stores the masked letter, predictions, and explanation together. A calendar file can also contain the action, sender, and explanation.
- `correct.py` records the proposed correction in the result even when the user declines learning consent. In `app.py`, the resulting UI message says nothing was stored.
- `app.py` serves a local single-user demo. Its handlers do not establish user identity or separate one person’s records from another’s. An admin history would need a defined access and retention policy.

## Correction integrity

- `correct.py` appends a correction but leaves the original prediction in place. The saved calendar entry from `pipeline.py` also retains its original date.
- A consented correction writes separately to SQLite, a JSONL corpus, and the result JSON. Failure between writes can leave different representations of the same correction.
- Retrying a save can append the same memory example again. Concurrent CLI and web writes can overwrite each other's changes to the gold corpus.
- Only the edited field is user-validated. The first corpus entry for a corrected result copies the remaining model predictions as expected answers.

## Evaluation limits

- `reflection.py` both derives rules from mistakes and checks candidates against the evaluation corpus. The default comparison accepts equal overall scores, which can hide a regression in a specific field.
- `sweep.py` excludes memory entries with the current source ID. This check addresses direct self-retrieval, while an independent holdout would measure transfer to unfamiliar cases.
- The cost and token totals assembled in `pipeline.py` include extraction and explanation. `ocr.py` returns the transcription text without adding vision usage to those totals.

## Product and operational gaps

- The working-tree pilot in `services.py` contains static domestic residence-registration routes for Berlin and Hamburg. Neither it nor `mcp_server.py` checks official sites at request time.
- `pipeline.py` persists a result per letter. It does not represent confirmed goals, case membership, milestone completion, or side tasks.
- `app.py` handles requests serially. A slow external model call can delay all other requests.
- The existing evaluation dashboard in `viewer.py` reports extraction experiments. Its scores do not measure authority assignment or whether an action completed a milestone.
