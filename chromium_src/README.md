# chromium_src overrides

Files in this directory mirror Chromium paths. The Kore compiler config adds
`//kore/chromium_src` to the quoted include path, so:

- `#include "chrome/common/chrome_paths_linux.cc"` is not how overrides work.
- Compiling `chrome/common/chrome_paths_linux.cc` uses
  `kore/chromium_src/chrome/common/chrome_paths_linux.cc` when that file exists.
- An override includes the original Chromium file with angle brackets:
  `#include <chrome/common/chrome_paths_linux.cc>`.

Prefer this mechanism over patches. Do not copy an entire Chromium file here
and then edit the copy; wrap the original instead.

Current overrides:

- `chrome/common/chrome_paths_linux.cc` — user-data directory `~/.config/kore`
- `chrome/common/chrome_paths_mac.mm` — fallback Application Support folder `Kore`
