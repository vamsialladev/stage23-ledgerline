# Stage 23: what real models did

> Written by a script in the private working repository, from the saved answers.
> Fictional company, synthetic data. Figures without another label: **measured (real model run on synthetic data)**, 2026-12-27.

**In short.** With real models the price no longer holds the upgrade back. Wrong matches do: 7 and 4, against 2 today.

| | Claude Haiku 5.5 | Claude Sonnet 5.6 |
|---|---|---|
| Settled correctly | 336 of 400 | 354 of 400 |
| Given to a person | 57 | 42 |
| Wrong matches | 7 | 4 |
| Value of the wrong matches | $3,208.41 | $2,334.38 |
| Cost for 1,000 tasks | $0.18 | $3.04 |
| Time for one call, p50 and p95 | 0.71 s and 2.53 s | 0.76 s and 1.30 s |

Of 400 payments, today's matcher settles 312, the simulated new model 346, Claude Haiku 5.5 336 and Claude Sonnet 5.6 354. The simulation was close on settled payments, too kind on wrong matches (2, against 7 and 4) and wrong about the price: it assumed $0.65 an attempt, and the real calls cost $0.18 and $3.04 for 1,000. At those prices the contribution of a payment goes from $0.70 to $1.20 and $1.42 (projected, the customer's price and the cost of rework stay made up).

## What changes

| | Recommendation |
|---|---|
| Before | Hold the upgrade, because the extra quality is worth exactly what it costs. Test it unseen on the cases that rules cannot decide. |
| Now | Hold it for another reason. The price is far under the $0.59 that would open a pilot. But the record also asks for no more wrong matches than today, and both models make more. The unseen test stays the next step, now with Claude Sonnet 5.6 and with a person on every similar name. |

It concerns DEC-230001. The changed recommendations were drafted by an AI assistant and approved by Vamsi on 2026-12-27. No independent person has reviewed them.

The app of this stage still calls no model. Its saved figures and decisions are the ones from before the run.

## Limits

- The sum counts a wrong match like any other unsolved payment. In truth it costs more, so the gain is too high. The measured price is the model's tokens only. A vendor's margin, hosting and monitoring are not in it. 4 wrong matches against 2 in 400 are too few to say that Claude Sonnet 5.6 is worse than today, but the rule counts them. No customer was asked.
- One author made the cases, the prompts and the answer keys. Nobody else has checked them. Everything is synthetic, and synthetic text is tidier than real text. Each model was asked at the setting “low effort” only. Speed was measured from one home connection, with up to four calls at once.

Source: [run 4](../../../reports/real-runs/run-4.json), the sealed cases, every answer and the scoring code in [`realruns/`](../../../realruns/README.md).
