# Product requirements: Ledgerline reconciliation

Ledgerline is a fictional product of the fictional Meridian Global Group. Data is synthetic and roles are simulated.

**Decision asked of the Head of Product (simulated):** accept this scope for the next two quarters. It puts the correction path and the first month ahead of a new model. **Review:** 2027-02-15.

## Problem

Ledgerline matches a company's bank payments to its processor's settlement records. When a match fails, a person does it by hand.

| Who feels it | How |
|---|---|
| Our analysts | 9,000 payments a month by hand, 776 hours (synthetic · projected) |
| A customer's finance team | 11% of payment value still open on a test ledger after one scripted working day (synthetic · measured) |
| Customers with a wrong match | Their books are wrong until someone notices and someone else agrees |
| New customers | 400 of 607 sign-ups gone by week four (synthetic · measured) |

Sources: [business_case.json](../../../reports/stage-23/business_case.json), [cohorts.json](../../../reports/stage-23/cohorts.json).

## Success measures

| Measure | Now | Aim |
|---|---|---|
| Contribution per settled payment | $1.24 on usage (synthetic · projected) | Not lower after any change |
| Week-four retention, self-serve | 27.1% (synthetic · measured) | 10 points more, a target and not a forecast |
| Wrong automatic matches | 2 of 424 (synthetic · measured) | None on payments of $2,000 or more |
| Value unresolved after one day | $32,399 of $294,883 after a scripted day (synthetic · measured) | Falling each month |
| Challenge rate | not measured yet | Up by at most 0.5 points in a pilot |

## Requirements

**Built** means it works in the local app and the named test covers it. **Design only** means nothing is built.

| # | Requirement | Status | Test |
|---|---|---|---|
| 1 | Match on exact references before any model | Built | `test_deterministic_first_is_always_correct` |
| 2 | Send uncertain cases to an analyst, never guess | Built | `test_uncertain_cases_routed_to_review` |
| 3 | Reject a damaged row with a reason and carry on | Built | `test_corrupt_rows_are_stored_and_the_batch_continues` |
| 4 | If a feed is missing, show open cases with their value | Built | `test_missing_feed_b_marks_unresolved` |
| 5 | A customer can challenge any decided match | Built | `test_keyboard_only_challenge_in_spanish` |
| 6 | An independent person rules on a challenge, enforced by the server | Built | `test_reviewer_independence_enforced_by_server` |
| 7 | A correction never erases the first decision | Built | `test_correction_preserves_original` |
| 8 | From $2,000 up, a second reviewer applies the correction | Built | `test_high_value_correction_needs_a_second_reviewer` |
| 9 | Sending the same request twice has one effect | Built | `test_same_challenge_twice_is_one_challenge` |
| 10 | Customers see only their own records | Built | `test_tenant_and_customer_isolation` |
| 11 | Card, account and phone numbers we recognize are removed from notes | Built | `test_personal_details_are_removed_before_storage`, `test_short_account_and_phone_numbers_are_removed_too` |
| 12 | Compare models on editable assumptions without changing the baseline | Built | `test_scenario_variant_leaves_the_baseline` |
| 13 | A customer who asks for a person gets an answer on the payment page | Built | `test_customer_who_asks_for_a_person_gets_an_answer` |

## Responsibilities around the product

| Area | What we require | Status |
|---|---|---|
| Accessibility | Every page works by keyboard, at phone width, and passes an automated check | Built: `test_pages_pass_axe`, `test_pages_at_two_widths_without_errors`. No screen-reader user has tried it |
| Multilingual | Customer pages in English and Spanish, with nothing missing in either | Built: `test_localized_copy_complete`. The Spanish is AI-drafted and no native editor has reviewed it |
| Product-led growth | A new account reaches its first reconciled statement without help | Measured on synthetic accounts: 39% of self-serve get there. The guided setup itself is **design only** |
| Enterprise onboarding | Named contact, connected feeds, first statement reviewed together, sign-off list | **Design only** |
| Customer success | Alert when an account stops reconciling; monthly review of challenges and open value | **Design only** |
| Channel partners | Accounting firms can manage several clients, each kept apart, with a revenue share | **Design only**. Needs a partner role that the access rules do not have |
| International pricing | Local currency, tax and price lists | **Design only**. Rows not in US dollars are refused today: `test_invalid_feed_row_rejected_with_reason` |
| Retirement and migration | When a matcher is retired: 90 days' notice, both run side by side, history stays readable | **Design only**, though each match already records the model version that made it |

## Customer discovery

**No interviews were held.** Everything above comes from synthetic usage data, which shows where accounts leave and not why. Before building guided setup we would talk to eight self-serve accounts, four that left and four that stayed, and ask:

1. Tell me about the last time you closed your books. Where did you slow down?
2. What did you try first in Ledgerline? What happened?
3. What made you stop, or keep going?
4. How do you feel about connecting a bank account? Who has to agree?
5. When a match was wrong, how did you find out, and what did it cost you?

We ask about what they did, not whether they would buy. If five of the eight never mention the bank feed, we redesign the experiment before spending on it.

## Not in scope

Moving money, live bank connections, tax advice, and selling the new model at a premium ([launch decision](LAUNCH_DECISION.md)).
