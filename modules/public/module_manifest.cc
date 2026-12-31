// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "kore/modules/public/module_manifest.h"

namespace kore {

bool ValidateManifest(const ModuleManifest& manifest, std::string* error) {
  auto fail = [&](const std::string& message) {
    if (error) {
      *error = message;
    }
    return false;
  };

  if (manifest.id.empty()) {
    return fail("module id is required");
  }
  if (manifest.name.empty()) {
    return fail("module name is required");
  }
  if (manifest.version.empty()) {
    return fail("module version is required");
  }
  if (manifest.kind == ModuleKind::kInstallable && manifest.essential) {
    return fail("installable modules cannot be essential");
  }
  if (manifest.kind == ModuleKind::kInstallable && manifest.required) {
    return fail("installable modules cannot be required");
  }
  if (manifest.required && manifest.disableable) {
    return fail("required modules cannot be disableable");
  }
  if (manifest.required && manifest.replaceable) {
    return fail("required modules cannot be replaceable");
  }
  if (manifest.required && !manifest.essential) {
    return fail("required modules must be essential");
  }
  if (error) {
    error->clear();
  }
  return true;
}

}  // namespace kore
