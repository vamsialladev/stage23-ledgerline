# Who stays: retention by segment

Ledgerline is a fictional product. These accounts are synthetic, and the figures are synthetic · measured ([cohorts.json](../../../reports/stage-23/cohorts.json)).

**Decision asked of the Head of Product (simulated):** put the next product dollar into the first month, not into more sign-ups. Approve the $36,000 onboarding experiment (DEC-230002). **Review:** 2027-05-10.

Sign-ups doubled in twelve weeks, from 33 a week to 68. Only **207 of 607 (34.1%)** were still active in week four.

![Line chart of accounts still active by week. In week four: enterprise 100%, mid-market 73%, self-serve 27%. Self-serve falls to 10% by week eight.](cohort_chart.svg)

| Segment | Signed up | Got a first reconciled statement | Active in week four | 95% range | Lost |
|---|---:|---:|---:|---:|---:|
| Enterprise, onboarded | 12 | 12 (100%) | 12 (100%) | 76% to 100% | 0 |
| Mid-market, bank feed | 74 | 57 (77%) | 54 (73%) | 62% to 82% | 20 |
| Self-serve, no bank feed | 521 | 204 (39%) | 141 (27%) | 23% to 31% | 380 |

<details><summary>Share still active, week by week</summary>

| Week | Enterprise | Mid-market | Self-serve |
|---:|---:|---:|---:|
| 0 | 100% | 100% | 100% |
| 1 | 100% | 91% | 66% |
| 2 | 100% | 85% | 49% |
| 3 | 100% | 77% | 37% |
| 4 | 100% | 73% | 27% |
| 5 | 100% | 70% | 23% |
| 6 | 100% | 69% | 17% |
| 7 | 100% | 66% | 14% |
| 8 | 100% | 58% | 10% |

Weeks 5 to 8 use only the sign-up weeks we have followed that long.
</details>

## What it tells us

- **95% of the loss is in one segment.** 380 of the 400 lost accounts are self-serve.
- **Most of them never saw the product work.** 280 of those 380 never got a first reconciled statement.
- **Each lost account is money already spent.** It costs $90 to win a self-serve sign-up, but $333 to win one that stays. That customer returns about $413 over its life (synthetic · projected, [book.json](../../../reports/stage-23/book.json)).

## What it does not tell us

- **Why they left.** No interviews were held. Self-serve accounts also differ in size and need, so the missing bank feed may not be the cause.
- **Anything about real customers.** We chose the rates that generate these accounts. For comparison, a public survey puts median activation in business software at 37% of new users ([Userpilot](https://userpilot.com/saas-product-metrics/), 2025).
- **Much about enterprise.** Twelve accounts is too few to trust the 100%.

That is why the recommendation is a [registered experiment](EXPERIMENT_REPORT.md) and not a rollout.

**Risk:** if week-four retention fell to 15%, a kept customer would cost $594 and return $413. We would then pause paid sign-ups ([scenarios_observed.json](../../../reports/stage-23/scenarios_observed.json), scenario 07).
