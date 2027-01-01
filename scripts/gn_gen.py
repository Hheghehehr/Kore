#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Generate a GN build directory from a Kore args.gn preset."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depot_tools import check_depot_tools, depot_env, ensure_depot_tools  # noqa: E402
from kore_paths import (  # noqa: E402
    chromium_src,
    default_preset,
    die,
    overlay_root,
)

PRESETS = {
    "linux-x64-debug": "gn/args/linux-x64-debug.gn",
    "linux-x64-release": "gn/args/linux-x64-release.gn",
    "mac-x64-debug": "gn/args/mac-x64-debug.gn",
    "mac-x64-release": "gn/args/mac-x64-release.gn",
    "linux-x64-ci": "gn/args/linux-x64-ci.gn",
    "mac-x64-ci": "gn/args/mac-x64-ci.gn",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=sorted(PRESETS), default=None)
    parser.add_argument("--config", choices=("debug", "release"), default="debug")
    parser.add_argument("--out", default=None, help="Build directory under Chromium src.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    preset = args.preset or default_preset(args.config)
    preset_path = overlay_root() / PRESETS[preset]
    if not preset_path.exists():
        die(f"Missing preset file: {preset_path}")
    out = args.out or f"out/{preset}"
    src = chromium_src()
    print(f"Preset: {preset}")
    print(f"Args: {preset_path}")
    print(f"Out: {src / out}")
    print(preset_path.read_text(encoding="utf-8"))

    if args.dry_run:
        return 0
    if not src.exists():
        die(f"Chromium src not found: {src}")

    ensure_depot_tools()
    check_depot_tools()

    out_dir = src / out
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(preset_path, out_dir / "args.gn")

    env = depot_env()
    gn = shutil.which("gn", path=env["PATH"]) or "gn"
    subprocess.check_call([gn, "gen", out, f"--args={preset_path.read_text()}"],
                          cwd=src, env=env)
    return 0


if __name__ == "__main__":
    sys.exit(main())
