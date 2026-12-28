# Changelog

## 2026-12-27: the owner's approval

- The recommendations and design decisions that an AI assistant drafted are approved by Vamsi on 2026-12-27. The texts, the saved decision files and the tests say so. No result and no figure changed.
- This is the owner's approval. No independent person has reviewed the work.

## 2026-12-27, the real model run

- Two real models, Claude Haiku 5.5 and Claude Sonnet 5.6, were asked this stage's question on 400 synthetic cases, outside the app. The results are in
  [the note](docs/stages/23/REAL_MODEL_RUN.md), with every case and answer in [`realruns/`](realruns/README.md), and on a new tab of the Results Explorer.
- They changed or added to the advice. The change was drafted by an AI assistant and approved by Vamsi on 2026-12-27.
- The app, its exports and its earlier results are unchanged.

## 1.0.0, 2026-12-25

- First public version of Stage 23: the local matching app, its tests, reports, exports and documents, and the Results Explorer.
- The work was done from 2026-12-20 to 2026-12-25 in a private repository. The main steps, with reasons, are in
  [the decisions](docs/DECISIONS.md): matcher v1.0 failed the planted lookalikes, v1.1 stopped 4 of the 6, then v1.1 failed the
  held-out ones, so the launch is on hold.
