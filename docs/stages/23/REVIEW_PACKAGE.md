# Review package

What to inspect, area by area. All data is synthetic and all roles are simulated.

**Review status:** the author's own review and an AI second pass are not independent reviews. An independent human review is **pending**.

| Area | What to read | What backs it up | Not proven |
|---|---|---|---|
| Business | [Business case](BUSINESS_CASE.md), [launch decision](LAUNCH_DECISION.md), [product requirements](PRD.md), [people and change](PEOPLE_AND_CHANGE.md) | `test_acceptance_equal_contribution_hold`, `test_acceptance_cheaper_candidate_pilot`, `test_business_case_separates_time_from_cash`, `test_every_option_against_figures_worked_out_by_hand` | the savings. They are projections from assumptions |
| Implementation | [Architecture](ARCHITECTURE.md), [API contract](../../API_CONTRACT.md), the local app | `test_correction_preserves_original`, `test_every_page_loads_for_the_right_person`, `test_events_are_chained` | anything beyond one computer |
| AI and data | [Experiment report](EXPERIMENT_REPORT.md), [`matching.json`](../../../reports/stage-23/matching.json), [`ledger_spread.json`](../../../reports/stage-23/ledger_spread.json), [`benchmarks.json`](../../../config/benchmarks.json) | `test_candidate_v1_0_gain_came_with_more_wrong_matches`, `test_held_out_lookalikes_are_reported_even_though_v1_1_fails_them`, `test_both_arms_get_the_same_workload_and_the_truth_is_never_an_input`, `test_experiment_refuses_unregistered_or_changed_plan` | quality on real payments. No language model is used |
| Operations | [Operations](OPERATIONS.md), [`bench.json`](../../../reports/stage-23/bench.json) | `test_missing_feed_b_marks_unresolved`, `test_restart_keeps_an_open_challenge`, `test_keyboard_only_challenge_in_spanish`, `test_pages_at_two_widths_without_errors` | hosted load, monitoring, screen-reader use |
| Leadership | [Launch decision](LAUNCH_DECISION.md), [roadmap](ROADMAP.md), [`decisions.json`](../../../exports/stage-23/decisions.json) | `test_decision_approver_is_not_the_recommender`, `test_changed_decision_is_a_new_version` | real approval. The people and the disagreement are simulated |
| Public portfolio | [README](../../../README.md), [walkthrough](WALKTHROUGH.md), the snapshot from `python -m meridian export`, the [Results Explorer](../../../explorer/streamlit_app.py), the [demo video](https://vamsialla.com/projects/reconciliation-product.html#demo) | `test_snapshot_is_clean_read_only_and_linked`, `test_every_figure_reads_what_is_published` | that people outside the project understand it. Nobody has been asked |
| Release hygiene | [Security](../../../SECURITY.md), [changelog](../../../CHANGELOG.md), [`hygiene_scan.json`](../../../reports/stage-23/hygiene_scan.json) | `test_hygiene_scan_blocks_and_writes_nothing`, `test_committed_reports_match_the_code`, `test_reset_then_demo_gives_identical_files` | anything the CI jobs do not run, such as hosted use |

## For a human reviewer

1. Work out the $5,250 and $7,500 results by hand from the [launch decision](LAUNCH_DECISION.md).
2. Challenge a payment as a customer, then try to approve it as the analyst who matched it.
3. Read the Spanish customer page as a native speaker.
4. Pick three numbers in the README and find them in `reports/stage-23/`.
5. Ask whether a real head of product and a finance chief would trust the assumptions in the [business case](BUSINESS_CASE.md).
