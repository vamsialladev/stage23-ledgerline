# Operations

How to run, watch, restore and roll back Ledgerline. It runs on one computer with synthetic data. No service level is promised to anyone.

## Service objectives

The targets are proposals for a pilot. The measurements come from one laptop with 20 clients at once
([`bench.json`](../../../reports/stage-23/bench.json), `python -m meridian bench`). They say nothing about a hosted service.

| Objective | Target | Measured (synthetic) |
|---|---|---|
| Open a case, 95th percentile | 300 ms | 170 ms (median 104 ms, 300 requests, 0 errors). Machine load moves this a lot: 129 to 476 ms across runs of the same code ([bench_load_check.json](../../../reports/stage-23/bench_load_check.json)) |
| Record a challenge, 95th percentile | 500 ms | 120 ms (median 99 ms, 300 requests, 0 errors) |
| Match one day's file | 60 s | 18 ms for 424 payments with today's matcher, 29 ms with the new one (95th percentile) |
| Challenges decided within two working days | 95% | not measured yet |
| Unresolved value after one working day | falling each week | $32,399 of $294,883 after one scripted day on a test ledger. No trend yet |
| Wrong matches of $2,000 or more | 0 | 0 with today's matcher, 1 with the new one |

## What to watch in a pilot

None of this is running today. The numbers can be read from `GET /api/v1/stage23/outcomes` and the event log.

| Signal | Why | Act when |
|---|---|---|
| Share sent to a person | a jump means a file or format changed | 5 points above the week before |
| Wrong matches found by a weekly hand check of 200 automatic matches | the matcher cannot see its own mistakes | any of $2,000 or more: stop the pilot |
| Challenge rate, by customer | customers see errors first | 0.5 points above today's matcher: stop the pilot |
| Unresolved value and its age | this is what finance teams feel | older than three days |
| Rejected rows, by reason | the sender's file may be broken | more than 1% of a file |

## When something fails

| What happens | What the app does | Test |
|---|---|---|
| The settlement file is late or missing | cases stay unresolved with their value, then match when it arrives | `test_missing_feed_b_marks_unresolved` |
| The same challenge arrives twice | one challenge, same receipt | `test_same_challenge_twice_is_one_challenge` |
| Forty copies arrive at once | one takes effect | `test_forty_identical_requests_at_once_have_one_effect` |
| A reviewer rules on their own decision | refused | `test_original_decider_and_challenger_cannot_review_or_correct` |
| A later payment points at a settlement a person already used | a person decides, and no settlement is used twice | `test_new_payment_cannot_take_a_settlement_a_person_already_used` |
| An approved correction can no longer be applied | a reviewer rules again | `test_an_approved_correction_that_cannot_apply_can_be_ruled_on_again` |
| A customer asks for a person | the case is flagged in the inbox until someone answers | `test_customer_who_asks_for_a_person_gets_an_answer` |
| Evidence behind a decision is withdrawn or out of date | the decision page says so and the export stops | `test_old_evidence_is_flagged_and_cannot_be_exported` |
| A row in a file is damaged | set aside with a reason, the rest continue | `test_corrupt_rows_are_stored_and_the_batch_continues` |
| The same file is imported again | nothing changes. Changed content under an old ID is refused | `test_reimport_is_a_no_op_and_changed_content_is_refused` |
| The server restarts during a review | state comes back from the event log | `test_restart_mid_review_recovers_state_from_the_log`, `test_restart_keeps_an_open_challenge` |
| A step fails halfway | none of it is saved | `test_failed_step_leaves_nothing_behind` |
| The customer's connection drops | the page says so and a retry is safe | `test_failed_request_is_explained_and_can_be_retried` |
| Everything is reset and rebuilt | the output files are identical | `test_reset_then_demo_gives_identical_files` |

## Back up and restore

1. Stop the app with Ctrl+C.
2. Copy `var/meridian.db`. If `-wal` or `-shm` files are beside it, copy them too.
3. To restore, put the copy back and start the app.

The API tests start a server from a copied database in this way. Restoring on another computer, or from a copy made while the app is running,
is not tested. Demo data needs no backup, because `python -m meridian demo` rebuilds it.

## Roll back

- **The new model:** nothing to undo. It is not switched on for any customer. In a shadow test, today's matcher keeps deciding.
- **A pilot:** set the customer back to `baseline`. Matches already made stay on record, and wrong ones are corrected through the normal path.
  Switching per customer is design only. The code runs one matcher per ledger.
- **The software:** see the [changelog](../../../CHANGELOG.md).

## An incident, step by step (design only)

1. The operations manager stops the pilot the same day and tells the customer resolution lead.
2. List every automatic match the matcher made since the last clean check.
3. Tell affected customers what happened, in their language, before they find it.
4. Correct the cases through the review path, with two people on each of $2,000 or more.
5. Within five working days, write down the cause, what it cost, and the test that would have caught it.
