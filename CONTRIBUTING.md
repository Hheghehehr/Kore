# Contributing to Kore

## Change order

Use the first approach that can express the change:

1. Code inside this overlay (`src/kore` during a build).
2. A `chromium_src` override that wraps the upstream file.
3. Subclass a Chromium class and construct the subclass from Kore code.
4. A small Chromium patch, added with `scripts/create_patch.py`.

Do not copy Chromium files into the overlay and edit the copies. Do not land
large behavioral patches when an override will do.

## Patches

```shell
# edit files in the Chromium checkout
python3 scripts/create_patch.py chrome/browser/example.cc --add-to-series
python3 scripts/apply_patches.py
python3 scripts/update_patches.py
```

Keep each patch focused. Document why a patch exists in `patches/README.md`.

## Rebase onto a new Chromium stable

1. Read Chromium’s release notes and the new tag’s `mac_sdk.gni` if you
   maintain the Mac build.
2. Update `CHROMIUM_VERSION` with the new tag and commit.
3. Check out that tag (`python3 scripts/bootstrap.py` after reversing old
   patches, or a fresh `.chromium` tree).
4. Run `python3 scripts/apply_patches.py`. If a patch fails, resolve the
   conflict in the Chromium tree and run `python3 scripts/update_patches.py`.
5. Rebuild and fix `chromium_src` overrides that no longer match upstream.
6. Re-run branding asset install. Icon paths sometimes move between Chromium
   milestones.
7. Record the rebase in the commit message: old tag, new tag, patches that
   needed conflict resolution.

A rebase should not require rewriting Kore’s module interfaces.

## Tests and checks

Without a Chromium checkout:

```shell
python3 scripts/lint.py
python3 scripts/run_host_tests.py
```

With a Chromium build:

```shell
python3 scripts/build.py kore/modules:kore_modules_unittests
```

CI is intentionally lightweight. A full browser build is a local or remote
Mac/Linux machine task, not a pull-request check.

## Style

C++ follows Chromium style. Python scripts use the standard library only.
