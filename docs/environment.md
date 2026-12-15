# Environment

Actual versions recorded from the machine where DATHEON-PY-00 was
executed and verified on 2026-12-15. Nothing in this table is estimated.

| Component               | Version / location                          |
|-------------------------|---------------------------------------------|
| Operating system        | Ubuntu, Linux 7.0.0-44-generic (x86_64)     |
| Anaconda installation   | `~/anaconda3` (pre-existing, reused)        |
| Conda                   | 26.5.3                                      |
| Python (local verify)   | 3.14.6 — pre-installed `base` environment   |
| pip                     | 26.1.2                                      |
| pytest                  | 9.0.3 (pre-installed in `base`)             |
| Ruff                    | 0.15.1 (pre-installed in `base`)            |
| Git                     | 2.53.0                                      |
| GitHub CLI (`gh`)       | 2.106.1                                     |

## Deviation from the original foundation plan (recorded 2026-12-15)

The plan called for a dedicated Conda environment `datheon-python` with
Python 3.12 containing pip, pytest and ruff. Creation was attempted four
times (classic solver, libmamba solver, offline solve, and an IPv4-forced
retry). Every online attempt failed while downloading channel metadata:

```text
CondaHTTPError: HTTP 000 CONNECTION FAILED for url
<https://repo.anaconda.com/pkgs/main/linux-64/repodata.json>
```

Independent `curl` checks confirmed the cause is the local network, not
Conda configuration: IPv6 connections fail entirely and IPv4 transfers
from `repo.anaconda.com` and `pypi.org` stall at a few KB/s. The offline
solve found a valid plan but several packages were not in the local
package cache. No partial environment was created, and **no packages were
installed into `base` by this mission** — pytest and ruff were already
present in the pre-existing `base` environment.

At the student's instruction on 2026-12-15 ("use what is already
installed"), local verification therefore uses the pre-installed `base`
environment (Python 3.14.6, pytest 9.0.3, Ruff 0.15.1). Consequences,
recorded honestly rather than hidden:

- The environment smoke test now asserts Python **3.12+** instead of
  exactly 3.12. Ruff still targets `py312`, so project code remains
  constrained to the Python 3.12 language level.
- `environment.yml` now specifies Python 3.14 so that recreating a
  dedicated `datheon-python` environment on a healthy network reproduces
  the toolchain that was actually verified locally. Re-pin to 3.12 when
  the network allows recreating the originally planned environment.

## Reproducing the environment

On a machine with working access to the `defaults` channel:

```bash
conda env create -f environment.yml
conda activate datheon-python
```

For local verification with the already-installed Anaconda on this
machine, the `base` environment was used directly:

```bash
python --version          # 3.14.6 in ~/anaconda3/bin/python
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m pip check
```

## Verification results (2026-12-15, pre-installed `base` environment)

| Check                             | Result                                                        |
|-----------------------------------|---------------------------------------------------------------|
| `python -m pytest -q`             | **5 passed** in 0.04s                                         |
| `python -m ruff check .`          | **All checks passed**                                         |
| `python -m ruff format --check .` | **1 file already formatted**                                  |
| `python -m pip check`             | **Failed (pre-existing, unrelated to this project):** `woeusb-ng 0.2.12 requires termcolor / wxpython, which are not installed` |

`pip check` inspects the whole `base` environment. The `woeusb-ng`
failure predates this mission (no package was installed into `base` by
DATHEON-PY-00) and was deliberately not "fixed" here, because installing
packages into `base` is exactly what this project's isolation rules
forbid. The tools this project actually uses — pytest 9.0.3 and Ruff
0.15.1 — run correctly, as the passing test/lint/format gates above show.
On a freshly created dedicated environment from `environment.yml`,
`pip check` is expected to pass cleanly.

## R01 recovery attempt (2026-12-15)

DATHEON-PY-00-R01 tried to create a dedicated isolated environment
**offline from the local Conda cache** (no network, no `base`
modification), pinning the exact cached builds
`python=3.14.6 pip=26.1.2 pytest=9.0.3 ruff=0.15.1`:

- Attempt 1 failed in the offline solver/download phase: the cached
  channel metadata selected newer transitive builds that are not in the
  local package cache (`xz-5.8.4`, `ncurses-6.6`, `pygments-2.21.0`,
  `libexpat-2.10.0`, `xorg-libx11-1.8.14`, `xorg-xorgproto-2025.1` —
  only older builds such as xz 5.8.2 / ncurses 6.5 / pygments 2.20.0 are
  cached).
- Attempt 2 pinned those transitive dependencies to the cached versions;
  the solve still failed (no satisfiable offline plan with the cached
  build set).
- A `pip`-cache check found no locally cached wheels for pytest/ruff, so
  a `venv`-based fallback (without `--system-site-packages`) would have
  produced an empty environment unable to run the gates.

Per the R01 instructions, no further network retries were made. The
student **approved a temporary environment exception**: use the
pre-installed Anaconda `base` interpreter (Python 3.14.6) and its
pre-installed pytest 9.0.3 / Ruff 0.15.1, **without installing or
modifying anything in `base`**, for the foundation and the
standard-library internship tasks. This exception is recorded here and
in `docs/progress.md`; it does **not** claim that an isolated
environment was created or that dependency verification passed inside
one. The `pip check` limitation above (pre-existing `woeusb-ng` in
`base`) remains unresolved by design — unrelated system dependencies
are out of scope for this internship.

Version policy (aligned in `pyproject.toml`, `environment.yml`, README
and `tests/test_environment.py`): **minimum supported Python 3.12**
(Ruff `target-version = "py312"`); **actually tested: Python 3.14.6**.
When the network allows, recreate the dedicated environment with
`conda env create -f environment.yml`, re-pin Python to 3.12 if desired,
and re-run all gates inside it.

## Final QA results (DATHEON-PY-05, 2026-12-15)

Same interpreter/tools as above (Python 3.14.6, pytest 9.0.3,
Ruff 0.15.1), run against the finished repository:

| Check | Result |
|---|---|
| `python -m pytest -q` | **151 passed** (5 environment + 35 Hangman + 35 Portfolio + 36 Organizer + 40 Chatbot) |
| `python -m ruff check .` | **All checks passed** |
| `python -m ruff format --check .` | **10 files already formatted** |
| `python -m compileall -q` (all four task dirs) | **OK** |
| `python -m pip check` | **Failed (pre-existing `woeusb-ng` in shared `base` only — unchanged, not repaired, nothing installed by this project)** |

Minimum supported Python remains **3.12** (Ruff `py312`); **3.14.6** is
the version actually tested for every gate above.
