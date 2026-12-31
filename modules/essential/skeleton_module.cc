// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "kore/modules/essential/skeleton_module.h"

#include <utility>

namespace kore {

SkeletonModule::SkeletonModule(ModuleManifest manifest)
    : manifest_(std::move(manifest)) {}

const ModuleManifest& SkeletonModule::manifest() const {
  return manifest_;
}

bool SkeletonModule::Start() {
  started_ = true;
  return true;
}

void SkeletonModule::Stop() {
  started_ = false;
}

bool SkeletonModule::started() const {
  return started_;
}

ModuleManifest MakeEssentialManifest(std::string id,
                                     std::string name,
                                     bool required,
                                     bool disableable,
                                     bool replaceable,
                                     std::vector<std::string> mojo_interfaces) {
  ModuleManifest manifest;
  manifest.id = std::move(id);
  manifest.name = std::move(name);
  manifest.version = "0.1.0";
  manifest.kind = ModuleKind::kEssential;
  manifest.essential = true;
  manifest.required = required;
  manifest.disableable = disableable;
  manifest.replaceable = replaceable;
  manifest.mojo_interfaces = std::move(mojo_interfaces);
  return manifest;
}

std::unique_ptr<Module> CreateNavigationModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.navigation", "Navigation", true, false, false,
      {"kore.mojom.NavigationModule"}));
}

std::unique_ptr<Module> CreateSettingsModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.settings", "Settings", true, false, false,
      {"kore.mojom.SettingsModule"}));
}

std::unique_ptr<Module> CreateTabsModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.tabs", "Tabs", false, true, true, {"kore.mojom.TabsModule"}));
}

std::unique_ptr<Module> CreateOmniboxModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.omnibox", "Omnibox", false, true, true,
      {"kore.mojom.OmniboxModule"}));
}

std::unique_ptr<Module> CreateBookmarksModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.bookmarks", "Bookmarks", false, true, true,
      {"kore.mojom.BookmarksModule"}));
}

std::unique_ptr<Module> CreateHistoryModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.history", "History", false, true, true,
      {"kore.mojom.HistoryModule"}));
}

std::unique_ptr<Module> CreateDownloadsModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.downloads", "Downloads", false, true, true,
      {"kore.mojom.DownloadsModule"}));
}

std::unique_ptr<Module> CreateSidebarModule() {
  return std::make_unique<SkeletonModule>(MakeEssentialManifest(
      "kore.sidebar", "Sidebar", false, true, true,
      {"kore.mojom.SidebarModule"}));
}

bool RegisterEssentialModules(ModuleRegistry* registry, std::string* error) {
  if (!registry) {
    if (error) {
      *error = "registry is null";
    }
    return false;
  }
  std::unique_ptr<Module> modules[] = {
      CreateNavigationModule(), CreateSettingsModule(), CreateTabsModule(),
      CreateOmniboxModule(),    CreateBookmarksModule(), CreateHistoryModule(),
      CreateDownloadsModule(),  CreateSidebarModule(),
  };
  for (auto& module : modules) {
    if (!registry->Register(std::move(module), error)) {
      return false;
    }
  }
  return true;
}

}  // namespace kore
