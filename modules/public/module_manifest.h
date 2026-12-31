// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef KORE_MODULES_PUBLIC_MODULE_MANIFEST_H_
#define KORE_MODULES_PUBLIC_MODULE_MANIFEST_H_

#include <string>
#include <vector>

namespace kore {

// Matches modules/schema/module_manifest.schema.json.
enum class ModuleKind {
  kEssential,
  kInstallable,
};

struct ModuleManifest {
  std::string id;
  std::string name;
  std::string version;
  ModuleKind kind = ModuleKind::kEssential;

  // Essential modules that make up the browser. Installable modules are never
  // required to launch.
  bool essential = true;

  // Navigation and settings set this false. Safe mode keeps only required
  // modules.
  bool required = false;

  bool disableable = true;
  bool replaceable = true;

  // Mojo interface names this module provides, e.g. "kore.mojom.TabsModule".
  std::vector<std::string> mojo_interfaces;
};

// Returns false and writes |error| when the manifest violates Kore rules.
bool ValidateManifest(const ModuleManifest& manifest, std::string* error);

}  // namespace kore

#endif  // KORE_MODULES_PUBLIC_MODULE_MANIFEST_H_
