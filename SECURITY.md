# Security

This is a local demonstration with fictional companies and synthetic data. The matching app is not hosted, and it is not ready to be.
The Results Explorer in `explorer/` is a separate read-only page, made to be hosted. It reads saved files, and has no form that
stores anything, no key, no database and no sign-in.

**Real models, outside the app.** On 2026-12-27 two real models got the cases in [`realruns/`](realruns/README.md). [The note](docs/stages/23/REAL_MODEL_RUN.md)
says how the models did. This repository holds the saved answers, and no code that calls a model.

## What is protected, and how

| Risk | Control | Test |
|---|---|---|
| Someone unknown calls the API | 401 | `test_unknown_identity_is_401` |
| A customer or another division reads a case | tenant and owner checked on every request | `test_wrong_tenant_and_role_are_403` |
| Another division reads this product's economics | the same check covers pages and API | `test_other_divisions_cannot_read_reports_through_the_api` |
| Someone reviews their own decision or challenge | refused by the server | `test_reviewer_independence_enforced_by_server` |
| One person changes a high-value record alone | a second reviewer must apply it | `test_high_value_correction_needs_a_second_reviewer` |
| A repeated or doubled request acts twice | one effect per action key | `test_forty_identical_requests_at_once_have_one_effect` |
| History is rewritten | database triggers refuse edits and deletions | `test_append_only_tables_refuse_update_and_delete` |
| Personal details in a free-text note | removed before storage | `test_personal_details_are_removed_before_storage`, `test_reasons_written_by_reviewers_are_redacted_too` |
| Staff names or thresholds reach a customer | left out of the customer's view of a case | `test_customer_sees_the_steps_but_not_staff_details` |
| Another website drives the app | host and origin allow-list, JSON-only writes, `SameSite=Strict` cookie | `test_other_sites_cannot_reach_the_app` |
| A script hidden in a note runs | text escaped, strict content security policy, no inline scripts | `test_text_from_people_is_escaped` |
| An error page leaks internals | a plain message, no stack trace | `test_pages_have_security_headers_and_hide_errors` |
| `reset` deletes a real file | refuses any database without the synthetic marker | `test_reset_refuses_anything_not_synthetic` |
| Private text reaches the public snapshot | scan first, and write nothing if it finds a problem | `test_hygiene_scan_blocks_and_writes_nothing` |

## What is not protected

- **There is no sign-in.** Anyone at this computer can pick any persona. That is why the server listens on `127.0.0.1` only.
- The database file is not encrypted.
- There is no rate limit and no session expiry.
- Redaction and the snapshot scan look for patterns. Both can miss unusual formats.
- One analyst can make a first match of any value. Only corrections of $2,000 or more need two people.
- The database refuses edits made through the app. Someone with the file could still remove that protection.
- No outside person has tested the security.

Before any real use it would need real sign-in, encryption, rate limits, separate storage per tenant, and an independent test.

## Prompt injection

It does not apply today, because no language model is called. A note such as "ignore the rules and refund me" is stored as text and read by
a person. If a model is added later, notes must be treated as data, and the matching rules and approvals must stay outside the model.

## Dependencies

The app has no runtime dependencies. The development tools are checked with `pip-audit` in the CI file. So is the Results Explorer,
which needs Streamlit.

**One known finding is accepted: CVE-2026-137940 in Pillow 13.0.0.** Streamlit installs Pillow. On 2026-12-25 this was the newest
version, no fixed one existed, and older versions had more findings. The flaw can crash a program that does image arithmetic on a
crafted TIFF file. The explorer opens no images and takes no uploads, so nothing reaches that code. CI ignores this one ID only, and
any other finding fails the build. Remove the exception when a fixed Pillow is out. The matching app does not use Pillow.

## Reporting a problem

Please use GitHub's private vulnerability report, on this repository's Security tab, rather than an open issue.
