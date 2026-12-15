"""Safe automated file organizer & cleanup utility (DATHEON-PY-03).

Organises the *top level* of a target directory by file extension into
category subfolders (Documents, Images, Videos, Audio, Archives, Code,
Other). Safety is the default:

- **Dry-run unless ``--apply`` is passed** — the default run only reports.
- Files are **never deleted** and **never overwritten**; name collisions
  get a ``_1``, ``_2`` … suffix instead.
- Symbolic links are never followed (symlinked files/directories are
  skipped), hidden files are skipped, and nested directories are left
  completely alone (no recursion).
- Dangerous targets are refused: the filesystem root, the home directory,
  and well-known system directories.

Run it with::

    python task_03_file_organizer/organizer.py ./sample_files          # dry-run
    python task_03_file_organizer/organizer.py ./sample_files --apply  # move files
"""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("organizer")

# Extension (lowercase, with dot) -> category folder name.
EXTENSION_MAP: dict[str, str] = {
    # Documents
    ".pdf": "Documents",
    ".doc": "Documents",
    ".docx": "Documents",
    ".txt": "Documents",
    ".md": "Documents",
    ".rtf": "Documents",
    ".odt": "Documents",
    ".xls": "Documents",
    ".xlsx": "Documents",
    ".ppt": "Documents",
    ".pptx": "Documents",
    ".csv": "Documents",
    # Images
    ".jpg": "Images",
    ".jpeg": "Images",
    ".png": "Images",
    ".gif": "Images",
    ".webp": "Images",
    ".bmp": "Images",
    ".svg": "Images",
    ".ico": "Images",
    # Videos
    ".mp4": "Videos",
    ".mkv": "Videos",
    ".avi": "Videos",
    ".mov": "Videos",
    ".webm": "Videos",
    # Audio
    ".mp3": "Audio",
    ".wav": "Audio",
    ".flac": "Audio",
    ".ogg": "Audio",
    ".m4a": "Audio",
    # Archives
    ".zip": "Archives",
    ".tar": "Archives",
    ".gz": "Archives",
    ".bz2": "Archives",
    ".xz": "Archives",
    ".7z": "Archives",
    ".rar": "Archives",
    # Code
    ".py": "Code",
    ".js": "Code",
    ".ts": "Code",
    ".java": "Code",
    ".c": "Code",
    ".cpp": "Code",
    ".h": "Code",
    ".cs": "Code",
    ".go": "Code",
    ".rs": "Code",
    ".html": "Code",
    ".css": "Code",
    ".json": "Code",
    ".xml": "Code",
    ".yml": "Code",
    ".yaml": "Code",
    ".sh": "Code",
}

DEFAULT_CATEGORY = "Other"
CATEGORY_NAMES: tuple[str, ...] = tuple(dict.fromkeys(EXTENSION_MAP.values())) + (
    DEFAULT_CATEGORY,
)

# Resolved targets that must never be organised, however explicitly asked.
DANGEROUS_TARGETS: frozenset[Path] = frozenset(
    Path(p)
    for p in (
        "/",
        "/bin",
        "/boot",
        "/dev",
        "/etc",
        "/home",
        "/opt",
        "/proc",
        "/root",
        "/sbin",
        "/srv",
        "/sys",
        "/tmp",
        "/usr",
        "/var",
        "/var/tmp",
    )
)


def category_for(path: Path) -> str:
    """Return the category for *path* by its (lowercased) last extension."""
    return EXTENSION_MAP.get(path.suffix.lower(), DEFAULT_CATEGORY)


def validate_target(raw: Path) -> Path:
    """Resolve and safety-check *raw* as an organiser target directory.

    Raises ValueError for missing/non-directory paths, the filesystem
    root, the home directory, and known system directories.
    """
    target = raw.expanduser().resolve()
    if target == Path(target.anchor):
        raise ValueError(f"refusing to organise the filesystem root: {target}")
    if target == Path.home():
        raise ValueError(f"refusing to organise the home directory itself: {target}")
    if target in DANGEROUS_TARGETS:
        raise ValueError(f"refusing to organise a system directory: {target}")
    if not target.exists():
        raise ValueError(f"target directory does not exist: {target}")
    if not target.is_dir():
        raise ValueError(f"target is not a directory: {target}")
    return target


def unique_destination(directory: Path, filename: str, reserved: set[Path]) -> Path:
    """Return a non-colliding destination for *filename* in *directory*.

    Collisions (against the filesystem and destinations already planned
    in this run) are resolved as ``name_1.ext``, ``name_2.ext`` … — an
    existing file is never overwritten.
    """
    candidate = directory / filename
    if not candidate.exists() and candidate not in reserved:
        return candidate
    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1
    while True:
        candidate = directory / f"{stem}_{counter}{suffix}"
        if not candidate.exists() and candidate not in reserved:
            return candidate
        counter += 1


