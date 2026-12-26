# Roadmap

Ledgerline is a fictional product. Dates and roles are simulated. This is a plan, not a record of delivery.

**Decision asked of the Head of Product (simulated):** approve the "Now" column and its **$56,491**. Everything after it waits for a result. **Review:** 2027-02-15.

| | Now (January to March) | Next, only if the test passes | Later (design only) |
|---|---|---|---|
| **Cost** | Ask the vendor whether it bills per call | If it does, send today's model only the leftovers: $9,170 a month | |
| **Quality** | Four-week shadow test on leftovers, starting with a time study | Limited pilot by account, with one-day rollback | Retire today's scoring model |
| **First month** | Guided bank-feed experiment: build, then 16 weeks of sign-ups | Roll out to all self-serve | Enterprise onboarding kit, partner access |
| **Price** | Ask enterprise customers at renewal | Premium plan, if they accept | Local currencies |
| **Trust** | Native review of the Spanish, a screen-reader session | Third language | Customer-success alerts |

## What opens each gate

| Gate | Date | Passes if | If not |
|---|---|---|---|
| Shadow test | 2027-02-15 | No more wrong matches than today, the vendor confirms pricing per call, and the new model settles at least **33 more of every 100 leftover payments** (7.7 points across all payments). That is where the extra revenue covers the model ([business case](BUSINESS_CASE.md)) | Stay on hold. Tighten the name check and test again, or wait for a price of $0.59 |
| Price test | 2027-04-05 | Customers accept at renewal and fewer than two give notice over price | Keep the $2.00 price |
| Onboarding, safety check | 2027-05-10 | Bank-step drop-off is 15% or less and support time is up at most 10 minutes | Stop the experiment |
| Onboarding, result | After 16 weeks of sign-ups and 4 of follow-up | The 95% interval is above zero | Drop guided setup and hold the interviews in the [PRD](PRD.md) |

If enrolment opened on 2027-01-04, the onboarding result could not arrive before 2027-05-24, so the May review checks safety only.

## Can the shadow test pass?

**Not with the matcher as it stands.** Version 1.0 made 6 wrong matches on our test ledger against 2 today, and more than today on 30 of 40 other ledgers. Version 1.1 stopped 4 of the 6 planted lookalikes and still fell for 2, then fell for 84 of 180 held-out lookalikes it had never seen; today's matcher fell for none (synthetic · measured, [lookalikes.json](../../../reports/stage-23/lookalikes.json)). We planted the lookalikes, so real payments may be kinder. About 13,000 leftovers in four weeks would pin down an error rate of 2 in 100 to within a quarter of a point.

In the shadow test nothing reaches a customer, so a wrong match is counted and the test goes on. In a pilot, one wrong match of $2,000 or more stops it. A person would therefore check every pilot match of that size first.

## Why this order

- **The first month comes first.** 380 of 400 lost accounts are self-serve, and 280 of those never got a first reconciled statement (synthetic · measured, [cohorts.json](../../../reports/stage-23/cohorts.json)). More quality cannot help an account that never saw a result.
- **The model waits** because it adds $0 on every payment at today's price (synthetic · projected, [comparison.json](../../../reports/stage-23/comparison.json)).
- **Price is tested apart from the model,** so each answer can be read alone.

## What we are choosing not to do

More paid sign-ups before retention improves. If week-four retention fell to 15%, each kept customer would cost $594 to win and return $413 ([scenarios_observed.json](../../../reports/stage-23/scenarios_observed.json), scenario 07).

**Main risk:** three tests share the same small team. If only one can run, run the onboarding experiment.
