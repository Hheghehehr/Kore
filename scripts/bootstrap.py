#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Fetch depot_tools and a Chromium checkout at the pinned tag.

This does not compile Chromium. After bootstrap, run scripts/sync.py.
"""

from __future__ import annotations

import argparse
import os
import shutil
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

DEPOT_TOOLS_URL = "https://chromium.googlesource.com/chromium/tools/depot_tools.git"


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None,
        dry_run: bool = False) -> None:
    print("+", " ".join(cmd), f"(cwd={cwd})" if cwd else "")
    if dry_run:
        return
    subprocess.check_call(cmd, cwd=cwd, env=env)


def ensure_depot_tools(dry_run: bool) -> Path:
    dest = depot_tools_dir()
    if dest.exists() and (dest / "gclient").exists():
        print(f"depot_tools already present at {dest}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "clone", "--depth", "1", DEPOT_TOOLS_URL, str(dest)], dry_run=dry_run)
    return dest


def write_gclient(root: Path, pin: dict[str, str], dry_run: bool) -> None:
    gclient = root / ".gclient"
    contents = f"""solutions = [
  {{
    "name": "src",
    "url": "{pin['url']}@{pin['commit']}",
    "managed": False,
    "custom_deps": {{}},
    "custom_vars": {{
      "checkout_pgo_profiles": False,
    }},
  }},
]
target_os = []
"""
    print(f"Write {gclient}")
    if not dry_run:
        root.mkdir(parents=True, exist_ok=True)
        gclient.write_text(contents, encoding="utf-8")


def checkout_chromium(pin: dict[str, str], dry_run: bool, no_history: bool) -> None:
    root = chromium_root()
    src = chromium_src()
    write_gclient(root, pin, dry_run)
    if src.exists() and (src / ".git").exists():
        print(f"Chromium checkout already present at {src}")
        run(["git", "fetch", "origin", f"refs/tags/{pin['version']}"], cwd=src,
            dry_run=dry_run)
        run(["git", "checkout", "--detach", pin["commit"]], cwd=src, dry_run=dry_run)
        return

    root.mkdir(parents=True, exist_ok=True)
    clone = ["git", "clone"]
    if no_history:
        clone += ["--depth", "1", "--branch", pin["version"]]
    clone += [pin["url"], str(src)]
    run(clone, dry_run=dry_run)
    if not no_history:
        run(["git", "checkout", "--detach", pin["commit"]], cwd=src, dry_run=dry_run)
    else:
        # Shallow tag clones land on the tag; still verify the commit when possible.
        if not dry_run:
            head = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=src, text=True
            ).strip()
            if head != pin["commit"]:
                die(
                    f"Checked out {head}, expected pinned commit {pin['commit']}. "
                    "Re-run without --no-history or fetch the pinned commit."
                )


def mount_overlay(dry_run: bool) -> None:
    src = chromium_src()
    link = src / "kore"
    target = overlay_root()
    print(f"Mount overlay {target} -> {link}")
    if dry_run:
        return
    if not src.exists():
        die(f"Chromium src directory missing: {src}")
    if link.is_symlink() or link.exists():
        if link.is_symlink() and link.resolve() == target:
            print("Overlay already mounted.")
            return
        if link.is_symlink():
            link.unlink()
        else:
            die(f"{link} exists and is not the Kore overlay symlink.")
    link.symlink_to(target, target_is_directory=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Shallow-clone the pinned tag. Faster, but history is incomplete.",
    )
    parser.add_argument(
        "--skip-chromium",
        action="store_true",
        help="Only fetch depot_tools.",
    )
    args = parser.parse_args()
    pin = read_pin()
    print(f"Kore overlay: {overlay_root()}")
    print(f"Pinned Chromium {pin['version']} @ {pin['commit']}")
    print(f"Chromium root: {chromium_root()}")

    if shutil.which("git") is None:
        die("git is required")

    ensure_depot_tools(args.dry_run)
    if not args.skip_chromium:
        checkout_chromium(pin, args.dry_run, args.no_history)
        mount_overlay(args.dry_run)
    print("Bootstrap finished. Next: python3 scripts/sync.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
