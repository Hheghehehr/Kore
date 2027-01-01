# Building Kore

Kore builds Chromium. The overlay repository is small; the Chromium checkout
and the compiler output are not. Read the machine requirements before you
fetch anything.

A full Chromium build is on the order of **60 CPU hours** for a clean compile
and needs **100 GB+** of disk. Do not expect a laptop to finish a clean
release build quickly.

## Shared requirements

These numbers come from Chromium's Linux build instructions, which Chromium
still publishes as the baseline for a desktop checkout:

- 8 GB RAM minimum; **more than 16 GB is highly recommended**
- **100 GB+** free disk space
- Git and Python 3.9+ (`python3`)
- Chromium's bundled clang after `gclient sync`

Kore's first-class Phase 1 targets:

| Target | Presets |
| --- | --- |
| Linux x64 | `linux-x64-debug`, `linux-x64-release` |
| macOS x64 (Intel) | `mac-x64-debug`, `mac-x64-release` |

Pinned Chromium for this tree: see `CHROMIUM_VERSION` (currently
`159.0.8154.113`).

## Fetch and build

From the overlay root:

```shell
python3 scripts/check_host.py
python3 scripts/bootstrap.py
python3 scripts/sync.py
python3 scripts/gn_gen.py --config debug
python3 scripts/build.py --config debug
```

`bootstrap.py` clones Chromium's depot_tools and runs `ensure_bootstrap`.
A clone alone is not enough: `gn` needs `python3_bin_reldir.txt`, which that
bootstrap step writes.

Useful flags:

- `bootstrap.py --no-history` shallow-clones the pinned tag
- `gn_gen.py --preset mac-x64-release`
- `build.py kore/modules:kore_modules_unittests`
- `KORE_CHROMIUM_ROOT` overrides the default `.chromium` checkout directory

`sync.py` runs `gclient sync`, applies `patches/`, and copies placeholder
branding assets into the Chromium theme directories.

Linux output is `.chromium/src/out/<preset>/chrome`.
Mac output is `.chromium/src/out/<preset>/Kore.app` once branding is applied.
Until a successful branded build exists, Chromium may still emit
`Chromium.app`; the BRANDING patch sets `PRODUCT_FULLNAME=Kore`, which is what
names the bundle.

## Linux x64

Follow Chromium's Linux docs for packages:

```shell
cd .chromium/src
./build/install-build-deps.sh
```

Then generate and build with the Linux presets. Ubuntu 22.04 is the
distribution Chromium's infrastructure uses; other distros are best-effort.

A practical Linux build machine for the first real Kore build:

- x86-64
- 32 GB RAM or more
- 150 GB+ free SSD space
- enough cores that a clean compile finishes in hours rather than days

16 GB RAM can work with swap and a component debug build, but linking
Chromium is memory-heavy.

## macOS x64 (Intel)

Kore treats an Intel Mac as a first-class Phase 1 target. The notes below
were checked on 2026-12-31 against Chromium's Mac build instructions, the
pinned tag `159.0.8154.113`, and Apple's Xcode requirements page.

### What the pinned Chromium still supports

From `build/config/mac/mac_sdk.gni` at `159.0.8154.113`:

- `mac_deployment_target = "13.0"`
- `mac_min_system_version = "13.0"`
- official Apple silicon SDK `27.0` (`26A425`)
- official universal / Intel SDK `26.5` (`25F70`)

From `build/config/mac/mac_sdk_overrides.gni`:

- `mac_sdk_min = "15"`

Chromium's Mac build instructions still say the build host may be "a Mac,
Intel or Arm", and they require Xcode, the macOS SDK, and an APFS volume.

A finished Chromium 159 / Kore build is expected to **run** on an Intel Mac
with **macOS 13 Ventura or later**. Chrome 150 was the last release for
macOS 12; Chromium 151 and later, including this pin, require macOS 13.

Chromium 159 still produces Intel (`x86_64`) Mac binaries. Intel support is
not the same thing as being able to **compile** on every Intel Mac.

### Xcode and SDK on an Intel Mac

Apple's current Xcode table:

