# Decisions

How this repository was built, and why. Business decisions about the fictional product are separate records, in
[the launch decision](stages/23/LAUNCH_DECISION.md) and in `exports/stage-23/decisions.json`.

All of these were drafted on 2026-12-20 during Stage 23 by an AI coding assistant (Claude Code).
**The owner reviewed all 28 on 2026-12-21 and approved them, with three additions, to D-07, D-13 and D-20.**
D-29 to D-31 came after that review. The owner approved D-29 on 2026-12-21 and D-30 and D-31 on 2026-12-22.

## Decided by the owner

| Question | State |
|---|---|
| Which licence should this repository have? | Decided by the owner on 2026-12-22: all rights reserved, no open-source licence. Reading and forking on GitHub are fine. See `LICENSE`. |
| How is the code published? | Decided by the owner on 2026-12-25: this separate repository, with Stage 23 only and no history. The working repository stays private (D-61). |

## Foundation

**D-01. Standard library only, one process, one SQLite file.** The app has no runtime dependencies. A reader can run it
offline with Python alone. The cost is a hand-written router and HTML templates. Revisit if a second service or more
than one writer is needed.

**D-02. State is the last event, never a separate field.** A restart recovers every case from the log. Database triggers
refuse edits and deletions on the append-only tables. The cost is that listing cases needs a join.

**D-03. Money is whole cents, rounded once, half away from zero.** Ratios stay exact until display. This keeps the two
$5,250 results equal instead of nearly equal.

**D-04. A simulated clock.** Nothing in the demo reads the real time, so two runs give identical files. Speed is the
exception. It is measured by `bench` and kept in its own report.

**D-05. Personas, not sign-in.** The app has 14 fixed identities to show who may do what. This is not authentication, so
the server binds to this computer only and refuses any other host name.

**D-06. The manifest names the last commit that changed an input.** An export cannot contain the hash of the commit that
stores it. `code_dirty` says whether uncommitted changes were present.

## Matching

**D-07. No language model.** Both matchers are plain code. Matching a payment is a comparison of amounts, dates, references and
names, and it must give the same answer twice. So the usual checks for language-model features (cost per 1,000 requests,
prompt-injection cases, refusal cases) do not apply. The portfolio's default model, Claude Haiku 5.5, is not used. The
"new model" stands in for a costlier model, and its $0.65 price is an assumption from the brief.
*Added at review:* every public page says plainly that no AI model is called and that the "new model" is simulated code with an
assumed price. That covers the README, the app's pages and recorded snapshot, and the website case study.

**D-08. Rules first, for every payment, before any score.** A rule never loses a settlement to a guess. Rules decided 324
of 424 test payments, all correctly. That includes 4 refunds with no original payment, which they pass to a person.

**D-09. Thresholds were chosen on one ledger and reported on another.** The development ledger uses seed 20270103 and the
reported one 20270104. The two differ in
names and amounts, but not in difficulty, so a second seed alone proves little. Forty more ledgers vary the mix of cases as
well. There matcher v1.0 gained 4.0 to 14.7 points; v1.1 with the twin control (D-30) gains 3.8 to 14.4. The same generator
wrote them all.

**D-10. Six lookalike payments were planted.** The first version of the ledger produced no wrong matches, so it could not
test the controls. The planted cases make the wrong-match count a test result, not a real-world rate. Every page that shows
the count says so. Matcher v1.0 fell for all six. What followed is in D-29.

**D-11. "Settled" means settled correctly with no person.** Exceptions count as needing a person. The one exception is a
suppressed duplicate, where doing nothing is the right answer.

**D-12. High value starts at $2,000.** A $5,000 line caught almost no cases. $2,000 is about the largest 5% of this ledger.

## Economics

**D-13. The recommendation needs a margin of safety.** Break-even is $0.65 an attempt. A pilot opens at $0.59, where the gain
still pays if quality lands at the low end of its range. The app uses the same rule, which is stricter than an early draft: there,
any gain above zero opened a pilot. Both give the same answer at $0.65 and $0.20.
*Added at review:* the price alone does not open a pilot. There is no pilot while the lookalike test fails, that is, while
the new model makes more wrong matches than today's.

