#!/usr/bin/env python3
# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""GitHub Actions helpers for the chained Chromium build.

Subcommands:
  free-disk   delete unused runner toolchains and print free space
  bootstrap-depot-tools
              clone depot_tools, run ensure_bootstrap, and fail if gn cannot start
  prepare     fetch the pinned Chromium tarball, sync deps, apply Kore patches
  build       run ninja until the target finishes or the job budget expires
  pack        archive out/<preset> for the next job, split under the artifact limit
  unpack      restore that archive
  package     produce the Linux tarball or Mac zip/dmg
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depot_tools import (  # noqa: E402
    check_depot_tools,
    depot_env,
    ensure_depot_tools,
)
from kore_paths import (  # noqa: E402
    chromium_root,
    chromium_src,
    die,
    overlay_root,
    read_pin,
)

TARBALL_URL = (
    "https://commondatastorage.googleapis.com/chromium-browser-official/"
    "chromium-{version}.tar.xz"
)
# Leave time to pack and upload before GitHub's 6 hour job limit.
JOB_LIMIT_SEC = 6 * 60 * 60
PACK_RESERVE_SEC = 45 * 60
MIN_FREE_GB_WARN = 40
# GitHub's documented single-artifact ceiling is 10 GB. Leave margin for the
# zip wrapper upload-artifact adds around the split parts.
PART_BYTES = 8 * 1024 ** 3
ARTIFACT_LIMIT_BYTES = int(9.5 * 1024 ** 3)


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.check_call(cmd, cwd=cwd, env=env)


def free_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / (1024 ** 3)


def print_disk(label: str) -> None:
    usage = shutil.disk_usage(overlay_root())
    print(
        f"{label}: free {usage.free / (1024 ** 3):.1f} GiB / "
        f"total {usage.total / (1024 ** 3):.1f} GiB",
        flush=True,
    )


def rm_rf(path: str) -> None:
    target = Path(path)
    if target.exists():
        print(f"Removing {target}", flush=True)
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target, ignore_errors=True)
        else:
            target.unlink(missing_ok=True)


def free_disk() -> None:
    print_disk("before cleanup")
    system = platform.system()
    if system == "Linux":
        for path in (
            "/usr/local/lib/android",
            "/usr/share/dotnet",
            "/usr/share/swift",
            "/usr/local/.ghcup",
            "/opt/ghc",
            "/usr/share/miniconda",
            "/usr/local/julia*",
            "/opt/hostedtoolcache",
        ):
            if "*" in path:
                for match in Path("/").glob(path.lstrip("/")):
                    rm_rf(str(match))
            else:
                rm_rf(path)
        subprocess.call(["sudo", "docker", "image", "prune", "--all", "--force"])
    elif system == "Darwin":
        keep = "/Applications/Xcode_26.6.app"
        apps = Path("/Applications")
        if apps.exists():
            for xcode in apps.glob("Xcode*.app"):
                if str(xcode) != keep:
                    rm_rf(str(xcode))
        for path in (
            "/Users/runner/Library/Android",
            "/usr/local/share/dotnet",
            "/Users/runner/hostedtoolcache",
            "/Library/Developer/CoreSimulator",
            str(Path.home() / "Library/Developer/CoreSimulator"),
        ):
            rm_rf(path)
        subprocess.call(["sudo", "mdutil", "-a", "-i", "off"])
        if Path(keep).exists():
            subprocess.call(["sudo", "xcode-select", "-s", keep])
    print_disk("after cleanup")
    if free_gb(overlay_root()) < MIN_FREE_GB_WARN:
        print(
            f"WARNING: free disk is under {MIN_FREE_GB_WARN} GiB. "
            "GitHub only guarantees 14 GB on standard runners. "
            "A Chromium build may fail with 'No space left on device'.",
            flush=True,
        )


def bootstrap_depot_tools_cmd() -> None:
    ensure_depot_tools()
    check_depot_tools()


def download(url: str, dest: Path) -> None:
    print(f"Downloading {url}", flush=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, dest)


def fetch_tarball(pin: dict[str, str]) -> None:
    src = chromium_src()
    if (src / "chrome").exists():
        print(f"Chromium source already present at {src}")
        return
    root = chromium_root()
    root.mkdir(parents=True, exist_ok=True)
    archive = root / f"chromium-{pin['version']}.tar.xz"
    url = TARBALL_URL.format(version=pin["version"])
    download(url, archive)
    print(f"Extracting {archive}", flush=True)
    with tarfile.open(archive, "r:xz") as tar:
        _extract(tar, root)
    extracted = root / f"chromium-{pin['version']}"
    if not extracted.exists():
        die(f"Tarball did not contain {extracted.name}")
    extracted.rename(src)
    archive.unlink(missing_ok=True)


