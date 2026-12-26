# Business case

Ledgerline is a fictional product. Its customers, prices and volumes are synthetic. Unless marked otherwise, figures are synthetic · projected, from [business_case.json](../../../reports/stage-23/business_case.json).

**Decision asked of the finance partner (simulated):** release **$56,491** for two tests: $20,491 for the shadow test and $36,000 for the onboarding experiment. Also agree that freed analyst time is not booked as cash. Neither test commits us to a launch. **Review:** 2027-02-15.

## The short version

| Change against today, per month | Cash | Analyst time | After fixing wrong matches | One-time cost | Payback |
|---|---:|---:|---:|---:|---:|
| **1. Send today's model only the payments rules cannot decide** | $9,170 | $0 | $9,170 | $5,600 | 0.6 months |
| **2. Also run the new model on those leftovers** | $1,602 | $16,200 | $2,612 | $48,491 | 18.6 months |
| Run the new model on every payment | -$16,200 | $16,200 | -$15,190 | $40,000 | never |

- **Row 1 is the cheapest first step.** Our plan counts today's model as a $0.20 charge on every payment, but rules decide 76% of them. If the vendor bills per call, we stop paying for those, and no match changes. Nobody has asked the vendor yet, and asking is free.
- **Row 2 is the test we ask for.** It is worth $17,802 a month before wrong matches and $2,612 after them. Only $1,602 is cash. It is worked out without row 1, so do not add the two rows.
- **On every payment, the new model does not pay for itself.**

## What the problem costs today

| Who feels it | Cost |
|---|---|
| Analysts | 9,000 of 60,000 payments a month need a person: 776 hours, or all six analysts |
| Ledgerline | $27,000 a month in rework, $324,000 a year |
| Customers' finance teams | After one scripted working day, 53 of 424 test payments were still open, worth $32,399 of $294,883 (synthetic · measured) |
| New customers | 400 of 607 were gone by week four (synthetic · measured) |

**Is it worse than planned?** The plan assumes today's model settles 85% alone. On our test ledger it settled 78.3%. At that rate 13,020 payments a month need a person, and the monthly loss grows from $18,920 to $36,362. The test ledger is harder than the plan on purpose: no matcher could settle more than 88.7% of it, so the plan's 94% cannot be reached there either.

## What could sink the new model

**Wrong matches.** Fixing one takes about 45 minutes (public estimate), or $26.10. Matcher v1.0 fell for all six planted lookalikes. v1.1 stopped 4 of the 6 and still fell for 2, and it was designed after seeing them, so its planted result is not used here. On held-out lookalike shapes written after v1.1 was frozen, it made 9.7 more wrong matches per 1,000 payments than today's matcher, which costs $15,190 a month ([lookalikes.json](../../../reports/stage-23/lookalikes.json)). Those lookalikes were planted too, so the true rate is not known. The twin-payee control would lower the gap to 8.8 per 1,000; that is not counted.

| New model on leftovers | Total | After fixing wrong matches | Payback after them |
|---|---:|---:|---:|
| Planning rates (9 points more overall) | $17,802 | $2,612 | 18.6 months |
| Measured rates (8.0 points) | $14,858 | -$331 | never |
| Low case (5 points) | $5,802 | -$9,388 | never |

This prices our time, not the customer's trust. One enterprise customer brings $840 a month after support ([book.json](../../../reports/stage-23/book.json)), so losing four of them over wrong matches would erase the $2,612.

**A small gain.** The extra revenue covers the model only if it settles at least **33 more of every 100 leftover payments**. That equals 7.7 points across all payments. The plan needs 38. Our test ledger gave 34, and 40 other ledgers gave 19 to 44 ([ledger_spread.json](../../../reports/stage-23/ledger_spread.json), synthetic · measured).

## What a yes costs

| | One time | When |
|---|---:|---|
| Validation for the shadow test | $12,000 | Now |
| Model calls for four weeks | $8,491 | Now |
| Onboarding experiment | $36,000 | Now |
| Integration, if the shadow test passes | $28,000 | A new decision |
| Routing today's model, if the vendor bills per call | $5,600 | A new decision |

## Which assumptions change the answer

| Assumption | Base | What flips it |
|---|---|---|
| Minutes per failure | 5.2 ($3.00) | At 10 minutes, a full launch gains $15,120 a month before one-time cost and wrong matches. At 3 minutes it loses $6,804 |
| New model's cost per attempt | $0.65 | A pilot on every payment opens at $0.59 or less |
| Quality gain | 9 points | At 5 points, a full launch loses $1,000 per 5,000 payments. At 12 it gains $750 |
| Price per settled payment | $2.00 | Nothing between $1.50 and $2.50 |

Cost per attempt moves the result most ([sensitivity.json](../../../reports/stage-23/sensitivity.json)). Minutes per failure is the one we know least about, so the shadow test starts with a time study.

## The path to break-even

The product loses **$18,920** a month after $16,810 of support and $65,000 of overhead. These three steps would add $19,314 in cash, which only just closes the gap:

| Step | Cash a month | Needs |
|---|---:|---|
| Send today's model only the leftovers | $9,170 | The vendor bills per call |
| Raise the enterprise price 20% | $5,712 | Customers accept it. None has been asked |
| Then use the new model on the leftovers | $4,432 | The shadow test passes, with no more wrong matches than today |

None is proven, and all three would have to work. Growth is the other route: 84,636 payments a month, against 60,000 today.

## The onboarding experiment

If it keeps 10 more of every 100 self-serve sign-ups, it returns $36,694 in its first year on a $36,000 cost. **On money alone this is a thin case.** Below 9.8 points it does not pay back in a year, the count starts only after about 20 weeks of testing, and running guided setup afterwards is not priced. We recommend it because this is where 380 of the 400 lost accounts are, and we do not know why they leave.

## Public benchmarks used

An automated tool read each page on 2026-12-20. Full list and limits: [benchmarks.json](../../../config/benchmarks.json).

| Figure | Used for | Source and date |
|---|---|---|
| $24.36 an hour, median clerk pay | Analyst cost. With benefits it becomes $34.80 | [US Bureau of Labor Statistics](https://www.bls.gov/ooh/office-and-administrative-support/bookkeeping-accounting-and-auditing-clerks.htm), May 2025 |
| Wages are 70.0% of employer cost | The benefits added above | [US Bureau of Labor Statistics](https://www.bls.gov/news.release/ecec.nr0.htm), September 2026 |
| 45 minutes to correct a payment error | Cost of a wrong match. An estimate, not a measurement | [Association for Financial Professionals](https://www.financialprofessionals.org/training-resources/resources/articles/Details/the-true-cost-of-payments-now), 2022 |
| 16 months, median payback on winning a customer | Check on our 10.1 to 14.3 months | [Aleph and Benchmarkit](https://www.getaleph.com/answers/cac-payback-period-saas-2026), 2025 data |
| 80% software gross margin | Check on our 61.8% contribution margin, which is low because it carries rework | [Aleph and Benchmarkit](https://www.getaleph.com/blog/2026-saas-benchmarks-takeaways), 2025 data |

**We found no credible public figure** for the share of payments that fail to match, or for minutes per failed match. Both stay synthetic, and both are tested above.
