# API contract

Stage 23, version 1. The server is [`meridian/web/server.py`](../meridian/web/server.py). It listens on `127.0.0.1` only, and all
data is synthetic. [`tests/integration/test_api.py`](../tests/integration/test_api.py) checks this contract over HTTP.

| | |
|---|---|
| Owner | Head of Product, Ledgerline (simulated) |
| Base path | `/api/v1/stage23` |
| Producer | the local app |
| Consumer | the app's own pages today. Other programs read the [export files](#export-files), not this API |
| Money | whole US cents, in fields that end in `_minor` |
| Rates | basis points, in fields that end in `_bp` (8500 is 85%) |
| Tenant | `t-fins`. Any other tenant gets 403 |

## Identity

Send `X-Meridian-User: <user id>`. Pages use a `persona` cookie instead. The IDs are in
[`config/identities.json`](../config/identities.json). They are simulated personas, **not authentication**.

"Staff" below means the roles analyst, reviewer and product, in this product's own division.

## Read

| Route | Who | Returns |
|---|---|---|
| `GET /cases?route=&state=` | staff; a customer sees only their own, without scores | `cases`, `count` |
| `GET /cases/{case_id}` | staff; the customer who owns it | the case, source records, decisions, corrections and events. A customer's version leaves out names, staff notes, scores and thresholds |
| `GET /economics?scenario=` | staff | assumptions, both models, break-even points, monthly book and premium case. The default scenario is `SCN-FY27-BASE` |
| `GET /cohorts` | staff | retention by segment and week |
| `GET /experiment` | staff | the simulated experiment and its guardrails |
| `GET /business-case` | staff | cost of the problem, options, payback, people |
| `GET /decisions` | staff | the latest version of each decision record |
| `GET /outcomes` | staff | counts by route and state, and unresolved value, calculated live |
| `GET /messages?lang=en` | any known identity | customer-page text in `en` or `es` |
| `GET /api/v1/health` (full path) | anyone on this computer | `status`, `version`, number of cases |

`/cohorts`, `/experiment` and `/business-case` read the saved reports. They return 404 until `python -m meridian demo` has run.

## Write

Bodies are JSON objects of up to 32 KB. An unknown field is refused.

| Route | Who | Body |
|---|---|---|
| `POST /cases/{case_id}/challenge` | the customer who owns the case | `action_key`, `reason`, optional `note` (500 characters), `lang` |
| `POST /cases/{case_id}/escalate` | the customer who owns the case | `action_key`, optional `lang` |
| `POST /cases/{case_id}/answer` | analyst or reviewer, when the customer has asked for a person | `action_key`, `message` (5 to 500 characters, shown to the customer) |
| `POST /cases/{case_id}/review` | analyst or reviewer for a first review; an independent reviewer for a challenge | `action_key`, `outcome`, `reason` (5 to 500 characters), optional `b_ids` |
| `POST /cases/{case_id}/correct` | an independent reviewer | `action_key` |
| `POST /scenarios` | staff | `changes`, optional `parent_id` |

- `action_key` may hold letters, digits and `: . _ -`, up to 128 characters. It is stored as sent, so long numbers are refused.
- A reviewer may rule again on an approved correction until it is applied.
- `reason` on a challenge is `wrong_payment`, `wrong_amount`, `already_paid` or `other`.
- `outcome` is `match` or `no_match` for a first review, and `uphold` or `correct` for a challenge.
- `b_ids` are settlement records. They must belong to the customer, be free, and add up to the bank amount.
- A correction of $2,000 or more needs a different reviewer from the one who ruled.
- `POST /scenarios` creates a variant. The baseline never changes. Sending the baseline's own values returns the baseline.

A case action returns a receipt: `event_id`, `case_id`, `state`, `ts`, `type`, `replayed`.

## Answers and errors

Errors look like `{"error": {"code": "...", "message": "..."}}`.

| Status | Code | Meaning | What the caller should do |
|---|---|---|---|
| 200 | | read, or a repeat of a finished action | nothing |
| 201 | | a new action was recorded | keep the receipt |
| 400 | `invalid_request`, `invalid_scenario` | bad field, value or JSON | fix it, then send a new action key |
| 401 | `unknown_identity` | no known identity | send one |
| 403 | `not_allowed` | wrong role, tenant or customer, or not independent | another person must act |
| 403 | `not_local` | wrong host name or origin | use `localhost` |
| 404 | `not_found` | no such case, report or address | check the ID |
| 409 | `action_key_conflict` | the key was used for a different request | send a new key |
| 409 | `invalid_state` | the case is not in a state that allows this | read the case again |
| 500 | `server_error` | our fault. Nothing was saved | send the same key again |

**Retry.** The case actions are safe to repeat with the same `action_key`. The first call takes effect and every repeat returns the same
receipt. If a call times out, send it again unchanged. `POST /scenarios` needs no key, because the same changes always give the same
scenario ID.

## Pages

`/`, `/compare`, `/compare.csv?scenario=` (download), `/pricing`, `/business-case`, `/inbox` and `/case/{case_id}` are for staff. `/customer/{en|es}` and
`/customer/{en|es}/{case_id}` are for customers. `POST /session` switches persona.

## Export files

`python -m meridian demo` writes these to `exports/stage-23/`. Each has a JSON Schema in [`contracts/`](../contracts/), and `manifest.json`
holds a checksum per file. All are at schema version 1.0.

| File | Schema | Made for |
|---|---|---|
| `disputed_exceptions.json` | `stage-23-disputed-exceptions` | following a payment from file to outcome |
| `resolution_proposals.json` | `stage-23-resolution-proposals` | open payments, for a person to approve |
| `appeals.json` | `stage-23-appeals` | customer challenges and corrections |
| `cost_entries.json` | `stage-23-cost-entries` | costs, tied to evidence |
| `outcome_counts.json` | `stage-23-outcome-counts` | totals that add up |
| `product_economics.json` | `stage-23-product-economics` | plans and the proposed offer |
| `representative_tasks.json` | `stage-23-representative-tasks` | testing another matcher on the same work |
| `decisions.json`, `evidence.json` | `stage-23-decisions`, `stage-23-evidence` | what was decided, and on what evidence |

No other program reads them yet. Small readers in
[`tests/contracts/test_stage_23_export.py`](../tests/contracts/test_stage_23_export.py) prove that each file can be read and joined. They do not
prove a working integration.

**Changes.** Adding an optional field keeps version 1.0. Removing or renaming a field needs a new version, and the tests of every
reader must run again.
