# Kore roadmap

Kore is a Chromium fork whose browser chrome is a module system. Linux x64
and **macOS x64 (Intel)** are first-class targets from Phase 1 onward. Intel
Mac support is not deferred to the last phase.

## Phase 1 — Setup and plain Chromium build

Scaffold the overlay, pin Chromium, fetch depot_tools, and make a plain
Chromium/`chrome` build possible on Linux x64 and macOS x64.

Deliverables: repo layout, `CHROMIUM_VERSION`, bootstrap/sync/build scripts,
`args.gn` presets for both targets, host requirement docs.

Status: this repository is the Phase 1 foundation. The first real compile
still needs a capable Linux machine or a Mac that can run the required Xcode.

## Phase 2 — Branded Kore

Turn the Chromium build into Kore on both first-class platforms:

- product name, app ids, `Kore.app`, user-data directories
- remaining strings and icons, including Mac `Assets.car` / `AppIcon`
- Linux desktop file and packaging metadata

Phase 1 already lands the branding hooks and placeholder assets so Phase 2
can finish the visible product without inventing the overlay.

## Phase 3 — Module runtime

Make the module runtime real:

- manifest loading and validation
- registry lifecycle, safe mode, disable/replace rules
- Mojo bindings for essential modules
- unit and browser tests on Linux x64 and macOS x64

## Phase 4 — Modular shell

Essential modules own the visible browser: tabs, omnibox, navigation,
bookmarks, history, downloads, settings, sidebar. Chromium features stay
behind the module interfaces.

## Phase 5 — Installable modules and SDK

Signed, sandboxed installable modules on an extended extensions system with
WebUI pages. No native downloadable modules. Publish an SDK for module
authors.

## Phase 6 — Module store, Windows, and Apple silicon

- module store
- Windows x64
- macOS Apple silicon (`arm64`) as an additional Mac target

macOS Intel remains supported; Phase 6 adds platforms, it does not introduce
Intel Mac support for the first time.
