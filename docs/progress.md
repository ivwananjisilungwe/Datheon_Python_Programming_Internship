# Progress

Factual mission completion record. A mission is marked complete only when
its verification gates pass with real command output.

| Mission      | Title                                   | Status              | Date       |
|--------------|------------------------------------------|---------------------|------------|
| DATHEON-PY-00 | Engineering Foundation (+R01 recovery)  | Complete (published)| 2026-12-15 |
| DATHEON-PY-01 | Hangman Word Guessing Game              | Complete            | 2026-12-15 |
| DATHEON-PY-02 | Stock Portfolio Performance Tracker     | Complete            | 2026-12-15 |
| DATHEON-PY-03 | Automated File Organizer                | Complete            | 2026-12-15 |
| DATHEON-PY-04 | Rule-Based Terminal Chatbot             | Complete            | 2026-12-15 |
| DATHEON-PY-05 | Quality Assurance and Learning Review   | Complete            | 2026-12-15 |
| DATHEON-PY-06 | Final Submission Preparation            | Submitted (under review) | 2026-12-15 |

## DATHEON-PY-00 — Engineering Foundation (+ R01)

- Foundation scaffold, configuration, documentation and environment
  smoke tests committed as `569f10d`; official task requirements and
  datasets recorded in `7129328`.
- Environment exception (student-approved): dedicated Conda environment
  creation failed online (3.12, network) and offline (cached 3.14
  transitive builds missing); verification used pre-installed Anaconda
  `base` Python 3.14.6 / pytest 9.0.3 / Ruff 0.15.1 **without modifying
  base**. Minimum supported Python remains 3.12 (Ruff `py312`); 3.14.6
  is the tested version. Details: `docs/environment.md`.
- R01 corrections committed as `0539c57` ("fix: document and verify
  Python environment compatibility"); foundation published to GitHub
  (`main` + `feature/datheon-py-00-foundation`, remote hashes verified
  with `git ls-remote`) after the owner created the empty public repo
  manually (token lacked `createRepository` permission).

## DATHEON-PY-01 — Hangman (`da57936`)

`task_01_hangman/hangman.py` on branch `feature/datheon-py-01-hangman`,
fast-forwarded to `main` and pushed. 35 tests passed; win/loss/seeded
terminal demos verified. Official word list vendored as `words.txt`.

## DATHEON-PY-02 — Stock Portfolio Tracker (`1000cbb`)

`task_02_stock_portfolio/portfolio.py` (Decimal calculations, weighted
returns, CSV export, synthetic-labelled prices fixture) on branch
`feature/datheon-py-02-stock-portfolio`, fast-forwarded and pushed.
35 tests passed; `--demo` verified (invested 3870.00, market 6057.90,
weighted return 56.53%). Official dataset inspection recorded: 503
symbols, no duplicates/missing, **no price column**.

## DATHEON-PY-03 — File Organizer (`3fedc3b`)

`task_03_file_organizer/organizer.py` (dry-run default, `--apply` to
move, no delete/overwrite, symlink + dangerous-target refusal) on branch
`feature/datheon-py-03-file-organizer`, fast-forwarded and pushed.
36 tests passed; dry-run/apply demo on synthetic files verified
(collision renamed, original preserved, hidden file skipped).

## DATHEON-PY-04 — Rule-Based Chatbot (`ad3d8b9`)

`task_04_chatbot/chatbot.py` (prioritised regex intents, multi-intent
replies, validated official FAQ dataset, stage machine) on branch
`feature/datheon-py-04-chatbot`, fast-forwarded and pushed. 40 tests
passed; scripted live conversation verified incl. multi-intent reply and
clean exit.

## DATHEON-PY-05 — Final QA

Repository-wide gates on Python 3.14.6: **151 passed** (5 environment +
35 Hangman + 35 Portfolio + 36 Organizer + 40 Chatbot); Ruff check and
format check passed; `compileall` passed. `python -m pip check` still
reports only the pre-existing unrelated `woeusb-ng` failure in the shared
`base` environment (not repaired; nothing installed by this project).
Privacy review: no credentials, application IDs, personal emails or
private study materials in tracked files. All four applications were
re-executed successfully (win/loss games, portfolio demo + CSV, organizer
dry-run/apply on synthetic fixtures, multi-intent chatbot conversation).

## DATHEON-PY-06 — Submission Preparation (submitted)

Comparison and recommendation are recorded in the author's private
final-review notes: the originally recommended submission tasks were **Task 2, Task 3 and Task 4** (the portal form ultimately persisted all four tasks as completed)
(all four implementations remain in the repository). At the author's
explicit instruction, the submission was executed in the Datheon
student dashboard on **2026-12-15** with this repository's URL and the
author's LinkedIn profile; the dashboard confirmed receipt with
"Project Submitted & Awaiting Directorate Evaluation" (Step 03:
Under Review). Certification is issued only upon successful directorate
evaluation and is **not** claimed here. The dashboard allows editing
the submission for 24 hours after submitting.

Live demo (added 2026-12-15 via Edit/Revise within the 24-hour window):
<https://datheon-python-demo.vercel.app> — Vercel deployment of the `demo/`
folder (production deployment `dpl_6NNCRWHsi97ihYqQFNtpqJhpGbLS` READY;
all three API endpoints smoke-tested live with HTTP 200).
