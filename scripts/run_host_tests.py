#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Compile and run the Chromium-independent module tests."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCES = [
    ROOT / "modules" / "public" / "module_manifest.cc",
    ROOT / "modules" / "core" / "module_registry_impl.cc",
    ROOT / "modules" / "essential" / "skeleton_module.cc",
    ROOT / "modules" / "test" / "host_module_tests.cc",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    # Prefer g++: some Linux images ship clang++ without C++ standard headers.
    compiler = shutil.which("g++") or shutil.which("clang++")
    if compiler is None:
        print("No C++ compiler found", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Chromium includes these headers as "kore/...", because the overlay is
        # mounted at src/kore. Mirror that layout for the host compile.
        (tmp_path / "kore").symlink_to(ROOT, target_is_directory=True)
        binary = tmp_path / "kore_host_module_tests"
        cmd = [
            compiler,
            "-std=c++20",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-I",
            str(tmp_path),
            "-o",
            str(binary),
            *[str(path) for path in SOURCES],
        ]
        print("+", " ".join(cmd))
        if args.dry_run:
            return 0
        subprocess.check_call(cmd)
        subprocess.check_call([str(binary)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
