#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Report whether this machine looks able to build Kore.

The checks follow Chromium's Linux and Mac build docs and the pinned
Chromium tag's mac_sdk.gni. They are advisory: a warning does not stop a
sync, and a pass does not prove a full Chromium build will succeed.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import host_cpu, host_os, read_pin  # noqa: E402

# From Chromium docs/linux/build_instructions.md (checked 2026-12-31).
LINUX_MIN_RAM_GB = 8
LINUX_RECOMMENDED_RAM_GB = 16
MIN_DISK_GB = 100

# From the pinned Chromium 159.0.8154.113 build/config/mac/mac_sdk.gni
# and build/config/mac/mac_sdk_overrides.gni.
MAC_DEPLOYMENT_TARGET = "13.0"
MAC_SDK_MIN = "15"
MAC_SDK_OFFICIAL = "27.0"
MAC_SDK_OFFICIAL_UNIVERSAL = "26.5"
# Apple: Xcode 26.6 is the last Universal Xcode and requires macOS 26.2+.
# Xcode 27+ is Apple silicon only.
INTEL_XCODE = "26.6"
INTEL_XCODE_MIN_MACOS = "26.2"


def gb(num_bytes: float) -> float:
    return num_bytes / (1024 ** 3)


def mem_gb() -> float | None:
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return gb(pages * page_size)
        except (ValueError, OSError):
            pass
    if host_os() == "mac":
        try:
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True)
            return gb(int(out.strip()))
        except (subprocess.CalledProcessError, FileNotFoundError, ValueError):
            return None
    return None


def disk_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return gb(usage.free)


def run(cmd: list[str]) -> str | None:
    try:
        return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def check_common(root: Path) -> list[str]:
    notes: list[str] = []
    ram = mem_gb()
    disk = disk_gb(root)
    print(f"Host: {platform.system()} {platform.machine()}")
    print(f"Python: {sys.version.split()[0]}")
    if ram is None:
        notes.append("Could not read installed RAM.")
    else:
        print(f"RAM: {ram:.1f} GiB")
        if ram < LINUX_MIN_RAM_GB:
            notes.append(
                f"RAM is below Chromium's documented minimum of {LINUX_MIN_RAM_GB} GB."
            )
        elif ram < LINUX_RECOMMENDED_RAM_GB:
            notes.append(
                f"RAM is below the {LINUX_RECOMMENDED_RAM_GB} GB Chromium highly recommends."
            )
    print(f"Free disk at {root}: {disk:.1f} GiB")
    if disk < MIN_DISK_GB:
        notes.append(
            f"Free disk is below Chromium's documented {MIN_DISK_GB} GB minimum."
        )
    for tool in ("git", "python3"):
        if shutil.which(tool) is None:
            notes.append(f"Missing required tool: {tool}")
    return notes


def check_linux() -> list[str]:
    notes: list[str] = []
    if host_cpu() != "x64":
        notes.append("Phase 1 Linux builds target x64. This host CPU is not x64.")
    print("Linux toolchain: Chromium uses its bundled clang after gclient sync.")
    print("Install build packages later with src/build/install-build-deps.sh.")
    return notes


def check_mac() -> list[str]:
    notes: list[str] = []
    cpu = host_cpu()
    print(f"Mac CPU: {cpu}")
    sw = run(["sw_vers", "-productVersion"])
    if sw:
        print(f"macOS: {sw}")
    else:
        notes.append("sw_vers failed; cannot confirm the macOS version.")

    xcode = run(["xcodebuild", "-version"])
    if xcode:
        print(xcode)
    else:
        notes.append("xcodebuild not found. Install Xcode and the macOS SDK.")

    sdk = run(["xcrun", "--show-sdk-version"])
    if sdk:
        print(f"macOS SDK: {sdk}")
        try:
            if float(sdk.split(".")[0]) < float(MAC_SDK_MIN):
                notes.append(
                    f"macOS SDK {sdk} is older than Chromium's mac_sdk_min {MAC_SDK_MIN}."
                )
        except ValueError:
            notes.append(f"Could not parse SDK version: {sdk}")
    else:
        notes.append("Could not read the macOS SDK version.")

    if cpu == "x64":
        notes.append(
            "Intel Mac build host: Xcode 27 and later are Apple silicon only. "
            f"Use Universal Xcode {INTEL_XCODE} (macOS {INTEL_XCODE_MIN_MACOS}+). "
            f"The pinned Chromium tag expects universal SDK {MAC_SDK_OFFICIAL_UNIVERSAL} "
            "for official Intel builds; developer builds need an SDK of at least "
            f"{MAC_SDK_MIN}."
        )
        if sw:
            try:
                major = int(sw.split(".")[0])
                if major < 26:
                    notes.append(
                        f"This Intel Mac is on macOS {sw}. Xcode {INTEL_XCODE} "
                        f"requires macOS {INTEL_XCODE_MIN_MACOS} or later. "
                        "A finished Kore.app can still run on macOS "
                        f"{MAC_DEPLOYMENT_TARGET}+, but this machine may be unable "
                        "to compile Chromium 159."
                    )
            except ValueError:
                pass
    elif cpu == "arm64":
        print(
            "Apple silicon host: you can build the Intel target with "
            "target_cpu=\"x64\". Official SDK for this Chromium pin is "
            f"{MAC_SDK_OFFICIAL}."
        )
    return notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Directory whose free disk space is measured.",
    )
    args = parser.parse_args()
    pin = read_pin()
    print(f"Pinned Chromium: {pin['version']} ({pin['commit']})")
    notes = check_common(Path(args.root))
    os_name = host_os()
    if os_name == "linux":
        notes.extend(check_linux())
    elif os_name == "mac":
        notes.extend(check_mac())
    else:
        notes.append(f"Unsupported host OS for Phase 1 builds: {os_name}")

    if notes:
        print("\nNotes:")
        for note in notes:
            print(f"- {note}")
        return 0
    print("\nNo host warnings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