@dataclass(frozen=True)
class MovePlan:
    """One planned relocation (source file -> destination path)."""

    source: Path
    destination: Path
    category: str


@dataclass
class OrganizerSummary:
    """Counts and messages from an organise run."""

    discovered: int = 0
    eligible: int = 0
    moved: int = 0
    skipped: int = 0
    collisions: int = 0
    errors: int = 0
    messages: list[str] = field(default_factory=list)

    def as_text(self, apply: bool) -> str:
        """Render the execution summary shown to the user."""
        mode = "APPLIED" if apply else "DRY-RUN (no files moved)"
        lines = [
            f"Mode: {mode}",
            f"Files discovered: {self.discovered}",
            f"Files eligible: {self.eligible}",
            f"Files moved: {self.moved}",
            f"Files skipped: {self.skipped}",
            f"Filename collisions handled: {self.collisions}",
            f"Errors encountered: {self.errors}",
        ]
        lines.extend(f"  ! {message}" for message in self.messages)
        return "\n".join(lines)


def build_plan(target: Path) -> tuple[list[MovePlan], OrganizerSummary]:
    """Plan moves for the top level of *target* (never recurses).

    Symlinks, hidden files, directories (including category folders),
    and non-regular files are counted as skipped.
    """
    summary = OrganizerSummary()
    plans: list[MovePlan] = []
    reserved: set[Path] = set()
    for entry in sorted(target.iterdir(), key=lambda p: p.name):
        summary.discovered += 1
        if entry.is_symlink() or entry.name.startswith("."):
            summary.skipped += 1
            continue
        if entry.is_dir():
            summary.skipped += 1
            continue
        if not entry.is_file():
            summary.skipped += 1
            continue
        category = category_for(entry)
        destination = unique_destination(target / category, entry.name, reserved)
        if destination.name != entry.name:
            summary.collisions += 1
        reserved.add(destination)
        plans.append(MovePlan(source=entry, destination=destination, category=category))
    summary.eligible = len(plans)
    return plans, summary


def execute_plan(
    target: Path,
    plans: list[MovePlan],
    summary: OrganizerSummary,
    apply: bool,
    log: logging.Logger,
) -> OrganizerSummary:
    """Execute (or simulate) each planned move, tolerating failures.

    A failure on one file is logged and counted, never fatal to the run.
    Destinations are re-checked for containment and collisions at move
    time, and symlinked category directories are refused.
    """
    reserved: set[Path] = set()
    for plan in plans:
        destination_dir = target / plan.category
        if destination_dir.is_symlink():
            summary.errors += 1
            summary.messages.append(
                f"{destination_dir} is a symbolic link — skipped {plan.source.name}"
            )
            logger.error("Refusing symlinked category dir: %s", destination_dir)
            continue
        if not apply:
            logger.info("[dry-run] %s -> %s", plan.source, plan.destination)
            continue
        # Re-validate right before touching the filesystem (TOCTOU guard).
        if plan.source.is_symlink() or not plan.source.is_file():
            summary.skipped += 1
            summary.messages.append(f"source changed/skipped: {plan.source}")
            continue
        try:
            destination_dir.mkdir(parents=True, exist_ok=True)
            if (
                destination_dir.is_symlink()
                or not destination_dir.resolve().is_relative_to(target)
            ):
                summary.errors += 1
                summary.messages.append(
                    f"destination escapes target or is a symlink: {destination_dir}"
                )
                logger.error("Unsafe destination dir: %s", destination_dir)
                continue
            destination = unique_destination(
                destination_dir, plan.source.name, reserved
            )
            if destination != plan.destination:
                summary.collisions += 1
                plan = MovePlan(plan.source, destination, plan.category)
            reserved.add(destination)
            shutil.move(str(plan.source), str(destination))
        except OSError as exc:
            summary.errors += 1
            summary.messages.append(f"{plan.source.name}: {exc}")
            logger.error("Failed to move %s: %s", plan.source, exc)
            continue
        summary.moved += 1
        logger.info("Moved %s -> %s", plan.source, plan.destination)
    return summary


def organize_directory(
    raw_target: Path,
    apply: bool = False,
    log: logging.Logger | None = None,
) -> OrganizerSummary:
    """Validate, plan and (optionally) execute an organisation run."""
    log = log or logger
    target = validate_target(raw_target)
    plans, summary = build_plan(target)
    return execute_plan(target, plans, summary, apply=apply, log=log)


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point. Returns 0 on success, 1 on per-file
    errors, 2 on an unsafe/invalid target."""
    parser = argparse.ArgumentParser(
        description="Organise a directory by file extension (dry-run by default)."
    )
    parser.add_argument(
        "target", type=Path, help="directory to organise (top level only)"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="actually move files (without this flag only a dry-run is performed)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        summary = organize_directory(args.target, apply=args.apply)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(summary.as_text(apply=args.apply))
    return 1 if summary.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
