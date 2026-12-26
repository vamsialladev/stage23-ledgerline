# Pricing comparison

Ledgerline is a fictional product. Customers, prices and costs are synthetic.

**Decision asked of the Head of Product (simulated):** approve an opt-in price test for enterprise customers at renewal, apart from any model change (DEC-230003). **Review:** 2027-04-05.

## One month, by plan

| | Usage | Subscription | Enterprise terms | Premium (proposed) |
|---|---:|---:|---:|---:|
| For | Self-serve | Mid-market | Enterprise | Enterprise |
| Customers | 420 | 110 | 14 | 14 |
| Price | $2.00 a settled payment | $399 for 200, then $2.00 | $2.00 a settled payment | $2.40 a settled payment |
| Model | today's | today's | today's | new |
| Revenue | $28,560 | $44,770 | $28,560 | $37,901 |
| Contribution | $17,640 | $27,610 | $17,640 | $23,957 |
| Support | $3,780 | $7,150 | $5,880 | $5,880 |
| Contribution per settled payment | $1.24 | $1.23 | $1.24 | $1.52 |
| Cost to win one kept customer | $333 | $2,056 | $12,000 | not measured yet |
| Months to earn it back | 10.1 | 11.1 | 14.3 | not measured yet |
| Leave each month, after week four | 8% | 3% | 1% | 1% (assumed) |

**Self-serve is thin.** A kept self-serve customer brings $413 before leaving and costs $333 to win, or $1.24 back for each dollar. The 10.1 months above ignore those who leave on the way. That is why retention comes before more sign-ups.

synthetic · projected ([book.json](../../../reports/stage-23/book.json), [premium.json](../../../reports/stage-23/premium.json); prices in [stage23.json](../../../config/stage23.json)). Premium would replace the enterprise plan, so do not add the two columns.

## What the premium plan's gain is made of

| Change | Added contribution a month |
|---|---:|
| Price up 20%, same model | $5,712 |
| New model, same price | $0 |
| Both together | $6,317 |

The last $605 is the higher price on the extra payments the new model settles. **Customers would be paying for a price rise, not for the model.**

## Options

| Option | For | Against |
|---|---|---|
| **Ask first, at renewal** (recommended) | We learn whether customers accept it, and nobody moves without agreeing | Takes a quarter |
| Raise the price now | $5,712 a month at once | None of the 14 customers has been asked. If five leave, the gain is gone |
| Leave prices alone | No renewal risk | The product runs $18,920 a month short after overhead |

**Dissent:** customer success (simulated) expects harder renewal talks. They asked for a script and a floor price, and both are conditions of the test.

**Stop rule:** end the test if two customers give notice and name the price.

**What this test can and cannot show.** With 14 customers on yearly terms, only three or four would renew in a quarter. That is enough to hear objections and see a first yes or no. It is not enough to estimate how many would leave.

## If a competitor undercuts us

A fictional rival charges $1.50. Matching it costs $2,125 of contribution per 5,000 payments. Holding our price is better unless we lose more than about 40% of volume. Hold, and compete on how quickly errors get fixed ([competitor.json](../../../reports/stage-23/competitor.json)).

## If margins turn negative

At $1.00 a payment with $6.00 rework, both models lose money: $1,250 today's and $350 the new one, per 5,000 payments. The lowest price that covers cost is then $1.30. The response is to stop new quotes and honour signed prices to renewal ([scenarios_observed.json](../../../reports/stage-23/scenarios_observed.json), scenario 08).

## What we need

Agreement on a floor price and a renewal script before the first conversation.

## Where to see it

The local app shows these plans on the **Plans and retention** page.

![Plans and retention page, with the retention chart and the plans table.](screenshots/plans.png)
