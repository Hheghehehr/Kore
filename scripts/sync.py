#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Sync Chromium dependencies, apply Kore patches, and install branding.

Run after scripts/bootstrap.py. Safe to re-run.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import (  # noqa: E402
    chromium_root,
    chromium_src,
    depot_tools_dir,
    die,
    overlay_root,
    read_pin,
)


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None,
        dry_run: bool = False) -> None:
    print("+", " ".join(cmd))
    if dry_run:
        return
    subprocess.check_call(cmd, cwd=cwd, env=env)


def path_env() -> dict[str, str]:
    env = os.environ.copy()
    depot = str(depot_tools_dir())
    env["PATH"] = depot + os.pathsep + env.get("PATH", "")
    env["DEPOT_TOOLS_UPDATE"] = "0"
    return env


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-gclient", action="store_true")
    parser.add_argument("--no-history", action="store_true")
    args = parser.parse_args()
    pin = read_pin()
    src = chromium_src()
    print(f"Syncing Kore against Chromium {pin['version']}")

    bootstrap = [
        sys.executable,
        str(overlay_root() / "scripts" / "bootstrap.py"),
    ]
    if args.dry_run:
        bootstrap.append("--dry-run")
    if args.no_history:
        bootstrap.append("--no-history")
    run(bootstrap, dry_run=False)

    if not args.dry_run and not src.exists():
        die(f"Chromium src missing after bootstrap: {src}")

    env = path_env()
    if not args.skip_gclient:
        gclient = depot_tools_dir() / "gclient"
        if not args.dry_run and not gclient.exists():
            die(f"gclient not found at {gclient}")
        run(
            [str(gclient), "sync", "--with_branch_heads", "--with_tags", "-D"],
            cwd=chromium_root(),
            env=env,
            dry_run=args.dry_run,
        )

    apply = [
        sys.executable,
        str(overlay_root() / "scripts" / "apply_patches.py"),
    ]
    if args.dry_run:
        apply.append("--dry-run")
        if not src.exists():
            print("Dry run: Chromium src is absent, so patch application is listed only.")
            print("+", " ".join(apply))
        else:
            run(apply, dry_run=False)
    else:
        run(apply, dry_run=False)

    branding = [
        sys.executable,
        str(overlay_root() / "scripts" / "install_branding.py"),
    ]
    if args.dry_run:
        branding.append("--dry-run")
    run(branding, dry_run=False)

    run(
        [sys.executable, str(overlay_root() / "scripts" / "write_lastchange.py")],
        dry_run=args.dry_run,
    )
    print("Sync finished.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