**D-14. Released time and cash are shown apart.** Freed analyst hours are not money until they replace hiring or overtime. Adding
them silently would turn a small cash gain into a large one.

**D-15. "Leftovers only" is shown as an option, not as the plan.** Running the new model only where rules fail looks much better.
It relies on two unknowns: per-call pricing, and the same quality gain on harder cases. The recommendation is to test both
unseen first. The plan counts today's model as a charge on every payment. If the vendor bills per call, sending it only the
leftovers saves $9,170 a month and comes first. Every option also shows its total after fixing wrong matches at our test's rate. The cost of this caution is a delay
of one test.

**D-16. The cost to win a customer is set near public payback medians.** The amounts are synthetic. No public source was found
for several other inputs, including the rate of reconciliation exceptions and the minutes each takes. Those stay synthetic and
are tested across a range.

## Access and privacy

**D-17. Other divisions cannot read this product's economics.** A test found that an analyst from another division could read
them through the API, although the pages refused. The check is now shared by both.

**D-18. Customers see the steps of their case, not the staff details.** The customer view leaves out who decided, staff notes,
scores and thresholds.

**D-19. Notes are redacted before they are stored.** Email addresses, account numbers and phone numbers are removed first, so
they never reach the log or the exports. It works by pattern and can miss unusual formats.

**D-20. A high-value correction needs two reviewers.** One rules on the challenge and another applies the correction. A first
match needs one person at any value, which is a known gap for a real product.
*Added at review:* the gap stays documented. "Two people for high-value first matches" is the first next step in the case study.

## Languages and the public snapshot

**D-21. The Spanish text was drafted with AI and has not been checked by a native editor.** Amounts keep the US format in both
languages, because the payments are in US dollars and must match the customer's bank statement.

**D-22. The snapshot lists every case that needed a person and ten that did not.** Publishing all 424 pages adds size, not
information. The page says how many it shows.

**D-23. The snapshot is scanned before it is written.** Any finding blocks the whole export. The scan is pattern-based, so a
person should still read public files.

## Tooling

**D-24. The container runs the demo and the tests, not the app.** Serving from a container would mean listening on the network
without real sign-in.

**D-25. Install the browser-test package with `npm install --prefix .`.** This folder has no `package.json`. Without `--prefix`,
npm uses the nearest one in a parent folder and can change packages there. That happened once during development.
Since 2026-12-21 the tests use the copy in this folder's own `node_modules`, which git ignores. They no longer need `AXE_PATH`.

**D-26. The exports use the wording "disputed exceptions" from the brief.** Each record says whether a customer actually challenged
the case, because most exceptions were never disputed.

**D-27. The website shows Stage 23 as `Next`.** The site's script did not know that status. It now accepts it: such a stage gets a
card, is not counted as published, and may link only inside the site.
Update, 2026-12-24: Stage 23 is finished, so the site now shows it as `Published`, the status for a case study with no live app.

**D-28. Authorship: the owner reviewed and approved every decision.** An AI coding assistant drafted these choices. The owner reviewed and approved all 31, D-01 to D-31, on 2026-12-21 and 2026-12-22.

## After the review

**D-29. Matcher v1.1, then a held-out test.** v1.0 fell for all six planted lookalikes, so the controls blocked it. v1.1 adds
one check: a bank word that is itself a whole company-name word in the settlement file is not a shortening, so it must match
exactly. On the planted test it then falls only for the two suffix twins, as today's matcher does, and still settles 368 of
424. That result is not independent: v1.1 was designed after the failure, by the author of the lookalikes. So v1.1 was frozen
(file hashes are in `reports/stage-23/lookalikes.json`), and only then were three new lookalike shapes written: swapped
letters, an extra word, and another company with the same shortened name. On 180 of them v1.1 fell for 84 and today's matcher
for none. **The controls hold the launch.** v1.0 stays reproducible: the check is a setting, and a test pins v1.0's six wrong
matches. Approved by the owner on 2026-12-21.