def write_gclient(pin: dict[str, str]) -> None:
    root = chromium_root()
    (root / ".gclient").write_text(
        f"""solutions = [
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
""",
        encoding="utf-8",
    )


def mount_overlay() -> None:
    link = chromium_src() / "kore"
    target = overlay_root()
    if link.is_symlink() and link.resolve() == target:
        return
    if link.exists() or link.is_symlink():
        link.unlink()
    link.symlink_to(target, target_is_directory=True)


def prepare(preset: str) -> None:
    pin = read_pin()
    ensure_depot_tools()
    check_depot_tools()
    fetch_tarball(pin)
    write_gclient(pin)
    mount_overlay()
    env = depot_env()
    run(["gclient", "sync", "--no-history", "-D", "--nohooks"],
        cwd=chromium_root(), env=env)
    if platform.system() == "Linux":
        run([
            "sudo",
            str(chromium_src() / "build" / "install-build-deps.sh"),
            "--no-prompt",
            "--no-chromeos-fonts",
        ])
    run(["gclient", "runhooks"], cwd=chromium_root(), env=env)
    run([sys.executable, str(overlay_root() / "scripts" / "apply_patches.py")])
    run([sys.executable, str(overlay_root() / "scripts" / "install_branding.py")])
    out = chromium_src() / "out" / preset
    out.mkdir(parents=True, exist_ok=True)
    args = overlay_root() / "gn" / "args" / f"{preset}.gn"
    if not args.exists():
        die(f"Missing GN preset {args}")
    shutil.copyfile(args, out / "args.gn")
    run(["gn", "gen", f"out/{preset}"], cwd=chromium_src(), env=env)
    print_disk("after prepare")


def gen(preset: str) -> None:
    ensure_depot_tools()
    check_depot_tools()
    mount_overlay()
    out = chromium_src() / "out" / preset
    out.mkdir(parents=True, exist_ok=True)
    args = overlay_root() / "gn" / "args" / f"{preset}.gn"
    if not args.exists():
        die(f"Missing GN preset {args}")
    shutil.copyfile(args, out / "args.gn")
    run(["gn", "gen", f"out/{preset}"], cwd=chromium_src(), env=depot_env())


def build(preset: str, started: float) -> str:
    src = chromium_src()
    ensure_depot_tools()
    check_depot_tools()
    env = depot_env()
    elapsed = time.time() - started
    remaining = int(JOB_LIMIT_SEC - PACK_RESERVE_SEC - elapsed)
    if remaining < 10 * 60:
        print("Not enough time left in this job to compile; saving state.")
        return "running"
    ninja = shutil.which("autoninja", path=env["PATH"]) or shutil.which(
        "ninja", path=env["PATH"]
    )
    if ninja is None:
        die("ninja/autoninja not found")
    cmd = [ninja, "-C", f"out/{preset}", "chrome"]
    print(f"+ timeout {remaining}s {' '.join(cmd)}", flush=True)
    proc = subprocess.Popen(cmd, cwd=src, env=env, start_new_session=True)
    try:
        rc = proc.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=120)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        print("Ninja hit the job time budget; the next job will resume.")
        return "running"
    if rc != 0:
        die(f"Build failed with exit code {rc}", rc)
    print("Build finished.")
    return "finished"


def _extract(tar: tarfile.TarFile, dest: Path) -> None:
    try:
        tar.extractall(dest, filter="data")
    except TypeError:
        tar.extractall(dest)


def pack(preset: str, dest_dir: Path) -> None:
    """Archive only the GN output directory.

    Each chained job re-fetches the Chromium tarball and re-runs gclient.
    Uploading the whole checkout would exceed GitHub's 10 GB artifact limit.
    """
    out = chromium_src() / "out" / preset
    if not out.exists():
        die(f"Nothing to pack: {out} is missing")
    if dest_dir.exists():
        shutil.rmtree(dest_dir)
    dest_dir.mkdir(parents=True)
    archive = dest_dir / "out.tar.gz"
    print(f"Packing {out} -> {archive}", flush=True)
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(out, arcname=preset)
    size = archive.stat().st_size
    print(f"Compressed out/ size: {size / (1024 ** 3):.2f} GiB", flush=True)
    if size <= PART_BYTES:
        return
    # Split so each uploaded file stays under the artifact ceiling. The
    # workflow uploads the directory as one artifact; the sum must also fit.
    if size > ARTIFACT_LIMIT_BYTES * 4:
        die(
            f"Compressed build state is {size / (1024 ** 3):.2f} GiB. "
            "Even split across artifacts this is too large to chain."
        )
    with archive.open("rb") as src:
        index = 0
        while True:
            chunk = src.read(PART_BYTES)
            if not chunk:
                break
            part = dest_dir / f"out.tar.gz.part{index:02d}"
            part.write_bytes(chunk)
            index += 1
    archive.unlink()
    print(f"Split archive into {index} parts", flush=True)


