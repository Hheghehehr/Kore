# Kore architecture

## Overlay, not a vendored Chromium tree

Kore follows Brave's `brave-core` strategy:

1. Check out Chromium at the tag in `CHROMIUM_VERSION`.
2. Mount this repository at `src/kore`.
3. Prefer changes inside `src/kore`.
4. When Chromium itself must change, prefer a `chromium_src` override.
5. Patch Chromium only when an override cannot express the change.

The Chromium checkout stays otherwise unmodified. That keeps a rebase onto a
new stable tag to: bump the pin, re-apply the small patch series, and fix
overrides that no longer match upstream.

## chromium_src

`scripts/apply_patches.py` applies two build-system patches that make the
override mechanism work:

- `build/config/BUILDCONFIG.gn` adds `//kore/build:compiler` to
  `default_compiler_configs`.
- That config passes `-iquote …/kore/chromium_src`.

Quoted includes then prefer a file under `kore/chromium_src/` when one exists
at the same relative path. An override reaches the original Chromium file with
an angle-bracket include:

```cpp
#define GetDefaultUserDataDirectory GetDefaultUserDataDirectory_ChromiumImpl
#include <chrome/common/chrome_paths_linux.cc>
#undef GetDefaultUserDataDirectory
```

Do not copy a Chromium file into `chromium_src` and edit the copy. Wrap the
original so a Chromium upgrade still compiles the new upstream code.

## Module system

The whole browser is made of modules.

### Essential modules

Essential modules are compiled-in C++ modules. Each one wraps a Chromium
feature behind a stable Mojo interface. Phase 1 ships the registry, manifest
rules, and Mojo stubs for tabs and the omnibox, plus skeleton modules for the
rest of the essential set.

| Module | Required | Disableable | Replaceable |
| --- | --- | --- | --- |
| navigation | yes | no | no |
| settings | yes | no | no |
| tabs | no | yes | yes |
| omnibox | no | yes | yes |
| bookmarks | no | yes | yes |
| history | no | yes | yes |
| downloads | no | yes | yes |
| sidebar | no | yes | yes |

Navigation and settings can never be disabled. A safe-mode launch
(`--kore-safe-mode`, registry `StartAll(safe_mode=true)`) starts only required
modules.

Manifest rules live in `modules/schema/module_manifest.schema.json` and
`ValidateManifest()`.

### Installable modules

Installable modules are signed, sandboxed packages built on an extended
Chromium extensions system with WebUI pages. There are no native downloadable
modules. Phase 1 only reserves this boundary; the runtime, SDK, and store come
later.

### Mojo

Essential modules talk through Mojo so the browser shell and later installable
modules share one interface style:

- `kore.mojom.TabsModule`
- `kore.mojom.OmniboxModule`
- `kore.mojom.ModuleRuntime`

Phase 1 defines the interfaces and generates GN mojom targets. Binding those
interfaces to Chromium's tab strip and location bar is Phase 3/4 work.

## Branding

Kore is the product name. Phase 1 sets:

- Linux app id `org.kore.Kore`
- Mac bundle id `org.kore.Kore`
- Mac app bundle `Kore.app`
- Linux user data `~/.config/kore`
- Mac user data `~/Library/Application Support/Kore`
- Placeholder icons and primary product strings

`is_chrome_branded` stays false. Kore branding comes from the overlay, not
from Google Chrome's internal assets.

## Platforms

Phase 1 treats Linux x64 and macOS x64 as first-class build targets. Apple
silicon is not a Phase 1 deliverable, but an Apple silicon Mac can still
compile the Intel target with `target_cpu = "x64"`. Windows and macOS Apple
silicon packaging are later roadmap items.
