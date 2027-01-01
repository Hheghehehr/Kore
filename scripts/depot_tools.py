#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Clone and bootstrap Chromium depot_tools.

A fresh clone is not ready for `gn`. The wrappers in depot_tools run
`python-bin/python3`, which requires `python3_bin_reldir.txt`. That file is
written by `ensure_bootstrap` (or by `update_depot_tools` on the first
`gclient` run).

`gclient` can still sync without that file: its wrapper uses CIPD/`vpython3`
and, when `DEPOT_TOOLS_UPDATE=0`, skips `update_depot_tools`. Kore CI sets
that variable so depot_tools stays pinned, which is why a clone-only setup
can fetch Chromium and then fail at `gn gen`.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import depot_tools_dir, die  # noqa: E402

DEPOT_TOOLS_URL = (
    "https://chromium.googlesource.com/chromium/tools/depot_tools.git"
)
PYTHON3_BIN_RELDIR = "python3_bin_reldir.txt"


def depot_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = str(depot_tools_dir()) + os.pathsep + env.get("PATH", "")
    # Keep the clone pinned after bootstrap. The first-run update is what
    # would otherwise create python3_bin_reldir.txt, so bootstrap must run
    # before this environment is used with gn.
    env["DEPOT_TOOLS_UPDATE"] = "0"
    env["DEPOT_TOOLS_WIN_TOOLCHAIN"] = "0"
    return env


def python3_bin_dir(dest: Path | None = None) -> Path | None:
    root = dest or depot_tools_dir()
    reldir_file = root / PYTHON3_BIN_RELDIR
    if not reldir_file.is_file():
        return None
    rel = reldir_file.read_text(encoding="utf-8").strip()
    if not rel:
        return None
    bin_dir = (root / rel).resolve()
    for name in ("python3", "python3.exe"):
        if (bin_dir / name).is_file():
            return bin_dir
    return None


def is_bootstrapped(dest: Path | None = None) -> bool:
    return python3_bin_dir(dest) is not None


def clone_depot_tools(dry_run: bool = False) -> Path:
    dest = depot_tools_dir()
    if (dest / "gclient").exists():
        print(f"depot_tools already present at {dest}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "clone", "--depth", "1", DEPOT_TOOLS_URL, str(dest)]
    print("+", " ".join(cmd), flush=True)
    if not dry_run:
        subprocess.check_call(cmd)
    return dest


def bootstrap_depot_tools(dry_run: bool = False) -> Path:
    dest = clone_depot_tools(dry_run=dry_run)
    if dry_run:
        print("+", dest / "ensure_bootstrap")
        return dest
    if is_bootstrapped(dest):
        print(f"depot_tools already bootstrapped at {dest}")
        return dest
    ensure = dest / "ensure_bootstrap"
    if not ensure.exists():
        die(f"ensure_bootstrap missing from depot_tools at {dest}")
    env = os.environ.copy()
    env["PATH"] = str(dest) + os.pathsep + env.get("PATH", "")
    print("+", ensure, flush=True)
    subprocess.check_call([str(ensure)], cwd=dest, env=env)
    if not is_bootstrapped(dest):
        die(
            f"depot_tools bootstrap finished but {PYTHON3_BIN_RELDIR} is "
            f"missing or invalid under {dest}"
        )
    print(f"depot_tools bootstrapped at {dest}")
    return dest


def ensure_depot_tools(dry_run: bool = False) -> Path:
    return bootstrap_depot_tools(dry_run=dry_run)


def check_depot_tools() -> None:
    """Fail quickly if gn cannot start because depot_tools is not bootstrapped."""
    dest = depot_tools_dir()
    if not (dest / "gclient").exists():
        die(f"depot_tools is missing at {dest}")
    bin_dir = python3_bin_dir(dest)
    if bin_dir is None:
        die(
            f"{PYTHON3_BIN_RELDIR} not found under {dest}. "
            "Run python3 scripts/bootstrap.py or "
            "python3 scripts/ci_github.py bootstrap-depot-tools."
        )
    hermetic = dest / "python-bin" / "python3"
    if not hermetic.exists():
        die(f"depot_tools python wrapper missing: {hermetic}")
    version = subprocess.check_output(
        [str(hermetic), "-c", "import sys; print(sys.version.split()[0])"],
        text=True,
    ).strip()
    print(f"depot_tools hermetic python {version} ({bin_dir})")

    # Invoke gn.py through the hermetic interpreter. Putting depot_tools first
    # on PATH and running the gn wrapper can recurse: gn.py searches PATH for
    # a gn binary and may re-enter the wrapper when no Chromium checkout exists.
    env = os.environ.copy()
    proc = subprocess.run(
        [str(hermetic), str(dest / "gn.py"), "--help"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    combined = (proc.stdout or "") + (proc.stderr or "")
    if PYTHON3_BIN_RELDIR in combined:
        die(
            "gn still cannot start because depot_tools is not bootstrapped:\n"
            + combined
        )
    print("depot_tools bootstrap check passed")
