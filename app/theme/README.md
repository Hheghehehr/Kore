# Placeholder branding assets

These files are copied into the Chromium theme directories by
`scripts/install_branding.py` after patches are applied.

- `linux/product_logo_*.png` replace Chromium's Linux product logos.
- `mac/app.icns` is the classic Mac bundle icon referenced by
  `CFBundleIconFile`.
- `mac/Info.plist.kore` documents the Info.plist keys Kore cares about.
  The live Info.plist change is the `CrProductDirName` patch.

Chromium on current macOS also ships `Assets.car` and `AppIcon.icon`.
Replacing those compiled asset catalogs is Phase 2 work; Phase 1 installs
the `.icns` hook and the PNG sources used to rebuild a catalog later.

The icons are generated placeholders (a simple "K" mark), not final art.
