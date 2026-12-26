---
phase: "02"
slug: brief-beh-rde-ziel-und-karte
status: validated
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-21
---

# Prüfstrategie für Phase 2

Die dritte Spalte der Anforderungstabelle bildet alle 16 IDs auf überprüfbare Ergebnisse ab. Für neue pytest-Fälle die folgenden **vorgeschlagenen** Dateinamen in den Plänen verbindlich zuordnen. Alle Befehle ab Projektwurzel in PowerShell ausführen.

| Vorgeschlagene Suite / Kommando | Zuständigkeit |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_evidence.py` | BRIEF-01, BRIEF-03, D-01–04. Foto/Text-PDF/Scan, zwei offene Handlungen, fehlender oder falscher Referenzbrief, nachgelieferter früherer Brief. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_review.py` | BRIEF-02, BRIEF-04, ZUORD-01–04, LERN-01–02, D-05–12. Atomarer Commit, Rollback, wiederholte Übermittlung, abweichender Zweitabschluss, drei unabhängige Lernereignisse. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_consent.py tests/test_db.py` | Einwilligungsmatrix und Migration mit Altbestand, Zweitlauf und leeren Inhaltsfeldern erweitern. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_sources.py tests/test_gold_split.py` | BRIEF-05, MEIL-01, LERN-04. Acht Zitate in den Quellkopien, reale Freigabe manuell; Manifestintegrität und Trennung der Verbraucher technisch prüfen. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_e2e.py` | DEMO-01–02, DATA-05, ZUORD-04. Reale HTTP-Strecke mit gesperrtem externem Netz, leere Temp-DB, zwei Uploads, bewusste Bestätigung, erneuter GET der Übersicht, beide Briefdaten, Fristenexport. Beide Testfälle, zusätzlich fehlendes erstes Schreiben. |

**Welle 0:** Quellkopien und Freigabeprozess, versionierter Test-Split und getrennte Replays, negative Netzwerkprobe mit erlaubtem Loopback, temporäre Datenbank mit Altbestand. Pro Aufgabe zuerst gezielten roten Test protokollieren. Pro Welle und zum Phasenende `.\.venv\Scripts\python.exe -m pytest -q tests`. Zusätzlich echten Browserablauf mit lokaler Offline-App durchführen, insbesondere Fokus, Formularzustand beim Amtswechsel und Klick auf „Bestätigen“. Falls der automatische E2E-Test als reiner HTTP-Client realisiert wird, deckt er diese DOM-Interaktionen nicht ab. [VERIFIED: tests/conftest.py:54-118]

## Zuordnung Anforderung → Test (Audit 2026-12-26)

Frisch ausgeführt: `.\.venv\Scripts\python.exe -m pytest -q tests/test_evidence.py tests/test_review.py tests/test_consent.py tests/test_db.py tests/test_bafoeg_sources.py tests/test_gold_split.py tests/test_bafoeg_e2e.py` → 259 bestanden.

| Anforderung | Pläne | Belegende Tests | Status |
|---|---|---|---|
| BRIEF-01 | 02-01, 02-08 | test_evidence: test_upload_receipt_and_reopened_database, test_binary_upload_pairs_distinct_tasks_and_discards_original; test_bafoeg_e2e: test_binary_transcription_is_found_by_its_fixture_id_and_only_by_it | COVERED |
| BRIEF-02 | 02-04, 02-05, 02-07, 02-08 | test_review: test_confirm_creates_exactly_one_card_in_the_chosen_application, test_form_has_one_change_button_per_area_and_one_common_confirmation, test_tie_is_shown_without_preselection_and_is_refused_over_http | COVERED |
| BRIEF-03 | 02-01, 02-05, 02-06, 02-08 | test_evidence: test_without_the_first_letter_the_deadline_stays_unknown_and_the_gap_is_named, test_unsupported_deadline_does_not_replace_valid_sibling; test_review: test_changed_date_that_contradicts_the_quote_is_refused_with_a_concrete_correction | COVERED |
| BRIEF-04 | 02-06, 02-08 | test_bafoeg_e2e: test_pair_reaches_confirmed_card_overview_and_calendar, test_draft_is_no_card_and_has_no_calendar_before_the_deliberate_confirmation | COVERED |
| BRIEF-05 | 02-03, 02-06, 02-08 | test_bafoeg_sources: test_submission_links_match_the_task, test_reviewed_wording_for_application_steps | COVERED |
| ZUORD-01 | 02-05, 02-08 | test_review: test_catalog_has_stable_ids_names_aliases_and_responsibility, test_authority_is_suggested_from_the_evidenced_sender_and_the_basis_is_shown | COVERED |
| ZUORD-02 | 02-05, 02-08 | test_review: test_unknown_sender_can_be_confirmed_explicitly_as_not_listed, test_switching_to_another_listed_entry_is_possible | COVERED |
| ZUORD-03 | 02-04, 02-05, 02-08 | test_review: test_semester_from_the_letter_names_the_proposal_and_gives_the_reason, test_existing_application_with_the_evidenced_semester_comes_first, test_two_equally_good_applications_need_an_active_choice | COVERED |
| ZUORD-04 | 02-04, 02-06, 02-08 | test_evidence: test_team_cases_show_open_task_deadline_and_receipt_from_two_letters, test_deadlines_sort_ascending_and_unknown_follow_directly_after; test_review: test_overview_distinguishes_draft_and_confirmed | COVERED |
| MEIL-01 | 02-03, 02-06, 02-08 | test_bafoeg_sources: test_eight_ordered_milestones_with_dated_official_evidence, test_real_review_matches_current_content, test_change_invalidates_approval | COVERED (fachliche Prüfung manuell, erfolgt 2026-12-25) |
| DATA-05 | 02-01, 02-05, 02-06, 02-08 | test_review (ki_label), test_evidence, test_bafoeg_e2e: Text „KI-generiert – bitte Original prüfen“ in Formular, Karte und Übersicht | COVERED |
| LERN-01 | 02-07, 02-08 | test_review: test_each_area_gets_its_own_type_from_server_original_edits_and_end_values, test_no_learning_consent_means_no_event_at_all; test_consent: test_learning_events_follow_the_stored_consent_matrix | COVERED (drei Prüfpunkte; Meilensteinereignisse laut 02-07 bewusst nicht in dieser Phase) |
| LERN-02 | 02-04, 02-05, 02-07, 02-08 | test_review: test_app_js_sends_only_end_values_and_blocks_the_button, test_browser_fields_for_original_event_type_consent_or_foreign_ids_are_refused, test_events_over_http_follow_the_stored_consent_not_the_request | COVERED |
| LERN-04 | 02-02, 02-07, 02-08 | test_gold_split: test_frozen_corpus, test_freeze_commit_and_manifest_come_before_any_learning_writer, test_reserved_letter_gets_a_card_but_no_learning_event | COVERED |
| DEMO-01 | 02-08 | test_bafoeg_e2e: test_offline_start_uses_the_replay_adapter_and_never_the_online_one, test_guard_refuses_external_targets_and_lets_loopback_through, test_real_process_without_credentials_keeps_the_confirmed_card_after_a_hard_restart | COVERED |
| DEMO-02 | 02-08 | test_bafoeg_e2e: test_pair_reaches_confirmed_card_overview_and_calendar, test_missing_first_letter_is_added_with_the_visible_action_and_survives_a_restart | COVERED |

## Nur manuell prüfbar

| Verhalten | Grund | Ort |
|---|---|---|
| Echter Browserablauf: Fokus nach „Ändern“, Formularzustand beim Amtswechsel, gesperrter Button, aufklappbares Original | Der E2E-Test ist ein reiner HTTP-Client und deckt DOM-Interaktion nicht ab | 9 Punkte in 02-08-SUMMARY |
| Fachliche Richtigkeit von M1–M8 | Menschliche Zweitprüfung nötig | 02-03-ZWEITPRUEFUNG.md (freigegeben 2026-12-25) |

## Validation Audit 2026-12-26

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
