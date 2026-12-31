#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Refresh existing patch files from the Chromium working tree.

This rewrites each patch listed in patches/series from `git diff` of the
patched path. It does not invent patches for new files; use create_patch.py
for those. Removed Chromium edits are not deleted automatically.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import chromium_src, die, overlay_root  # noqa: E402


def path_from_patch(patch: Path) -> str:
    for line in patch.read_text(encoding="utf-8").splitlines():
        if line.startswith("+++ "):
            rel = line[4:].strip()
            if rel.startswith("b/"):
                rel = rel[2:]
            return rel
    die(f"Could not find patched path in {patch}")
    raise AssertionError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=None)
    args = parser.parse_args()
    src = (args.src or chromium_src()).resolve()
    if not (src / ".git").exists():
        die(f"Not a Chromium git checkout: {src}")

    series = overlay_root() / "patches" / "series"
    for raw in series.read_text(encoding="utf-8").splitlines():
        name = raw.strip()
        if not name or name.startswith("#"):
            continue
        patch = overlay_root() / "patches" / name
        rel = path_from_patch(patch)
        diff = subprocess.check_output(
            ["git", "-C", str(src), "diff", "--", rel], text=True
        )
        if not diff.strip():
            print(f"WARNING: no diff for {rel}; leaving {name} unchanged")
            continue
        patch.write_text(diff, encoding="utf-8")
        print(f"Updated {name} from {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
