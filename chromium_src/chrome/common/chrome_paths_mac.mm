// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// The Mac user-data directory is normally taken from CrProductDirName in
// Kore.app's Info.plist (patched to "Kore"). This override changes the
// unbranded fallback from "Chromium" to "Kore" if that plist key is missing.

#define GetDefaultUserDataDirectory GetDefaultUserDataDirectory_ChromiumImpl
#include <chrome/common/chrome_paths_mac.mm>
#undef GetDefaultUserDataDirectory

namespace chrome {

bool GetDefaultUserDataDirectory(base::FilePath* result) {
  if (!GetDefaultUserDataDirectory_ChromiumImpl(result) || !result) {
    return false;
  }
  base::FilePath parent = result->DirName();
  if (result->BaseName().value() == "Chromium") {
    *result = parent.Append("Kore");
  }
  return true;
}

}  // namespace chrome