def unpack(preset: str, src_dir: Path) -> None:
    archive = src_dir / "out.tar.gz"
    parts = sorted(src_dir.glob("out.tar.gz.part*"))
    if parts:
        archive = src_dir / "out.tar.gz"
        with archive.open("wb") as dest:
            for part in parts:
                dest.write(part.read_bytes())
    if not archive.exists():
        die(f"No build-state archive in {src_dir}")
    out_parent = chromium_src() / "out"
    out_parent.mkdir(parents=True, exist_ok=True)
    target = out_parent / preset
    if target.exists():
        shutil.rmtree(target)
    print(f"Unpacking {archive} into {out_parent}", flush=True)
    with tarfile.open(archive, "r:gz") as tar:
        _extract(tar, out_parent)
    if not target.exists():
        die(f"Archive did not restore {target}")
    print_disk("after unpack")


def package(preset: str, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    out = chromium_src() / "out" / preset
    system = platform.system()
    if system == "Linux":
        stage = dest / "kore-linux-x64"
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir()
        names = [
            "chrome",
            "chrome_crashpad_handler",
            "chrome_sandbox",
            "icudtl.dat",
            "resources.pak",
            "chrome_100_percent.pak",
            "chrome_200_percent.pak",
            "v8_context_snapshot.bin",
            "snapshot_blob.bin",
            "libEGL.so",
            "libGLESv2.so",
            "libvk_swiftshader.so",
            "vk_swiftshader_icd.json",
            "libvulkan.so.1",
        ]
        for name in names:
            src = out / name
            if src.exists():
                shutil.copy2(src, stage / name)
        locales = out / "locales"
        if locales.exists():
            shutil.copytree(locales, stage / "locales")
        if not (stage / "chrome").exists():
            die(f"chrome binary missing in {out}")
        tarball = dest / "kore-linux-x64.tar.gz"
        run(["tar", "-C", str(dest), "-czf", str(tarball), "kore-linux-x64"])
        print(f"Wrote {tarball}")
        return

    app = None
    for candidate in (out / "Kore.app", out / "Chromium.app"):
        if candidate.exists():
            app = candidate
            break
    if app is None:
        die(f"No .app bundle found in {out}")
    zip_path = dest / "Kore-mac-x64.app.zip"
    run(["ditto", "-c", "-k", "--keepParent", str(app), str(zip_path)])
    dmg_path = dest / "Kore-mac-x64.dmg"
    run([
        "hdiutil", "create", "-volname", "Kore", "-srcfolder", str(app),
        "-ov", "-format", "UDZO", str(dmg_path),
    ])
    print(f"Wrote {zip_path} and {dmg_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("free-disk")
    sub.add_parser("bootstrap-depot-tools")
    prep = sub.add_parser("prepare")
    prep.add_argument("--preset", required=True)
    gen_p = sub.add_parser("gen")
    gen_p.add_argument("--preset", required=True)
    bld = sub.add_parser("build")
    bld.add_argument("--preset", required=True)
    bld.add_argument("--started", type=float, required=True)
    bld.add_argument("--status-file", type=Path, required=True)
    pk = sub.add_parser("pack")
    pk.add_argument("--preset", required=True)
    pk.add_argument("--dest", type=Path, required=True)
    up = sub.add_parser("unpack")
    up.add_argument("--preset", required=True)
    up.add_argument("--src", type=Path, required=True)
    pkg = sub.add_parser("package")
    pkg.add_argument("--preset", required=True)
    pkg.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args()

    if args.cmd == "free-disk":
        free_disk()
    elif args.cmd == "bootstrap-depot-tools":
        bootstrap_depot_tools_cmd()
    elif args.cmd == "prepare":
        prepare(args.preset)
    elif args.cmd == "gen":
        gen(args.preset)
    elif args.cmd == "build":
        status = build(args.preset, args.started)
        args.status_file.write_text(status + "\n", encoding="utf-8")
        print(f"status={status}")
    elif args.cmd == "pack":
        pack(args.preset, args.dest)
    elif args.cmd == "unpack":
        unpack(args.preset, args.src)
    elif args.cmd == "package":
        package(args.preset, args.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
