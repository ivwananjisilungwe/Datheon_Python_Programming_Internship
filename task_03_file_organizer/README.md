# Task 3 — Automated File Organizer & Cleanup Utility

## Official objective

Construct an autonomous desktop automation utility that organizes
cluttered directories (e.g. a Downloads folder). The script inspects
every file's extension, dynamically creates category subfolders
(`/Documents`, `/Images`, `/Videos`, `/Archives`, `/Code`), and safely
moves files while handling permission exceptions and naming collisions.

Suggested approach: an extension-mapping dictionary, `os.scandir()` and
`shutil.move()` to relocate files, `try`/`except` blocks for
`FileExistsError`/`PermissionError`, and a formatted execution summary
showing total files relocated. Reference:
<https://docs.python.org/3/library/shutil.html>

## Required deliverable

Automation script `organizer.py` that reliably organizes directory trees
with logging output.

## Official dataset

None provided. Test fixtures will be created locally during
implementation.

## Relevant Python concepts

- `pathlib`, `os.scandir()` and `shutil.move()` for filesystem operations
- Extension-based classification with dictionaries
- Directory creation and safe file moving (collision handling)
- Explicit exception handling for permission/filesystem errors
- Execution logging/summaries

## Implementation status

Not started
