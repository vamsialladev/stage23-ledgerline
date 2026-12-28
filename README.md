# Ledgerline: should we sell a more accurate model?

> Published copy of a private working repository: Stage 23 only. The history of the working repository is not included.

Should a payment-matching product sell a more accurate model at a premium? This repository works out the answer: **not yet, and here is what would change it.** Then two real models did the work. At their price the upgrade would pay, but both made more wrong matches than today, so it stays on hold for that reason.

Meridian Global Group is fictional. Its product, customers, people and results are synthetic. Nothing here is employment history.

**The app calls no AI model.** Its "new model" is simulated with ordinary code, and its $0.65 price is an assumption, not a quote. On 2026-12-27 two real models matched 400 synthetic payments outside the app, and [the reason for the advice changed](docs/stages/23/REAL_MODEL_RUN.md).

**Demo video:** [watch it on the case study page](https://vamsialla.com/projects/reconciliation-product.html#demo) (AI-narrated, 2:44, with captions and a transcript). To click through the same steps yourself, use the [offline walkthrough](docs/stages/23/WALKTHROUGH.md).

**Live app:** the [Results Explorer](https://stage23-ledgerline-explorer.streamlit.app/) is a read-only page of the saved results (free hosting: may take
about 30 seconds to wake). Every headline figure has a Source button. Its code is in [`explorer/`](explorer/).
The matching app itself is a local demo. Two commands start it, with nothing to install. See [Run locally](#run-locally).

**Case study:** [vamsialla.com/projects/reconciliation-product.html](https://vamsialla.com/projects/reconciliation-product.html)

![The decision page. It recommends holding the upgrade, above four key figures and the options considered.](docs/stages/23/screenshots/decision.png)

## At a glance

| | |
|---|---|
| Decision | Hold the upgrade. Test it unseen on the payments that rules cannot decide |
| Why | At the planning rates both models contribute $5,250 per 5,000 payments (synthetic · projected) |
| What would change it | a cost of $0.59 per payment or less, down from $0.65, and no more wrong matches than today's model. The held-out lookalike test fails that now |
| Cheapest first step | send today's model only those payments: $9,170 a month in cash, if the vendor bills per call (synthetic · projected) |
| Asked for | $56,491 for two tests: the new model, and a better first month for new customers |
| Built with | Python standard library, SQLite, plain HTML. No runtime dependencies |
| With real models | settled of 400 payments: today 312, Claude Haiku 5.5 336, Claude Sonnet 5.6 354. Wrong matches: 2, 7 and 4 (real model run on synthetic data) |
| AI used | none in the app. Both matchers are plain code, and the "new model" is simulated, at an assumed price. Claude Haiku 5.5 and Claude Sonnet 5.6 in the real model run |
| Outside cost | $0 for the app. The real model run cost $1.29 |
| Stage | 23 of a portfolio of simulated client projects |
| Tests | 243: 132 unit, 72 integration, 22 contract, 11 browser with accessibility checks, and 6 for the Results Explorer page |
| CI | eight jobs on every push: lint, tests and audit on Python 3.11 and 3.12, browser, Results Explorer, container, rebuild of the saved results, links, secret scan |
| Status | finished. All rights reserved: you may read and fork it on GitHub. See [`LICENSE`](LICENSE) |

Built AI-assisted: an AI coding assistant (Claude Code) wrote much of the code, tests and documents from my brief. I reviewed
and approved the 31 Stage 23 [decisions](docs/DECISIONS.md), D-01 to D-31.

## Problem

Businesses get paid through a bank and a card processor, and the two files rarely line up. Analysts match the leftovers by hand.

- **Analysts** spend 776 hours a month on it, at a cost of $27,000 (synthetic · projected).
- **Finance teams** cannot close their books. On our test ledger, $32,399 of $294,883 was still open after one scripted working day (synthetic · measured).
- **Customers** sometimes find a payment matched to the wrong invoice, and need a way to get it fixed.
- **New customers** leave early. Of 607 who signed up, 400 were gone by week four (synthetic · measured).

## What it does

### Stage 23: Ledgerline, a fictional reconciliation product

1. **Matches** two payment files. Clear rules go first, a score handles the rest, and anything uncertain goes to a person.
2. **Lets customers challenge** a match in English or Spanish, follow its status and ask for a person. The first decision always stays on record.
3. **Keeps reviewers independent.** Nobody can rule on their own decision, and corrections of $2,000 or more need two reviewers.
4. **Compares the two models** on the same payments. Change any assumption to get a new scenario. The baseline never changes.
5. **Shows the business behind it:** plans, retention, overhead and a registered experiment.

| Compare the models | Customer page in Spanish |
|---|---|
| ![Comparison page: both models contribute $5,250.](docs/stages/23/screenshots/compare.png) | ![Customer page in Spanish with the payment, its match and a form to report a problem.](docs/stages/23/screenshots/customer-es.png) |

Start with the [launch decision](docs/stages/23/LAUNCH_DECISION.md). Then read the [business case](docs/stages/23/BUSINESS_CASE.md),
[product requirements](docs/stages/23/PRD.md), [roadmap](docs/stages/23/ROADMAP.md) and
[plan for the people affected](docs/stages/23/PEOPLE_AND_CHANGE.md).

## Architecture

One Python process and one SQLite file. Every step is added to an event log that the app never edits.

```mermaid
flowchart LR
  A["Bank file"] --> R["Rules"]
  B["Processor file"] --> R
  R -->|settled| L[("Event log")]
  R -->|left over| S["Score"]
  S -->|sure| L
  S -->|unsure| P["Analyst"]
  P --> L
  C["Customer"] -->|challenge| V["Independent reviewer"]
  V -->|keep or correct| L
  L --> X["Exports and read-only snapshot"]
```

More: [diagrams and data](docs/stages/23/ARCHITECTURE.md), [API contract](docs/API_CONTRACT.md), [decisions and reasons](docs/DECISIONS.md),
[security](SECURITY.md).

## Results

Every figure comes from a file in [`reports/stage-23/`](reports/stage-23/). "Projected" means calculated from assumptions.

**The two models at the planning rates**, per 5,000 payments (synthetic · projected, [`comparison.json`](reports/stage-23/comparison.json)):

| | Today's model | New model at $0.65 | New model at $0.20 |
|---|---|---|---|
| Settled correctly | 85% | 94% | 94% |
| Contribution, before overhead | $5,250 | $5,250 | $7,500 |
| Recommendation | | Hold the upgrade | Limited pilot, subject to quality checks |

**The two matchers on 424 payments with known answers** (synthetic · measured, [`lookalikes.json`](reports/stage-23/lookalikes.json)).
Six lookalike companies were planted to test the controls, so the wrong matches are a warning, not a real-world rate.

| | Today's matcher | New v1.0 | New v1.1 | v1.1 + twin control | Today's + twin control |
|---|---|---|---|---|---|
| Settled correctly with no person | 332 | 368 | 368 | 366 | 332 |
| Sent to a person | 90 | 50 | 54 | 58 | 92 |
| Matched wrongly | 2 ($624) | 6 ($5,994) | 2 | 0 | 0 |

The lookalike story, in order:

1. **v1.0 failed the planted test.** It fell for all six lookalikes, one of them $2,000 or more, so the controls held it back.
2. **v1.1 stopped 4 of the 6 and still fell for 2.** A bank word that is itself a whole company-name word must now match exactly. The
   two it falls for differ only by legal suffix, and today's matcher falls for them too. It was designed after seeing the failure, so
   this is not independent.
3. **v1.1 failed the held-out shapes.** On 180 lookalikes of three new shapes, written after v1.1 was frozen, it fell for 84. Today's matcher
   fell for none. **So the controls hold the launch, and the decision stays "hold".**

A twin-payee control now sends to a person any score-based match whose payee differs from another payee in the file only by its legal
suffix. It runs on both matchers: on the 40 more ledgers it stops every planted lookalike (75 of 237 got through before), and it costs
about 49 analyst hours a month with the new matcher, 24 with today's (synthetic · projected). It catches only 8 of v1.1's 84 held-out
mistakes. On those 40 ledgers the new matcher settled 3.8 to 14.4 points more
([`ledger_spread.json`](reports/stage-23/ledger_spread.json)).

**What it could be worth** (synthetic · projected, [`business_case.json`](reports/stage-23/business_case.json)):

| Option | Total a month | After fixing wrong matches* | Of which cash | Payback, in cash |
|---|---|---|---|---|
| Today's model only where rules fail** | $9,170 | $9,170 | $9,170 | 0.6 months |
| New model on every payment | $0 | -$15,190 | -$16,200 | never |
| New model only where rules fail | $17,802 | $2,612 | $1,602 | 30.3 months |

\* At v1.1's rate on the held-out lookalikes: 9.7 more wrong matches per 1,000 payments than today's matcher. Those lookalikes were
planted, so the true rate is not measured yet. The twin control would lower it to 8.8, but is not counted here.
\*\* Only if the vendor bills per call. Nobody has asked yet.

The difference between total and cash is analyst time. It becomes money only if it replaces hiring or overtime.

**The product does not make a profit yet.** After support and overhead it loses $18,920 a month, and it would need 84,636 payments a month to break
even. It has 60,000 (synthetic · projected, [`book.json`](reports/stage-23/book.json)).

**The simulated experiment says do not ship.** Its contribution gain could be anywhere from -$182 to $412. Its wrong-match limits failed with v1.0.
With v1.1 and the twin control they pass on the planted ledger, which does not contain the held-out shapes ([report](docs/stages/23/EXPERIMENT_REPORT.md)).

### The real model run, 2026-12-27

The same question went to two real models: 400 sealed cases for each. All of it is **measured (real model run on synthetic data)** ([`run-4.json`](reports/real-runs/run-4.json), [cases, prompt and every answer](realruns/README.md)).

|  | Claude Haiku 5.5 | Claude Sonnet 5.6 |
|---|---|---|
| Settled correctly | 336 of 400 | 354 of 400 |
| Given to a person | 57 | 42 |
| Wrong matches | 7 | 4 |
| Value of the wrong matches | $3,208.41 | $2,334.38 |
| Cost for 1,000 tasks | $0.18 | $3.04 |
| Time for one call, p50 and p95 | 0.71 s and 2.53 s | 0.76 s and 1.30 s |

Of 400 payments, today's matcher settles 312, the simulated new model 346, Claude Haiku 5.5 336 and Claude Sonnet 5.6 354. The simulation was close on settled payments, too kind on wrong matches (2, against 7 and 4) and wrong about the price: it assumed $0.65 an attempt, and the real calls cost $0.18 and $3.04 for 1,000. At those prices the contribution of a payment goes from $0.70 to $1.20 and $1.42 (projected, the customer's price and the cost of rework stay made up).

**What changes.** Hold it for another reason. The price is far under the $0.59 that would open a pilot. But the record also asks for no more wrong matches than today, and both models make more. The unseen test stays the next step, now with Claude Sonnet 5.6 and with a person on every similar name. This change was drafted by an AI assistant and approved by Vamsi on 2026-12-27. The figures above are from before that run.

**Not measured yet:** real customer challenge rate, time per failure, quality on real payments, and whether customers would pay more.

## Design at scale

This section is a plan. The code runs on one computer.

**Model choice.** Rules decide most payments at almost no cost, and correctly in every test case. A costlier model should run only on the rest: 100 of 424 here.
The app uses no language model, because matching compares amounts, dates and names, and must give the same answer twice. If one is added, it would only suggest a
match for an analyst. Measured on 400 synthetic payments, Claude Haiku 5.5 costs $0.18 for 1,000 (p50 0.71 s, p95 2.53 s) and made 7 wrong matches. Claude Sonnet
5.6 costs $3.04 (0.76 s, 1.30 s) and made 4. So Sonnet would be tested first, unseen, with a person on every similar name.

**Personal data and separate customers.** Every request checks the division and the customer. Emails, phone and account numbers that match known patterns are removed from notes before storage.
At scale, each tenant would get its own encrypted store and keys, and real sign-in would replace the demo personas.

**From 10,000 to 1 million users.** On one laptop, matching 424 payments takes 12 ms, and opening a case takes 170 ms at the 95th percentile with 20 clients
([`bench.json`](reports/stage-23/bench.json)). An earlier run on a quieter machine gave 67 ms. Alternating runs on 2026-12-22 gave 129 to 476 ms for the
committed code as well, so the change is the computer's load, not matcher v1.1 ([`bench_load_check.json`](reports/stage-23/bench_load_check.json)).
The first limit is SQLite's single writer.

| Users | What changes |
|---|---|
| 10,000 | PostgreSQL, a job queue for matching, several app servers |
| 100,000 | split data by tenant, match files in parallel, keep reports on a read copy |
| 1 million | regional stores, archived event logs, review teams by language and region |

People become the limit before computers do. At today's rate, 15 of every 100 payments still need one.

**Monitoring and catching wrong answers.** A matcher cannot see its own mistakes. So the plan is a weekly hand check of automatic matches, challenge rate by customer,
and the age of unresolved value. Any wrong match of $2,000 or more stops a pilot. Details are in [Operations](docs/stages/23/OPERATIONS.md).

**When it breaks.** A missing file leaves payments unresolved with their value, never at zero. Repeated requests act once. A restart recovers from the log. If the new
model fails, today's matcher is still running. Each of these has a test except the last, which is a design choice.

## Run locally

You need Python 3.11 or newer. The demo works offline and needs no install. From this folder:

```
python -m meridian demo         rebuild everything from the fixed seed
python -m meridian serve        open http://localhost:8023
```

The [walkthrough](docs/stages/23/WALKTHROUGH.md) takes about ten minutes. To run the tests as well, set up the tools:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS or Linux)
python -m pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m meridian test` | runs the tests |
| `python -m meridian scenarios` | runs scenarios 07 low retention, 08 negative margin, 09 cheaper competitor |
| `python -m meridian export` | writes the read-only snapshot to `dist/snapshot`, after a scan for private text |
| `python -m meridian bench` | measures speed on your computer |
| `python -m realruns` | scores the saved answers of the real model run again. It calls no model |
| `python -m meridian reset` | deletes the synthetic database, and refuses any other file |

The browser tests also need:

```
python -m pip install -e ".[browser]"
python -m playwright install chromium
npm install --prefix . --no-save axe-core@4.14.1
```

Keep `--prefix .`: without it, npm may change packages in a parent folder.

To open the Results Explorer on your computer, in its own environment so the app stays free of dependencies:

```
python -m pip install -r explorer/requirements.txt
python -m streamlit run explorer/streamlit_app.py
```

It reads the saved files in `reports/stage-23/`, `reports/real-runs/` and `exports/stage-23/`. It calls no model and
saves nothing. A test fails if a figure on it differs from the saved report.

With Docker, `docker build -t ledgerline .` and `docker run --rm ledgerline` rebuild the results. The container does not serve the app.

## Limitations

- All payments, customers, prices and people are made up. No customer was interviewed, and no real product was tested.
- The success rates and the $0.65 price come from a planning brief. They are assumptions. The price from the real model run is the model's tokens only, without a vendor's margin, hosting or monitoring.
- The largest benefit is released time, not cash.
- The time per failure is an assumption. At ten minutes instead of about five, launching the new model on every payment would pay.
- Personas are not sign-in. Do not put this on a network.
- The Spanish text was drafted with AI and not checked by a native editor. No screen-reader user has tested the pages.
- One person played every role, and nobody independent has reviewed the work.
- The same author wrote the ledger generator, the lookalikes, matcher v1.1 and the held-out shapes. Held-out means written after v1.1
  was frozen, not written by someone else.
- In the real model run, one author made the cases, the prompt and the right answers, and nobody else has checked them. Synthetic text is tidier than real text, and each model was asked at "low effort" only. Speed was measured from one home connection, with up to four calls at once.
- You can read this code, but it has no open-source licence ([`LICENSE`](LICENSE)). Please ask before reusing any of it.

Other work in this portfolio: [vamsialla.com/projects.html](https://vamsialla.com/projects.html).
