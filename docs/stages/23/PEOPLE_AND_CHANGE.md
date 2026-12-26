# People and change

Ledgerline is a fictional product. Every person and role here is simulated, and the hours are synthetic · projected ([business_case.json](../../../reports/stage-23/business_case.json)).

**Decision asked of the operations manager (simulated):** agree, before the shadow test starts, that hours the model frees go to missing settlements and disputes, and that nobody loses a post because of the pilot. **Review:** 2027-02-15.

Why agree this now: full use of the new model on leftovers could free 466 of the team's 776 matching hours a month, the work of 3.6 of six analysts. They will work that out on day one. If we have not said what happens next, the reviews we depend on will suffer.

## Who is affected

| Who | Today | After a pilot |
|---|---|---|
| Analysts (6) | Match by hand payments that differ by a shortened name or a missing reference | Chase missing settlements, split payments and look-alike names. Fewer cases, each harder |
| Reviewers (2) | Rule on challenges | The same, plus a sample of the new model's automatic matches. They become the scarce resource |
| Business customers | See a match and may challenge it | The same page and the same rights, in English or Spanish |
| Support | Answers "where is my payment?" | Answers "talk to a person" requests from the inbox, with the case history on screen |
| Finance (simulated partner) | Sees rework as team cost | Gets time and cash reported apart, so freed hours are never booked as savings |

**What could go wrong for people:** the easy cases disappear, so each remaining hour is harder. If handling time per case rises, the freed hours were overstated.

## Who decides

| Decision | Recommends | Approves | Operates | Handles appeals |
|---|---|---|---|---|
| Model and pilot | Product analytics lead | Head of Product | Reconciliation operations manager | Customer resolution lead |
| Onboarding experiment | Product analytics lead | Head of Product | Customer onboarding manager | Customer resolution lead |
| Price test | Growth lead | Head of Product | Customer success manager | Customer resolution lead |
| One customer's correction | First reviewer | A second reviewer, from $2,000 up | Reviewer | Customer resolution lead |

Nobody approves their own recommendation. The server refuses a review by the person who made the match or raised the challenge.

## Training

Six hours each for eight people: 48 hours, about $1,670 of their time.

1. **Two hours, look-alikes.** Work through the wrong matches from our own test.
2. **Two hours, challenges.** Read a customer's message, rule on it, write a reason the customer could read.
3. **Two hours, stopping.** Practise calling a stop on a guardrail breach. Any analyst may do it.

## How we will know it is working

| Measure | Now | Target for a pilot |
|---|---|---|
| Payments sent to review that a person decided within one working day | 44 of 66 in a scripted demo day (synthetic · measured, from [outcome_counts.json](../../../reports/stage-23/outcome_counts.json)) | Not below the shadow-test level |
| Analyst decisions later corrected | not measured yet | No higher than before the pilot |
| Minutes per case | not measured yet; 5.2 assumed | Measured in the first week, before anything changes |
| Freed hours spent on the agreed work | not measured yet | Reported monthly by the operations manager |

## What we say, and when

| When | To | Message |
|---|---|---|
| Before the test | Analysts and reviewers, in person | "We are testing a model beside you for four weeks. It changes nothing you do. We will time some cases to learn what the work takes, not to rate you. No posts go because of this test." |
| Before a pilot | Customers in the pilot | "Some payments will be matched by a newer model. You can challenge any match, and a person who did not make it will check." |
| After the test | Everyone above | The result, including the wrong matches, whichever way it goes |

## A disagreement, and how it was settled

The growth lead wanted to sell the premium plan now, for $6,317 a month. Analytics showed that $5,712 of it came from the price rise and $0 from the model alone ([premium.json](../../../reports/stage-23/premium.json)). The model also made more wrong matches in our test, so the customers paying most would have met them first.

Both sides gave something up. Growth got its own price test and now owns that recommendation. Product gave up a quarter of possible revenue. The growth lead still disagrees about the delay, and the decision record says so.
