// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// Wrap Chromium's Linux user-data directory so Kore profiles do not share
// ~/.config/chromium. The original function is compiled under a renamed
// symbol, then Kore replaces the Chromium basename.

#define GetDefaultUserDataDirectory GetDefaultUserDataDirectory_ChromiumImpl
#include <chrome/common/chrome_paths_linux.cc>
#undef GetDefaultUserDataDirectory

namespace chrome {

bool GetDefaultUserDataDirectory(base::FilePath* result) {
  if (!GetDefaultUserDataDirectory_ChromiumImpl(result) || !result) {
    return false;
  }
  // Chromium appends "chromium" plus an optional channel suffix. Replace only
  // the product directory name and keep the parent config directory.
  base::FilePath parent = result->DirName();
  std::string basename = result->BaseName().AsUTF8Unsafe();
  constexpr char kChromium[] = "chromium";
  if (basename == kChromium || basename.rfind("chromium-", 0) == 0) {
    basename.replace(0, sizeof(kChromium) - 1, "kore");
  }
  *result = parent.Append(basename);
  return true;
}

}  // namespace chrome
