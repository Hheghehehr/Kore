# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Shared paths and Chromium pin loading for Kore scripts."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path


def overlay_root() -> Path:
    return Path(__file__).resolve().parent.parent


def read_pin() -> dict[str, str]:
    pin: dict[str, str] = {}
    path = overlay_root() / "CHROMIUM_VERSION"
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        pin[key.strip()] = value.strip()
    required = ("version", "commit", "url")
    missing = [key for key in required if key not in pin]
    if missing:
        raise SystemExit(f"CHROMIUM_VERSION missing keys: {', '.join(missing)}")
    return pin


def chromium_root() -> Path:
    env = os.environ.get("KORE_CHROMIUM_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return (overlay_root() / ".chromium").resolve()


def depot_tools_dir() -> Path:
    env = os.environ.get("KORE_DEPOT_TOOLS")
    if env:
        return Path(env).expanduser().resolve()
    return (overlay_root() / ".depot_tools").resolve()


def chromium_src() -> Path:
    return chromium_root() / "src"


def host_os() -> str:
    system = platform.system()
    if system == "Linux":
        return "linux"
    if system == "Darwin":
        return "mac"
    return system.lower()


def host_cpu() -> str:
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        return "x64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    return machine


def default_preset(config: str) -> str:
    os_name = host_os()
    cpu = host_cpu()
    if os_name == "linux" and cpu == "x64":
        return f"linux-x64-{config}"
    if os_name == "mac" and cpu == "x64":
        return f"mac-x64-{config}"
    if os_name == "mac" and cpu == "arm64":
        # Apple silicon can still produce the Intel Mac target.
        return f"mac-x64-{config}"
    raise SystemExit(
        f"No default preset for host {os_name}/{cpu}. "
        "Pass --preset explicitly (linux-x64-* or mac-x64-*)."
    )


def die(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)
