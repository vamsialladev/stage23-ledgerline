# Launch decision: hold the more accurate model

Ledgerline and Meridian Global Group are fictional. The data is synthetic and every role is simulated. Dates are simulated.

**Later:** real models were asked the same question on 2026-12-27, and that changed or added to the advice: [what they did](REAL_MODEL_RUN.md). This page shows the result from before that run.

**To:** Head of Product, Ledgerline (simulated). **From:** Product analytics lead (simulated). **Record:** DEC-230001, 2027-01-04.

## Decision requested

1. Hold the new matching model. Do not sell it at a premium.
2. Approve **$20,491** for a four-week shadow test on the payments our rules cannot decide.
3. Name someone to ask the vendor one question: **do you bill per call?**

The onboarding experiment ($36,000) is a separate decision, DEC-230002. Together they come to $56,491.

A shadow test runs the new model beside today's. Its answers are recorded and scored, and no customer sees them.

## Why

| Per 5,000 payments | Today's model | New model |
|---|---:|---:|
| Settled correctly | 4,250 (85%) | 4,700 (94%) |
| Revenue at $2.00 each | $8,500 | $9,400 |
| Model cost | $1,000 ($0.20 each) | $3,250 ($0.65 each) |
| Rework at $3.00 a failure | $2,250 | $900 |
| **Contribution** | **$5,250** | **$5,250** |

synthetic · projected ([comparison.json](../../../reports/stage-23/comparison.json)). The extra quality is worth exactly what it costs.

**The cheapest win does not need the new model.** Rules decide three payments in four, yet our plan counts today's model as a charge on all of them. If the vendor bills per call, sending it only the rest saves **$9,170 a month in cash**, and no match changes.

There may also be a better use for the new model. Rules decided 324 of 424 test payments with no model at all. Running the new model only on the other 100 could add **$2,612 to $17,802 a month**. The low end is after fixing wrong matches at the new matcher's rate on held-out lookalikes. Only $1,602 of it is cash, and the rest is analyst time (synthetic · projected, [business_case.json](../../../reports/stage-23/business_case.json)). Two things are unknown: whether the gain holds on those harder payments, and how many wrong matches come with it.

## Options

| Option | Decision | Reason |
|---|---|---|
| Send today's model only the leftovers | As soon as the vendor confirms | $9,170 a month in cash for $5,600 of work |
| Hold, and shadow test on leftovers | **Recommended** | Answers both unknowns with no customer exposed |
| Launch now, on every payment | No | Adds $0 a month at the planning rates and loses $2,943 a month at the rates we measured, on top of $40,000 up front |
| Limited pilot | Not yet | Opens at $0.59 an attempt and only with no more wrong matches than today. The price is $0.65, and the held-out lookalike test fails |
| Drop the new model | No | Saves nothing now and gives up the leftovers option |
| Raise the price instead | Separate test | $5,712 of the premium plan's $6,317 monthly gain is the price rise. No customer has been asked ([premium.json](../../../reports/stage-23/premium.json)) |

## Who disagreed

The growth lead (simulated) wanted the premium plan now, for its $6,317 a month. The answer was that this is a price gain, not a model gain, so it can be tested without the model. The growth lead accepted a price test with a review on 2027-04-05 (DEC-230003). Their objection stays on record: waiting costs a quarter.

## Risks

- **Wrong matches, in three steps.** Matcher v1.0 fell for all six planted lookalike companies, one on a payment of $2,000 or more, so the controls held it back. v1.1 stopped 4 of the 6 and still fell for 2, and it was designed after seeing them. On 180 held-out lookalikes written after v1.1 was frozen, it fell for 84; today's matcher fell for none. **So the controls hold the launch.** These lookalikes were planted, so this is a warning and not a forecast ([lookalikes.json](../../../reports/stage-23/lookalikes.json)).
- **They could take most of the gain.** At v1.1's held-out rate, fixing them would take $15,190 of the $17,802 a month.
- **The test may fail.** On today's evidence the new model breaks our own limit on wrong matches. If it does so again, we do not pilot.
- **A new control has a cost.** The twin-payee control sends a match to a person when two payees differ only by legal suffix. It stops the planted suffix twins for both matchers, and costs about 49 analyst hours a month with the new matcher (synthetic · projected).
- **Vendor pricing.** Both leftovers options only work if the vendor charges per call. Nobody has confirmed that.

## If a customer's payment is matched wrongly

The customer sees it on the payment page and challenges it in English or Spanish, or asks for a person. A reviewer who did not make the match decides. The first decision stays on record and the correction is added beside it. This works in the local app and is tested.

## What we need from you

Approval of the $20,491, and a named person to ask the vendor about pricing per call. The operations manager (simulated) runs the test.

## When we look again

- **Review:** 2027-02-15, with the shadow test results.
- **Re-open early:** if the price falls to **$0.59** an attempt or less. Break-even is $0.65. At $0.59 the model still pays if the quality gain is at the low end of its range (7.81 to 10.19 points). That range treats every payment as independent. If payments from one customer resemble each other, the safe price is lower, so the shadow test sets it again. A pilot also needs no more wrong matches than today.
- **In the shadow test,** wrong matches are counted and reach no customer.
- **In a pilot, stop the same day** if there are more wrong matches than today's model makes, or any on a payment of $2,000 or more. Today's model takes over new payments, and people check the matches the pilot already made.

**Evidence:** EV-230001, 230002, 230004 to 230008, 230016 to 230018 in [evidence.json](../../../exports/stage-23/evidence.json). The full record is in [decisions.json](../../../exports/stage-23/decisions.json).
