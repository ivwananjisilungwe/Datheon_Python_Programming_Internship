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
