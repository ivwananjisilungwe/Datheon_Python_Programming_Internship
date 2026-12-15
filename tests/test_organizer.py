"""Tests for DATHEON-PY-03 (task_03_file_organizer/organizer.py).

All filesystem tests run inside pytest tmp_path directories with
synthetic files. No real user directory is ever touched.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_MODULE_PATH = _REPO_ROOT / "task_03_file_organizer" / "organizer.py"
_spec = importlib.util.spec_from_file_location("organizer", _MODULE_PATH)
assert _spec is not None and _spec.loader is not None
organizer = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("organizer", organizer)
_spec.loader.exec_module(organizer)


def make_files(directory: Path, names: list[str]) -> None:
    for name in names:
        (directory / name).write_text(f"content of {name}\n", encoding="utf-8")


# --- Classification -----------------------------------------------------------


@pytest.mark.parametrize(
    "filename,expected",
    [
        ("report.pdf", "Documents"),
        ("notes.TXT", "Documents"),  # uppercase extension normalised
        ("photo.JPG", "Images"),
        ("song.mp3", "Audio"),
        ("movie.MP4", "Videos"),
        ("backup.tar.gz", "Archives"),  # last suffix decides
        ("script.Py", "Code"),
        ("data.json", "Code"),
        ("mystery.xyz", "Other"),  # unknown extension
        ("LICENSE", "Other"),  # no extension
        ("archive", "Other"),
    ],
)
def test_category_for(filename, expected):
    assert organizer.category_for(Path(filename)) == expected


# --- Target validation ----------------------------------------------------------


def test_validate_missing_directory(tmp_path):
    with pytest.raises(ValueError, match="does not exist"):
        organizer.validate_target(tmp_path / "missing")


def test_validate_rejects_file_as_target(tmp_path):
    file_path = tmp_path / "afile.txt"
    file_path.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="not a directory"):
        organizer.validate_target(file_path)


@pytest.mark.parametrize("dangerous", ["/", "/etc", "/usr", "/home", "/tmp"])
def test_validate_rejects_dangerous_targets(dangerous):
    with pytest.raises(ValueError):
        organizer.validate_target(Path(dangerous))


def test_validate_rejects_home_directory():
    with pytest.raises(ValueError, match="home"):
        organizer.validate_target(Path.home())


def test_validate_accepts_normal_directory(tmp_path):
    assert organizer.validate_target(tmp_path) == tmp_path.resolve()


# --- Planning ---------------------------------------------------------------------


def test_build_plan_assigns_categories_and_contained_destinations(tmp_path):
    make_files(tmp_path, ["a.pdf", "b.jpg", "c.mp3", "d.bin"])
    plans, summary = organizer.build_plan(tmp_path)
    assert summary.discovered == 4
    assert summary.eligible == 4
    assert summary.skipped == 0
    by_name = {p.source.name: p for p in plans}
    assert by_name["a.pdf"].category == "Documents"
    assert by_name["b.jpg"].destination == tmp_path / "Images" / "b.jpg"
    assert by_name["d.bin"].category == "Other"
    for plan in plans:
        assert plan.destination.is_relative_to(tmp_path)


def test_build_plan_skips_hidden_dirs_and_symlinks(tmp_path):
    make_files(tmp_path, ["visible.txt", ".hidden.txt"])
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "nested.txt").write_text("nested\n", encoding="utf-8")
    target_file = tmp_path / "visible.txt"
    (tmp_path / "link.txt").symlink_to(target_file)

    plans, summary = organizer.build_plan(tmp_path)
    planned_names = {p.source.name for p in plans}
    assert planned_names == {"visible.txt"}  # nested file NOT planned (no recursion)
    assert summary.discovered == 4  # visible, hidden, subdir, link
    assert summary.skipped == 3


# --- Dry-run safety ---------------------------------------------------------------


def test_dry_run_moves_nothing(tmp_path):
    make_files(tmp_path, ["a.pdf", "b.jpg"])
    summary = organizer.organize_directory(tmp_path, apply=False)
    assert summary.eligible == 2
    assert summary.moved == 0
    assert (tmp_path / "a.pdf").exists()
    assert (tmp_path / "b.jpg").exists()
    assert not (tmp_path / "Documents").exists()
    assert not (tmp_path / "Images").exists()


# --- Apply mode ---------------------------------------------------------------------


def test_apply_moves_files_into_categories(tmp_path):
    make_files(tmp_path, ["a.pdf", "b.JPG", "c"])
    summary = organizer.organize_directory(tmp_path, apply=True)
    assert summary.moved == 3
    assert summary.errors == 0
    assert (tmp_path / "Documents" / "a.pdf").read_text(encoding="utf-8")
    assert (tmp_path / "Images" / "b.JPG").exists()
    assert (tmp_path / "Other" / "c").exists()
    assert not (tmp_path / "a.pdf").exists()


def test_collision_never_overwrites_existing(tmp_path):
    make_files(tmp_path, ["a.pdf"])
    docs = tmp_path / "Documents"
    docs.mkdir()
    (docs / "a.pdf").write_text("ORIGINAL - do not overwrite\n", encoding="utf-8")
    summary = organizer.organize_directory(tmp_path, apply=True)
    assert summary.collisions >= 1
    assert (docs / "a.pdf").read_text(
        encoding="utf-8"
    ) == "ORIGINAL - do not overwrite\n"
    assert (docs / "a_1.pdf").exists()


def test_repeated_execution_is_idempotent(tmp_path):
    make_files(tmp_path, ["a.pdf", "b.jpg"])
    first = organizer.organize_directory(tmp_path, apply=True)
    second = organizer.organize_directory(tmp_path, apply=True)
    assert first.moved == 2
    assert second.moved == 0
    assert second.eligible == 0
    assert (tmp_path / "Documents" / "a.pdf").exists()


def test_empty_directory(tmp_path):
    summary = organizer.organize_directory(tmp_path, apply=True)
    assert summary.discovered == 0
    assert summary.moved == 0
    assert summary.errors == 0
    assert "Files discovered: 0" in summary.as_text(apply=True)


def test_hidden_file_never_moved(tmp_path):
    make_files(tmp_path, [".secret.pdf", "shown.pdf"])
    organizer.organize_directory(tmp_path, apply=True)
    assert (tmp_path / ".secret.pdf").exists()
    assert (tmp_path / "Documents" / "shown.pdf").exists()


def test_symlinked_file_skipped_and_target_untouched(tmp_path):
    external = tmp_path.parent / "external_keep.txt"
    external.write_text("keep me\n", encoding="utf-8")
    work = tmp_path / "work"
    work.mkdir()
    (work / "link.pdf").symlink_to(external)
    summary = organizer.organize_directory(work, apply=True)
    assert summary.moved == 0
    assert (work / "link.pdf").is_symlink()
    assert external.read_text(encoding="utf-8") == "keep me\n"


def test_symlinked_category_dir_is_refused(tmp_path):
    external_dir = tmp_path.parent / "external_docs"
    external_dir.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    (work / "a.pdf").write_text("data\n", encoding="utf-8")
    (work / "Documents").symlink_to(external_dir, target_is_directory=True)

    summary = organizer.organize_directory(work, apply=True)
    assert summary.errors == 1
    assert summary.moved == 0
    assert (work / "a.pdf").exists()  # still in place
    assert not (external_dir / "a.pdf").exists()  # nothing escaped outside


def test_permission_error_on_one_file_does_not_stop_run(tmp_path, monkeypatch):
    make_files(tmp_path, ["good.pdf", "bad.pdf", "pic.jpg"])
    real_move = organizer.shutil.move

    def flaky_move(src, dst):
        if "bad" in str(src):
            raise PermissionError("mock permission denied")
        return real_move(src, dst)

    monkeypatch.setattr(organizer.shutil, "move", flaky_move)
    summary = organizer.organize_directory(tmp_path, apply=True)
    assert summary.moved == 2
    assert summary.errors == 1
    assert (tmp_path / "Documents" / "good.pdf").exists()
    assert (tmp_path / "Images" / "pic.jpg").exists()
    assert (tmp_path / "bad.pdf").exists()  # failed file left in place


def test_unique_destination_numbering(tmp_path):
    first = organizer.unique_destination(tmp_path, "a.txt", set())
    assert first == tmp_path / "a.txt"
    first.write_text("x", encoding="utf-8")
    second = organizer.unique_destination(tmp_path, "a.txt", set())
    assert second == tmp_path / "a_1.txt"
    second.write_text("y", encoding="utf-8")
    third = organizer.unique_destination(tmp_path, "a.txt", {tmp_path / "a_2.txt"})
    assert third == tmp_path / "a_3.txt"  # a_2 reserved by this run's plan


def test_summary_text_reports_mode_and_counts(tmp_path):
    make_files(tmp_path, ["a.pdf"])
    summary = organizer.organize_directory(tmp_path, apply=False)
    text = summary.as_text(apply=False)
    assert "DRY-RUN" in text
    assert "Files eligible: 1" in text
    assert "Errors encountered: 0" in text


def test_main_dry_run_exit_code_and_output(capsys, tmp_path):
    make_files(tmp_path, ["a.pdf"])
    exit_code = organizer.main([str(tmp_path)])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "DRY-RUN" in out
    assert (tmp_path / "a.pdf").exists()


def test_main_apply_moves_files(capsys, tmp_path):
    make_files(tmp_path, ["a.pdf"])
    exit_code = organizer.main([str(tmp_path), "--apply"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "APPLIED" in out
    assert (tmp_path / "Documents" / "a.pdf").exists()


def test_main_invalid_target_exit_code_2(capsys, tmp_path):
    exit_code = organizer.main([str(tmp_path / "missing")])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Error" in captured.err
