# Kore

Kore is a Chromium fork. The browser is assembled from modules: essential
modules are the browser itself (tabs, omnibox, navigation, bookmarks, history,
downloads, settings, sidebar), and additional modules can extend it.

This repository is the Kore overlay, in the same role `brave-core` plays for
Brave. It is meant to be mounted at `src/kore` inside an unmodified Chromium
checkout. Upstream behavior changes through `chromium_src` overrides and
subclassing. Patches are a last resort and stay small so rebases onto new
Chromium stable releases remain cheap.

Phase 1 is the foundation: fetch and build scripts, the override and patch
machinery, branding, and a skeletal module runtime. First-class targets are
**Linux x64** and **macOS x64 (Intel)**.

## Quick start

Read [BUILDING.md](BUILDING.md) before fetching Chromium. A full build needs
far more RAM, disk, and time than this overlay repository.

```shell
python3 scripts/check_host.py
python3 scripts/bootstrap.py
python3 scripts/sync.py
python3 scripts/gn_gen.py --config debug
python3 scripts/build.py --config debug
```

On an Intel Mac the default presets are `mac-x64-debug` and `mac-x64-release`.
On Linux x64 they are `linux-x64-debug` and `linux-x64-release`.

## Layout

```
CHROMIUM_VERSION     pinned Chromium tag and commit
DEPS                 gclient hooks for the overlay
chromium_src/        compile-time overrides of Chromium files
patches/             last-resort Chromium patch series
modules/             module runtime, manifests, Mojo stubs
app/                 branding constants and placeholder assets
gn/args/             Linux x64 and macOS x64 debug/release presets
scripts/             fetch, sync, patch, gn, build, lint
```

During a build the Chromium tree lives in `.chromium/` (gitignored) and this
repository is symlinked to `.chromium/src/kore`.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — overlay strategy and module system
- [BUILDING.md](BUILDING.md) — machine requirements, local builds, and GitHub Actions
- [CONTRIBUTING.md](CONTRIBUTING.md) — change rules and Chromium rebases
- [ROADMAP.md](ROADMAP.md) — six phases

## License

Kore overlay code is BSD-3-Clause. Chromium remains under its upstream license.
