# Task 3 — Automated File Organizer & Cleanup Utility

## Official objective

Construct an autonomous desktop automation utility that organizes
cluttered directories (e.g. a Downloads folder). The script inspects
every file's extension, dynamically creates category subfolders
(`/Documents`, `/Images`, `/Videos`, `/Archives`, `/Code`), and safely
moves files while handling permission exceptions and naming collisions.

## Required deliverable

Automation script `organizer.py` that reliably organizes directory trees
with logging output. ✅ Implemented (DATHEON-PY-03), with safety defaults
beyond the brief (below).

## How to run

```bash
# Dry-run (default): report what WOULD move, touch nothing
python task_03_file_organizer/organizer.py ./some_directory

# Apply: actually move files
python task_03_file_organizer/organizer.py ./some_directory --apply
```

Try it safely on the bundled synthetic fixture first:

```bash
cp -r task_03_file_organizer/demo_files /tmp/demo_files
python task_03_file_organizer/organizer.py /tmp/demo_files          # dry-run
python task_03_file_organizer/organizer.py /tmp/demo_files --apply  # moves
```

## Safety design (read this before pointing it anywhere real)

- **Dry-run by default.** Files move only with an explicit `--apply`.
- **Never deletes, never overwrites.** Collisions become `name_1.ext`,
  `name_2.ext`, … (checked at plan time *and* again at move time).
- **Never follows symbolic links.** Symlinked files are skipped;
  a symlinked category folder (e.g. `Documents -> /elsewhere`) is
  refused with an error, so nothing can escape the target directory.
- **Hidden files are skipped** (e.g. `.secret.txt`, `.git`).
- **Top level only.** Subdirectories are never entered or reorganised
  (no recursion in this implementation).
- **Dangerous targets refused:** filesystem root, home directory
  itself, and system directories (`/etc`, `/usr`, `/tmp`, …).
- Per-file failures (permissions etc.) are logged and counted; the run
  continues and the summary reports partial failure honestly
  (exit code 1 with errors, 2 for an invalid target, 0 otherwise).

## Categories

Documents (pdf/doc/txt/md/csv/…), Images (jpg/png/…), Videos (mp4/…),
Audio (mp3/…), Archives (zip/tar.gz/…), Code (py/js/json/…), and Other
(unknown or missing extension). Extensions are matched case-insensitively
(`Photo.JPG` → Images); compound names use the last suffix
(`backup.tar.gz` → Archives).

## Execution summary

Mode (dry-run/applied), files discovered, eligible, moved, skipped,
collisions handled, errors encountered, plus per-problem messages.

## Tests

```bash
python -m pytest tests/test_organizer.py -q   # 36 tests
```

All filesystem tests use pytest `tmp_path` with synthetic files and cover:
classification/normalisation, no-extension/unknown files, dry-run safety,
relocation, collisions (no overwrite), idempotent re-runs, hidden files,
symlinked files and symlinked category dirs, dangerous-target rejection,
mocked permission errors, CLI exit codes.

Verified demo (synthetic dir): dry-run planned 5 moves with 1 collision;
`--apply` moved 5 files, renamed the colliding `report.pdf` to
`report_1.pdf` leaving the original untouched, and skipped the hidden file.

## Relevant Python concepts

`pathlib` (paths, suffixes, containment via `is_relative_to`), `os`/
`shutil.move`, `argparse`, `logging`, dataclasses for plans/summaries,
exception handling per file, symlink semantics, `tmp_path` testing,
defensive validation at trust boundaries.

## Known limitations

- Top level only — nested trees are intentionally untouched.
- No deletion/cleanup of duplicates or empty folders (by design:
  "organize", never "destroy").
- Very large directories are processed in one in-memory plan (fine for
  Downloads-scale use).

## Implementation status

Complete — verified by automated tests and a dry-run/apply demonstration
on synthetic files in a temporary directory. No real user directory was
organised during development.
