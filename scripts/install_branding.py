#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Copy Kore placeholder icons into the Chromium theme directories.

Text branding is handled by patches. Binary icons are copied so the patch
series does not have to carry PNG/ICNS diffs. Original Chromium files are
saved under <src>/.kore_branding_backup the first time they are replaced.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kore_paths import chromium_src, die, overlay_root  # noqa: E402

LINUX_SIZES = (16, 24, 32, 48, 64, 128, 256)


def copy_replace(src_file: Path, dest: Path, backup_root: Path, src_root: Path) -> None:
    if not src_file.exists():
        die(f"Missing branding asset: {src_file}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    rel = dest.relative_to(src_root)
    backup = backup_root / rel
    if dest.exists() and not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, backup)
    shutil.copy2(src_file, dest)
    print(f"Installed {src_file.name} -> {dest}")


def install(src: Path) -> None:
    theme = overlay_root() / "app" / "theme"
    backup = src / ".kore_branding_backup"
    linux_theme = src / "chrome" / "app" / "theme" / "chromium" / "linux"
    default_theme = src / "chrome" / "app" / "theme" / "chromium"
    mac_theme = src / "chrome" / "app" / "theme" / "chromium" / "mac"

    for size in LINUX_SIZES:
        asset = theme / "linux" / f"product_logo_{size}.png"
        # Chromium keeps some Linux sizes under theme/chromium/linux and some
        # under default_100_percent. Copy into both layouts when the dest dir
        # exists so a later Chromium move does not silently skip the asset.
        if linux_theme.exists():
            copy_replace(asset, linux_theme / f"product_logo_{size}.png", backup, src)
        default_linux = (
            src / "chrome" / "app" / "theme" / "default_100_percent" / "chromium" / "linux"
        )
        if default_linux.exists():
            copy_replace(asset, default_linux / f"product_logo_{size}.png", backup, src)
        if (default_theme / f"product_logo_{size}.png").exists() or size in (16, 32, 64, 128, 256):
            # Shared product logos used by non-Linux resources.
            dest = default_theme / f"product_logo_{size}.png"
            if dest.exists() or dest.parent.exists():
                copy_replace(asset, dest, backup, src)

    icns = theme / "mac" / "app.icns"
    if mac_theme.exists():
        copy_replace(icns, mac_theme / "app.icns", backup, src)
    print("Branding assets installed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    src = (args.src or chromium_src()).resolve()
    if args.dry_run:
        print(f"Would install branding assets into {src}")
        return 0
    if not src.exists():
        die(f"Chromium src not found: {src}")
    install(src)
    return 0


if __name__ == "__main__":
    sys.exit(main())
