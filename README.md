# Datheon Python Programming Internship

Python internship projects completed for **Datheon Academy** — Python
Programming Internship, Batch 01 (started 14 December 2026; official
submission deadline 12 January 2027).

This repository is a learning workspace. Its goals are practical Python
mastery, reproducibility, code quality, and independent understanding of
every line of code submitted.

## Programme overview

The official programme requires completing two or three tasks from the
catalogue below. The plan for this repository is to complete all four for
personal learning and select the strongest three for submission.

## Task catalogue

| # | Task | Status |
|---|------|--------|
| 1 | Hangman Word Guessing Game (Console) | Not started |
| 2 | Stock Portfolio Performance Tracker | Not started |
| 3 | Automated File Organizer & Cleanup Utility | Not started |
| 4 | Rule-Based Interactive Terminal Assistant / Chatbot | Not started |

See each task folder for its objective, known deliverable, and relevant
Python concepts.

## Repository structure

```text
Datheon_Python_Programming_Internship/
├── task_01_hangman/
├── task_02_stock_portfolio/
├── task_03_file_organizer/
├── task_04_chatbot/
├── datasets/          # downloaded/generated data (not tracked; see .gitignore)
├── tests/             # automated tests (environment smoke tests for now)
├── docs/              # environment.md, roadmap.md, progress.md
├── .gitignore
├── .editorconfig
├── AGENTS.md
├── README.md
├── environment.yml
└── pyproject.toml
```

Personal study notes are kept outside this repository and are never
committed here.

## Environment setup

Prerequisites: an existing Anaconda installation.

> **Local verification note (2026-12-15):** creating a dedicated
> Python 3.12 environment failed repeatedly because downloads from
> `repo.anaconda.com` were unreachable on the local network. Offline
> recovery attempts in DATHEON-PY-00-R01 (cached Conda packages for a
> Python 3.14 environment) also found no satisfiable offline plan, and
> no pytest/ruff wheels are cached for a `venv` fallback. By the
> student's approved exception, local verification therefore uses the
> pre-installed Anaconda `base` environment (Python 3.14.6, pytest
> 9.0.3, Ruff 0.15.1); no packages were installed into `base` by this
> project. Minimum supported Python is 3.12 (Ruff targets `py312`);
> 3.14.6 is the version actually tested. See `docs/environment.md`.

Create the dedicated environment from the reproducible specification:

```bash
conda env create -f environment.yml
```

Or create it directly:

```bash
conda create -n datheon-python python=3.14 pip pytest ruff -y
```

Actual installed versions are recorded in `docs/environment.md`.

## Environment activation

```bash
conda activate datheon-python
```

Without activating, prefix any command with `conda run -n datheon-python`,
for example:

```bash
conda run -n datheon-python python --version
```

## Testing

```bash
python -m pytest
# or, with the dedicated environment created from environment.yml:
# conda run -n datheon-python python -m pytest
```

## Linting and formatting

```bash
python -m ruff check .
python -m ruff format --check .
python -m pip check
```

Ruff is configured in `pyproject.toml` for Python 3.12 with an 88-character
line length, essential error rules, import sorting, and conservative
modernisation rules.

## Current progress

Mission `DATHEON-PY-00` (Engineering Foundation) establishes this
workspace. It implements no internship task. See `docs/roadmap.md` and
`docs/progress.md` for the factual mission record. All four tasks remain
**Not started**.

## Author

- **Name:** Ivwananji Silungwe
- **Programme:** Python Programming Internship, Datheon Academy (Batch 01)
- **University:** Mulungushi University