- **Xcode 27 and later run only on Apple silicon** and need macOS 26.6+
- **Xcode 26.6** is the last Universal Xcode. It requires **macOS Tahoe 26.2
  through 26.x** and ships the **macOS 26.5 SDK**

The pinned Chromium tree already special-cases this: on an Intel host it
selects the universal toolchain (Xcode 26.6 / SDK 26.5) because Xcode 27+ is
ARM-only. `build/mac_toolchain.py` at the pinned tag says the universal
binaries come from Xcode 26.6 and that this toolchain is required on Intel
x86 Macs.

Consequences for the owner’s Intel Mac:

1. Download **Xcode 26.6 Universal** (`Xcode_26.6_Universal.xip`) from Apple.
   The Apple-silicon Xcode 27 package will not run on Intel.
2. The Mac must be able to run macOS 26.2 or later to install that Xcode.
   Apple’s Tahoe Intel list is short: MacBook Pro 16-inch 2019, MacBook Pro
   13-inch 2020 (four Thunderbolt 3 ports), iMac 27-inch 2020, and Mac Pro
   2019. An older Intel Mac that still runs Ventura, Sonoma, or Sequoia can
   **run** a Kore build and still be unable to **compile** Chromium 159.
3. Developer builds may use system Xcode (`use_system_xcode`). Official
   Chromium Mac builds expect hermetic Xcode. Kore’s release presets set
   `is_official_build = true` and `is_chrome_branded = false`.
4. Confirm the SDK:

```shell
xcodebuild -version
xcode-select -p
ls "$(xcode-select -p)/Platforms/MacOSX.platform/Developer/SDKs"
xcrun --show-sdk-version
```

Chromium’s documented minimum SDK for this pin is 15. The SDK that is
guaranteed for official Intel builds of this pin is 26.5.

### Honest laptop expectations

A laptop-class Intel Mac is a poor machine for a clean Chromium build:

- **RAM:** 16 GB is the Chromium “highly recommended” floor and is still
  tight. 32 GB is the realistic minimum for a less painful link. 8 GB is
  below Chromium’s documented minimum.
- **Disk:** plan on **150 GB+** free on an APFS SSD. The checkout, toolchain,
  and `out/` directory add up quickly. A nearly full laptop disk will fail
  mid-build.
- **Time:** a clean compile is tens of CPU hours. On a thermally limited
  Intel laptop, expect a long wall-clock build, loud fans, and throttling.
  Incremental component debug builds are the only practical edit-compile
  loop.
- **Swap / memory pressure:** close other apps. A debug component build with
  `symbol_level = 1` is the Phase 1 default for a reason.

If the Intel Mac cannot install Xcode 26.6, use one of these instead of
forcing a local compile:

- **Remote build** on a Mac that meets the Xcode/SDK requirements, then copy
  `Kore.app` back to the Intel Mac to run it (macOS 13+).
- **Apple silicon Mac** building the Intel target with
  `python3 scripts/gn_gen.py --preset mac-x64-debug`. Chromium supports
  `target_os = "mac"` and `target_cpu = "x64"` from an arm64 host.
- Do **not** plan on cross-building macOS Kore from Linux. A Mac build needs
  Apple’s SDK and Mac toolchain. This repository’s Linux VM cannot produce
  or verify a Mac binary.

### Mac commands

```shell
python3 scripts/check_host.py
python3 scripts/bootstrap.py
python3 scripts/sync.py
python3 scripts/gn_gen.py --preset mac-x64-debug
python3 scripts/build.py --preset mac-x64-debug
open .chromium/src/out/mac-x64-debug/Kore.app
```

Developer builds may show keychain and firewall prompts. Chromium documents
`--use-mock-keychain --disable-features=DialMediaRouteProvider` for local
builds.

## GitHub Actions

The public repository is https://github.com/Hheghehehr/Kore.

### Lightweight checks

`.github/workflows/check.yml` runs on every push and pull request. It lints
the overlay, runs the host module tests, dry-runs the fetch and build
scripts, and bootstraps depot_tools on Linux and on `macos-26-intel`. It
does not download Chromium and does not compile the browser.

### Full builds

