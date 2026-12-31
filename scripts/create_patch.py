#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Create or refresh one patch from the current Chromium working tree.

Example:
  python3 scripts/create_patch.py chrome/browser/foo.cc
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import chromium_src, die, overlay_root  # noqa: E402


def patch_name(rel: str) -> str:
    return rel.replace("/", "-") + ".patch"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="Paths relative to Chromium src.")
    parser.add_argument("--src", type=Path, default=None)
    parser.add_argument(
        "--add-to-series",
        action="store_true",
        help="Append new patch names to patches/series.",
    )
    args = parser.parse_args()
    src = (args.src or chromium_src()).resolve()
    if not (src / ".git").exists():
        die(f"Not a Chromium git checkout: {src}")

    series_path = overlay_root() / "patches" / "series"
    series = series_path.read_text(encoding="utf-8").splitlines()
    known = {line.strip() for line in series if line.strip() and not line.startswith("#")}

    for rel in args.paths:
        rel = rel.lstrip("./")
        diff = subprocess.check_output(
            ["git", "-C", str(src), "diff", "--", rel], text=True
        )
        if not diff.strip():
            die(f"No uncommitted diff for {rel}")
        name = patch_name(rel)
        out = overlay_root() / "patches" / name
        out.write_text(diff, encoding="utf-8")
        print(f"Wrote {out}")
        if args.add_to_series and name not in known:
            with series_path.open("a", encoding="utf-8") as handle:
                handle.write(name + "\n")
            known.add(name)
            print(f"Added {name} to patches/series")
    return 0


if __name__ == "__main__":
    sys.exit(main())
