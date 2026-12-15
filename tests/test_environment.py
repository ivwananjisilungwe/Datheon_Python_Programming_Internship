"""Environment smoke tests for DATHEON-PY-00.

These tests verify only that the development environment works: supported
Python version, essential standard-library modules, temporary files, and
CSV/JSON round-trips. They do not implement any internship task.
"""

import csv
import importlib
import io
import json
import sys
from pathlib import Path


def test_supported_python_version():
    """Project code targets Python 3.12+ on the installed interpreter.

    The dedicated Python 3.12 Conda environment could not be downloaded
    on 2026-12-15 (network failure to repo.anaconda.com), so verification
    uses the pre-installed Anaconda base Python 3.14. See
    docs/environment.md for the recorded deviation.
    """
    assert sys.version_info[:2] >= (3, 12)


def test_essential_standard_library_modules_available():
    """Essential standard-library modules import successfully."""
    for name in ("csv", "json", "math", "pathlib", "statistics", "tempfile"):
        module = importlib.import_module(name)
        assert module is not None


def test_temporary_file_creation_and_reading(tmp_path: Path):
    """A temporary file can be written and read back by pytest's fixture."""
    sample = tmp_path / "sample.txt"
    sample.write_text("datheon\n", encoding="utf-8")

    assert sample.read_text(encoding="utf-8") == "datheon\n"


def test_csv_serialization_round_trip():
    """Rows survive a CSV write/read round-trip via an in-memory stream."""
    rows = [
        {"name": "Ada", "score": "10"},
        {"name": "Grace", "score": "12"},
    ]
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=["name", "score"])
    writer.writeheader()
    writer.writerows(rows)

    stream.seek(0)
    reader = csv.DictReader(stream)
    assert list(reader) == rows


def test_json_serialization_round_trip():
    """Data survives a JSON dumps/loads round-trip unchanged."""
    payload = {"internship": "Datheon Python", "batch": 1, "weeks": 4}

    restored = json.loads(json.dumps(payload))

    assert restored == payload