`.github/workflows/build.yml` builds Linux x64 and macOS x64. It does not
run on ordinary pushes. Start it in either of these ways:

1. Open the repository on GitHub, go to **Actions**, choose **Build Kore**,
   then **Run workflow**. Pick `both`, `linux`, or `mac`.
2. Push a tag named `v*` (for example `v0.1.0`). A tag builds both targets.

From the GitHub CLI, after `gh auth login`:

```shell
gh workflow run build.yml --repo Hheghehehr/Kore -f target=both
gh run list --repo Hheghehehr/Kore --workflow=build.yml
```

Each target is a chain of up to 12 jobs. Every stage clones depot_tools if
needed, runs `ensure_bootstrap`, and checks that depot_tools' hermetic
Python can start before it frees disk or fetches Chromium. A missing
bootstrap therefore fails in minutes. A GitHub-hosted job stops at 6
hours, so each stage compiles until about 45 minutes before that limit,
saves `out/`, and the next stage resumes. When ninja finishes, the workflow
uploads:

| Target | Artifact | Contents |
| --- | --- | --- |
| Linux x64 | `kore-linux-linux-x64-ci` | `kore-linux-x64.tar.gz` |
| macOS x64 | `kore-mac-mac-x64-ci` | `Kore-mac-x64.app.zip` and `Kore-mac-x64.dmg` |

Download them from the workflow run page, under **Artifacts**. Intermediate
`out/` archives are kept for one day and are not the browser package.

The CI presets are `linux-x64-ci` and `mac-x64-ci`: release-mode, no
official/LTO build, `symbol_level = 0`. That is what fits a 4-core hosted
runner. Local debug builds still use the debug presets.

sccache is not used. The repository cache limit is 10 GB, which cannot hold
a useful Chromium object cache.

### Runner facts checked on 2027-01-01

Standard runners on this public repository are free. Specs from GitHub's
runner reference:

| Label | CPU | RAM | Disk listed by GitHub |
| --- | --- | --- | --- |
| `ubuntu-24.04` | 4 | 16 GB | 14 GB SSD |
| `macos-26-intel` | 4 | 14 GB | 14 GB SSD |
| `macos-15-intel` | 4 | 14 GB | 14 GB SSD |

GitHub documents 14 GB of SSD for these standard runners. Public Linux
runners have sometimes had more free space than that, but 14 GB is the
only guaranteed figure. The workflow deletes unused toolchains before it
fetches Chromium. A build can still fail with `No space left on device`
if the runner lands on the small disk.

`macos-26-intel` is the Intel Mac runner this workflow uses. The macOS 26
image is macOS 26.7.3, default Xcode 26.6 (17F113), and SDK macOS 26.5.
That meets Chromium 159's Intel host requirement of Universal Xcode 26.6
on macOS 26.2 or newer. The job checks `uname -m`, selects Xcode 26.6, and
fails if the SDK is older than 26.5.

`macos-15-intel` is not used. That image is macOS 15.8.3 and its newest
Xcode is 26.3 with SDK 26.2, which is below the Intel host requirement.
macOS 15 runner deprecation starts on 2027-08-02 and retirement is
2027-11-29. GitHub has said x86_64 macOS runner support ends with the
macOS 15 Intel image. After that, the fallback is to build
`target_cpu = "x64"` on an Apple silicon runner such as `macos-26`. That
cross build is supported by Chromium, but the standard Apple silicon
runner has 3 CPUs and 7 GB RAM, which is a worse fit than the Intel
runner.

The Mac runner has 14 GB RAM, under Chromium's "more than 16 GB is highly
recommended" note. The CI preset avoids an official build for that reason.
A successful Mac Actions build has not been run from this tree yet.

## What the Origin check does

`origin.ci.ts` runs the same lightweight lint, host tests, and script
dry-runs. It does not fetch Chromium and does not compile the browser.

## Lightweight checks without Chromium

```shell
python3 scripts/lint.py
python3 scripts/run_host_tests.py
python3 scripts/bootstrap.py --dry-run
python3 scripts/gn_gen.py --preset mac-x64-debug --dry-run
```
