#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Apply Kore's Chromium patch series.

Patches live in patches/ and are listed in patches/series. Application state
is recorded in <chromium>/src/.kore_patchinfo so a later sync can reverse or
refresh patches without guessing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import chromium_src, die, overlay_root  # noqa: E402


def patch_dir() -> Path:
    return overlay_root() / "patches"


def series() -> list[str]:
    path = patch_dir() / "series"
    names = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            names.append(line)
    return names


def patchinfo_path(src: Path) -> Path:
    return src / ".kore_patchinfo"


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_info(src: Path) -> dict:
    path = patchinfo_path(src)
    if not path.exists():
        return {"applied": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_info(src: Path, info: dict) -> None:
    patchinfo_path(src).write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")


def apply_one(src: Path, name: str, reverse: bool, dry_run: bool) -> None:
    patch = patch_dir() / name
    if not patch.exists():
        die(f"Missing patch listed in series: {name}")
    cmd = ["patch", "-p1", "--forward", "--batch", "--no-backup-if-mismatch"]
    if reverse:
        cmd.append("--reverse")
    if dry_run:
        cmd.append("--dry-run")
    print("+", " ".join(cmd), f"< {patch.name}")
    with patch.open("rb") as handle:
        subprocess.check_call(cmd, cwd=src, stdin=handle)


def reverse_applied(src: Path, dry_run: bool) -> None:
    info = load_info(src)
    for entry in reversed(info.get("applied", [])):
        name = entry["name"]
        patch = patch_dir() / name
        if not patch.exists():
            print(f"Skipping reverse of missing patch {name}")
            continue
        if file_sha(patch) != entry.get("sha256"):
            print(f"Patch {name} changed since it was applied; reversing recorded copy.")
        apply_one(src, name, reverse=True, dry_run=dry_run)
    if not dry_run:
        save_info(src, {"applied": []})


def apply_all(src: Path, dry_run: bool, force: bool) -> None:
    info = load_info(src)
    current = {entry["name"]: entry.get("sha256") for entry in info.get("applied", [])}
    wanted = series()
    if current and not force:
        unchanged = all(
            name in current and current[name] == file_sha(patch_dir() / name)
            for name in wanted
        ) and set(current) == set(wanted)
        if unchanged:
            print("Patches already applied and unchanged.")
            return
        reverse_applied(src, dry_run=dry_run)

    applied = []
    for name in wanted:
        apply_one(src, name, reverse=False, dry_run=dry_run)
        applied.append({"name": name, "sha256": file_sha(patch_dir() / name)})
    if not dry_run:
        save_info(src, {"applied": applied})
    print(f"Applied {len(applied)} patches.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    src = (args.src or chromium_src()).resolve()
    if not src.exists():
        if args.dry_run:
            print(f"Dry run: Chromium src not found at {src}; patch series:")
            for name in series():
                print(f"  {name}")
            return 0
        die(f"Chromium src not found: {src}. Run scripts/bootstrap.py first.")
    if args.reverse:
        reverse_applied(src, dry_run=args.dry_run)
    else:
        apply_all(src, dry_run=args.dry_run, force=args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
