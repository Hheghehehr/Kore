// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef KORE_MODULES_ESSENTIAL_SKELETON_MODULE_H_
#define KORE_MODULES_ESSENTIAL_SKELETON_MODULE_H_

#include <memory>
#include <string>
#include <vector>

#include "kore/modules/public/module.h"
#include "kore/modules/public/module_registry.h"

namespace kore {

// Shared skeleton used by Phase 1 essential modules. Later phases replace
// Start() with real Chromium feature wiring.
class SkeletonModule : public Module {
 public:
  explicit SkeletonModule(ModuleManifest manifest);
  ~SkeletonModule() override = default;

  const ModuleManifest& manifest() const override;
  bool Start() override;
  void Stop() override;
  bool started() const override;

 private:
  ModuleManifest manifest_;
  bool started_ = false;
};

ModuleManifest MakeEssentialManifest(std::string id,
                                     std::string name,
                                     bool required,
                                     bool disableable,
                                     bool replaceable,
                                     std::vector<std::string> mojo_interfaces);

std::unique_ptr<Module> CreateNavigationModule();
std::unique_ptr<Module> CreateSettingsModule();
std::unique_ptr<Module> CreateTabsModule();
std::unique_ptr<Module> CreateOmniboxModule();
std::unique_ptr<Module> CreateBookmarksModule();
std::unique_ptr<Module> CreateHistoryModule();
std::unique_ptr<Module> CreateDownloadsModule();
std::unique_ptr<Module> CreateSidebarModule();

// Registers the compiled-in essential set.
bool RegisterEssentialModules(ModuleRegistry* registry, std::string* error);

}  // namespace kore

#endif  // KORE_MODULES_ESSENTIAL_SKELETON_MODULE_H_
