#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Build Kore (the Chromium chrome target) or a named GN target."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depot_tools import check_depot_tools, depot_env, ensure_depot_tools  # noqa: E402
from kore_paths import chromium_src, default_preset, die  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", default=None)
    parser.add_argument("--config", choices=("debug", "release"), default="debug")
    parser.add_argument("--out", default=None)
    parser.add_argument(
        "targets",
        nargs="*",
        default=["chrome"],
        help="GN/Ninja targets. Default: chrome",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    preset = args.preset or default_preset(args.config)
    out = args.out or f"out/{preset}"
    src = chromium_src()
    cmd_display = ["autoninja", "-C", out, *args.targets]
    print("+", " ".join(cmd_display))
    if args.dry_run:
        return 0
    if not src.exists():
        die(f"Chromium src not found: {src}")
    ensure_depot_tools()
    check_depot_tools()
    env = depot_env()
    autoninja = shutil.which("autoninja", path=env["PATH"])
    if autoninja is None:
        die("autoninja not found. Run bootstrap/sync so depot_tools is on PATH.")
    subprocess.check_call([autoninja, "-C", out, *args.targets], cwd=src, env=env)
    return 0


if __name__ == "__main__":
    sys.exit(main())
