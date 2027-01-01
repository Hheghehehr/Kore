#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Lightweight checks that do not require a Chromium checkout or build."""

from __future__ import annotations

import ast
import json
import py_compile
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".chromium", ".depot_tools", "out", "__pycache__"}


def iter_files(suffixes: tuple[str, ...]):
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file() and path.suffix in suffixes:
            yield path


def check_python() -> list[str]:
    errors = []
    for path in iter_files((".py",)):
        try:
            py_compile.compile(str(path), doraise=True)
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (py_compile.PyCompileError, SyntaxError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return errors


def check_json() -> list[str]:
    errors = []
    for path in iter_files((".json",)):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return errors


def balanced(text: str, open_ch: str, close_ch: str) -> bool:
    depth = 0
    for ch in text:
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def check_gn() -> list[str]:
    errors = []
    for path in list(ROOT.rglob("BUILD.gn")) + list(ROOT.rglob("*.gni")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8")
        if not balanced(text, "{", "}"):
            errors.append(f"{path.relative_to(ROOT)}: unbalanced braces")
        if not balanced(text, "(", ")"):
            errors.append(f"{path.relative_to(ROOT)}: unbalanced parentheses")
        if not balanced(text, "[", "]"):
            errors.append(f"{path.relative_to(ROOT)}: unbalanced brackets")
    return errors


def check_required() -> list[str]:
    required = [
        "README.md",
        "ARCHITECTURE.md",
        "BUILDING.md",
        "CONTRIBUTING.md",
        "ROADMAP.md",
        "CHROMIUM_VERSION",
        "DEPS",
        "origin.ci.ts",
        "patches/series",
        "gn/args/linux-x64-debug.gn",
        "gn/args/linux-x64-release.gn",
        "gn/args/mac-x64-debug.gn",
        "gn/args/mac-x64-release.gn",
        "gn/args/linux-x64-ci.gn",
        "gn/args/mac-x64-ci.gn",
        ".github/workflows/check.yml",
        ".github/workflows/build.yml",
        ".github/workflows/build-stage.yml",
        "scripts/ci_github.py",
        "scripts/depot_tools.py",
        "modules/schema/module_manifest.schema.json",
        "modules/mojom/tabs.mojom",
        "modules/mojom/omnibox.mojom",
        "app/theme/mac/app.icns",
        "app/theme/linux/product_logo_128.png",
    ]
    errors = []
    for rel in required:
        if not (ROOT / rel).exists():
            errors.append(f"missing required file: {rel}")
    return errors


def check_series() -> list[str]:
    errors = []
    series = ROOT / "patches" / "series"
    if not series.exists():
        return ["missing patches/series"]
    for raw in series.read_text(encoding="utf-8").splitlines():
        name = raw.strip()
        if not name or name.startswith("#"):
            continue
        patch = ROOT / "patches" / name
        if not patch.exists():
            errors.append(f"series lists missing patch: {name}")
            continue
        text = patch.read_text(encoding="utf-8")
        if "+++ " not in text or "--- " not in text:
            errors.append(f"{name}: not a unified diff")
    return errors


def check_presets() -> list[str]:
    errors = []
    expect = {
        "gn/args/linux-x64-debug.gn": ('target_os = "linux"', 'target_cpu = "x64"'),
        "gn/args/linux-x64-release.gn": ('target_os = "linux"', 'target_cpu = "x64"'),
        "gn/args/mac-x64-debug.gn": ('target_os = "mac"', 'target_cpu = "x64"'),
        "gn/args/mac-x64-release.gn": ('target_os = "mac"', 'target_cpu = "x64"'),
        "gn/args/linux-x64-ci.gn": ('target_os = "linux"', 'target_cpu = "x64"'),
        "gn/args/mac-x64-ci.gn": ('target_os = "mac"', 'target_cpu = "x64"'),
    }
    for rel, needles in expect.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        for needle in needles:
            if needle not in text:
                errors.append(f"{rel}: missing {needle}")
    return errors


def check_mojom() -> list[str]:
    errors = []
    for path in (ROOT / "modules" / "mojom").glob("*.mojom"):
        text = path.read_text(encoding="utf-8")
        if "module kore.mojom;" not in text:
            errors.append(f"{path.name}: missing module declaration")
        if not re.search(r"\binterface\b", text):
            errors.append(f"{path.name}: missing interface")
    return errors


def main() -> int:
    errors = []
    errors += check_required()
    errors += check_python()
    errors += check_json()
    errors += check_gn()
    errors += check_series()
    errors += check_presets()
    errors += check_mojom()
    if errors:
        print("lint failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("lint passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
