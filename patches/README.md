# Chromium patches

Kore changes Chromium through `chromium_src` overrides and subclassing first.
This directory holds the small patch series used only when an override cannot
express the change.

Current series (`patches/series`):

| Patch | Why a patch is required |
| --- | --- |
| `build-config-BUILDCONFIG.gn.patch` | Adds `//kore/build:compiler` so `chromium_src` is on the quoted include path. |
| `build-config-chrome_build.gni.patch` | Imports `//kore/build/config/kore_build.gni`. |
| `chrome-BUILD.gn.patch` | Links `//kore` into the Linux browser binary and the Mac framework. |
| `chrome-app-theme-chromium-BRANDING.patch` | Product name, Mac bundle id, creator code. |
| `chrome-installer-linux-common-chromium-browser.info.patch` | Linux package name and `org.kore.Kore` app id. |
| `chrome-app-app-Info.plist.patch` | Sets `CrProductDirName` to `Kore` for the Mac profile folder. |
| `chrome-app-chromium_strings.grd.patch` | Primary product strings. Remaining Chromium strings are Phase 2. |

Tooling:

```shell
python3 scripts/apply_patches.py
python3 scripts/apply_patches.py --reverse
python3 scripts/create_patch.py path/relative/to/chromium/src --add-to-series
python3 scripts/update_patches.py
```

Do not set `git config apply.whitespace fix`. Trailing whitespace can be part
of a patch.

Keep patches trivial. If a change can live in `chromium_src` or in Kore code,
do that instead.