**D-30. The twin-payee control, on score-based matches only.** If the settlement file holds two payees whose names differ only
by legal suffix, a bank line cannot tell them apart. No score-based match to either is settled automatically: it goes to an
analyst. Rule matches, where reference and amount agree, are left alone. It runs after the matcher, for both matchers, in its
own module, so the frozen v1.1 file is unchanged. Effect: on the 40 varied ledgers, planted lookalikes that got through fall
from 75 of 237 to 0, for each matcher. It catches only 8 of v1.1's 84 held-out mistakes, by coincidence. Cost: on the
424-payment ledger it sends 4 more payments to a person with the new matcher (2 of them correct matches it would have
settled) and 2 more with today's. At 60,000 payments a month and about 5.2 minutes each, that is about 49 analyst hours a
month with the new matcher and 24 with today's (synthetic · projected). Approved by the owner on 2026-12-22.

**D-31. The business case charges v1.1 at its held-out wrong-match rate.** On the held-out ledgers v1.1 makes 9.7 more wrong
matches per 1,000 payments than today's matcher, both without the twin control. The planted test would have said 0, but v1.1
was designed on it. With the control on both matchers the gap is 8.8; that lower figure is shown but not counted, so the case
does not flatter the new model. Approved by the owner on 2026-12-22.

## The real model run

On 2026-12-27 two real models were asked the question of this stage ([what they did](stages/23/REAL_MODEL_RUN.md)). An AI coding assistant (Claude Code) drafted the decisions below, and they are **pending the owner's review**. The other stages they name are other projects.

**D-150. Real models are asked beside the apps, never inside them.** *(Drafted by AI, pending Vamsi's review.)* The runner has its own folder, needs a key and has caps. The apps call no model, and their saved results give the same files every time. So the exports stay as they were.

**D-154. Claude Sonnet 5.6 instead of the default where a wrong answer costs money (Stages 22, 23, 24, 27 and 29).** *(Drafted by AI, pending Vamsi's review.)* Claude Haiku 5.5 is the default because it is about 20 times cheaper. It missed both 95% floors in run 3, 121 of 150 critical cases against 150 of 150, and drafted 5 wrong refunds and 8 wrong declines in run 5. On payment tasks in run 1 its interval for critical ones starts under 95%. No model is released by this. Each one still goes through the gate of Stage 22.

**D-156. The upgrade stays on hold for a new reason (Stage 23, DEC-230001).** *(Drafted by AI, pending Vamsi's review.)* The measured price is far under the $0.59 that opens a pilot. But both models made more wrong matches than today, 7 and 4 against 2, and the record asks for no more than today. The unseen test stays the next step.

**What is here.** The cases, every answer and the scoring code. The code that called the models needs a key, and it stayed in the private repository. The app of this repository is unchanged.

## The Results Explorer and this repository

The owner asked for both on 2026-12-25. Numbers D-32 to D-59 are not used here.

**D-60. The hosted page is a Results Explorer, not the app.** The app has personas instead of sign-in (D-05), so it must not be
hosted. The explorer shows the saved results with no way to change anything. It is a small Streamlit page on free hosting, which
sleeps when nobody visits. It reads the committed reports and exports, the same files the snapshot is built from, so there is no
second copy to fall out of date. Each headline figure is read from its file when the page loads, and a test fails if it differs
from the published value. Streamlit is a dependency of the explorer only. The cost is one accepted audit finding, explained in
`SECURITY.md`.

**D-61. This repository is a published copy, built by a script.** The working repository stays private, because it also holds
unfinished stages. The script copies only what Stage 23 needs, and changes wording that made sense only there. Left out: other
stages, an unused starter page, a command that updates a private tracker, and three unused schemas. The copy was tested and
scanned by itself before it was published. The cost: `code_revision` in the exports names a commit in the private repository, so
a reader cannot look it up. The CI job "Committed results are what the code produces" shows that this code makes these files.
