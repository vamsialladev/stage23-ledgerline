# Experiment report

Ledgerline is a fictional product. All results come from synthetic data or a seeded simulation, not from customers.

**Decision asked of the Head of Product (simulated):** approve the onboarding experiment ($36,000), and keep the new model on hold after its "do not ship" result. **Next review:** 2027-02-15.

Both plans were written and hashed before anything ran. The runner refuses a plan that is unregistered or has changed. A test proves it.

## Experiment 1: the new matching model (EXP-230001)

**Result: do not ship.** synthetic · measured on a simulation at the planning rates ([experiment.json](../../../reports/stage-23/experiment.json))

| | Today's model | New model |
|---|---:|---:|
| Payments | 5,000 | 5,000 |
| Settled correctly | 4,237 (84.7%) | 4,710 (94.2%) |
| 95% interval | 83.7% to 85.7% | 93.5% to 94.8% |
| Failed | 763 | 290 |
| Contribution | $5,185 | $5,300 |

- **Quality is clearly better:** 9.46 points, interval 8.27 to 10.65.
- **Money is not:** the $115 difference has an interval of **-$182 to $412**. It could be a loss.

| Guardrail | Today's / new | Result |
|---|---|---|
| Failure rate not above today's | 15.3% / 5.8% | Pass |
| No more wrong matches than today's | 0 / 0 (v1.0, no control: 2 / 6) | Pass (v1.0: **Fail**) |
| No wrong match on a payment of $2,000 or more | 0 / 0 (v1.0, no control: 0 / 1) | Pass (v1.0: **Fail**) |
| Challenge rate up by at most 0.5 points | not measured yet | Needs real customers |

The wrong matches were counted on our 424-payment ledger, where we planted six lookalike companies. That tests the guardrail. It does not estimate a real rate. Matcher v1.0 failed both limits. v1.1 and the twin-payee control pass them here, but v1.1 was designed after seeing these lookalikes, and this ledger has none of the held-out shapes. On those, v1.1 fell for 84 of 180 and today's matcher for none ([lookalikes.json](../../../reports/stage-23/lookalikes.json)).

**Is one ledger enough?** No, so we ran both matchers on 40 more, each with a different mix of cases. Neither cut-off was tuned on any of them ([ledger_spread.json](../../../reports/stage-23/ledger_spread.json), synthetic · measured).

| Across 40 ledgers | Lowest | Middle | Highest |
|---|---:|---:|---:|
| Today's matcher settles | 66.6% | 77.2% | 85.4% |
| New matcher (v1.1) settles | 77.0% | 86.0% | 89.9% |
| Gain, in points | 3.8 | 7.8 | 14.4 |
| Gain per 100 leftover payments | 18.7 | 32.7 | 44.4 |
| Wrong matches, new matcher v1.1 | 0 | 0 | 0 |
| Wrong matches, v1.0 as it was | 0 | 5 | 12 |

Both matchers run with the twin-payee control here. The new matcher settled more on all 40. v1.0 made more wrong matches than today's on 30; v1.1 on none. We wrote the generator, so this shows how much the result depends on the mix. It says nothing about real payments.

**Rule set in advance:** ship only if the money interval is above zero and every guardrail passes. v1.0 failed on both. v1.1 passes the wrong-match limits on this ledger but not the money interval, so the answer is still do not ship.

### What the simulation cannot tell us

It draws at 85% and 94% because we told it to. It tests our method and our rule, not the market. A live pilot is also weaker than it looks, because payments from one customer resemble each other. If that similarity is 0.05 (an assumption), 5,000 payments carry the information of about **775**, and the interval on the quality gain widens to 6.44 to 12.48 points. A pilot must assign whole accounts and be sized for that.

## Experiment 2: guided bank-feed setup (EXP-230002)

**Registered, not run. There is no result.** ([onboarding_plan.json](../../../reports/stage-23/onboarding_plan.json))

| | |
|---|---|
| Question | Does guided bank-feed setup in the first session raise week-four retention for self-serve? |
| Who | New self-serve accounts with no bank feed, assigned by account |
| Outcome | Share of **all registered** accounts still active in week four, set up or not |
| Size | 338 accounts per group, which can detect 10 points (80% power, 5% two-sided) |
| Time | 16 weeks of sign-ups, then 4 weeks of follow-up |
| Stop at once if | Support time rises more than 10 minutes per new account, or more than 15% of sign-ups quit at the bank step |
| Always | Customers can skip the step and upload files instead |
| Decide by | Roll out only if the 95% interval is above zero and every guardrail holds. No early stop for success |

**Main risk:** ten points is the smallest effect this test can see, not what we expect. A real gain of five points would matter less and might go undetected.
