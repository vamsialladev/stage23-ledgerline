# Architecture

**Later, on 2026-12-27, two real models were asked this stage's question:** [what they did, and what changes](REAL_MODEL_RUN.md). The app still calls none.

One Python process, one SQLite file, no external service. The company, its customers and all data are fictional.

## Context

```mermaid
flowchart LR
  bank["Bank statement (synthetic file)"] --> app
  proc["Processor settlements (synthetic file)"] --> app
  cust["Business customer<br/>English or Spanish"] -->|challenge, ask for a person| app
  staff["Analysts and reviewers"] -->|review, correct| app
  prod["Head of Product"] -->|compare, change assumptions| app
  subgraph app["Ledgerline, on this computer only"]
    rules["Rules first"] --> score["Score the rest"]
    score --> cases["Case workflow"]
    rules --> cases
    econ["Economics, cohorts, experiment"]
  end
  cases --> db[("SQLite<br/>append-only events")]
  econ --> db
  app --> exp["Export files with checksums"]
  app --> snap["Read-only snapshot, scanned first"]
  exp -.-> later["Other programs<br/>(none yet)"]
```

## Match, then review

```mermaid
sequenceDiagram
  participant F as Feeds
  participant M as Matcher
  participant L as Event log
  participant A as Analyst
  F->>F: check each row, set damaged rows aside with a reason
  F->>M: accepted rows
  M->>M: rules on every row: duplicate, reference and amount, fee, split, reversal
  M->>M: score only what is left
  alt sure
    M->>L: matched
  else unsure, or two fit equally well
    M->>L: in review
    A->>L: match (must add up to the cent) or no match, with a reason
  else nothing fits
    M->>L: exception, value still counted as unresolved
  end
```

If the settlement file is missing, every case becomes an unresolved exception with its value. When the file arrives, matching runs
again on those cases only.

## Challenge, then correct

```mermaid
sequenceDiagram
  participant C as Customer
  participant S as Server
  participant R as Reviewer
  participant R2 as Second reviewer
  participant L as Event log
  C->>S: challenge, with a reason and an action key
  S->>S: check owner, remove personal details from the note
  S->>L: challenged
  Note over C,S: the same key again returns the same receipt
  R->>S: uphold or correct
  S->>S: refuse anyone who decided or challenged this case
  alt uphold
    S->>L: upheld, with the reason
  else correct
    S->>L: correction approved
    opt $2,000 or more
      R2->>S: a different reviewer must apply it
    end
    S->>L: corrected. The original decision stays
  end
  C->>S: read the status in English or Spanish
```

## Change an assumption

```mermaid
sequenceDiagram
  participant P as Head of Product
  participant S as Server
  participant DB as Scenarios
  P->>S: new numbers from the comparison page
  S->>S: refuse unknown, locked or impossible values
  S->>DB: store a variant whose parent is the baseline
  S-->>P: both models recalculated
  Note over P,DB: the baseline is never edited. The same numbers give the same variant ID
```

## Case states

```mermaid
stateDiagram-v2
  [*] --> matched
  [*] --> in_review
  [*] --> exception
  [*] --> duplicate_closed
  in_review --> resolved: match
  in_review --> exception: no match
  exception --> resolved: match
  exception --> matched: late file arrives
  exception --> in_review: late file arrives
  matched --> challenged
  resolved --> challenged
  exception --> challenged
  duplicate_closed --> challenged
  challenged --> upheld
  challenged --> correction_approved
  correction_approved --> corrected
  correction_approved --> upheld: ruled on again
  corrected --> challenged: needs a new reviewer
  upheld --> challenged: needs a new reviewer
```

Asking for a person does not change the state. It flags the case in the inbox until someone answers.

## Data

| Tables | What they hold | How changes work |
|---|---|---|
| `feed_records`, `cases`, `matches`, `case_events`, `corrections` | source rows and the workflow. State is the last event | rows are only added. The database refuses edits and deletions |
| `scenarios`, `decisions` | assumptions and decision versions | the same protection. A change is a new record |
| `financial_entries`, `benefits` | costs and benefits, one owner each | the code only adds. Duplicate benefits are refused |
| `evidence` | labelled numbers and where they came from | a number can be marked invalid or withdrawn |
| `rejected_rows`, `plans`, `cohorts`, `experiments`, `meta` | damaged rows, plans, retention, registered plans, the synthetic marker | rebuilt by `demo` |

## Where the code is

| Part | File |
|---|---|
| Matching rules and score | [`s23_matching.py`](../../../meridian/stages/s23_matching.py) |
| Case workflow | [`s23_cases.py`](../../../meridian/stages/s23_cases.py) |
| Contribution, plans, sensitivity | [`s23_economics.py`](../../../meridian/stages/s23_economics.py) |
| Server and pages | [`server.py`](../../../meridian/web/server.py), [`pages.py`](../../../meridian/web/pages.py) |
| Exports and snapshot | [`s23_export.py`](../../../meridian/stages/s23_export.py), [`snapshot.py`](../../../meridian/web/snapshot.py) |

The interface is in the [API contract](../../API_CONTRACT.md) and the reasons are in [Decisions](../../DECISIONS.md).

## What it adds to a spreadsheet

- two real matchers on 424 synthetic payments with known answers, instead of typed-in success rates only
- a review queue, customer challenges and corrections that keep the first decision
- plans, support, overhead and retention, so contribution is not mistaken for profit
- a registered experiment, ranges, and exports that other programs can read
