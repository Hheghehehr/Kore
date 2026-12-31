// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "kore/modules/essential/skeleton_module.h"
#include "kore/modules/public/module_manifest.h"
#include "kore/modules/public/module_registry.h"

#include "testing/gtest/include/gtest/gtest.h"

namespace kore {
namespace {

TEST(ModuleManifestTest, RejectsDisableableRequiredModule) {
  ModuleManifest manifest;
  manifest.id = "kore.navigation";
  manifest.name = "Navigation";
  manifest.version = "0.1.0";
  manifest.kind = ModuleKind::kEssential;
  manifest.essential = true;
  manifest.required = true;
  manifest.disableable = true;
  manifest.replaceable = false;
  std::string error;
  EXPECT_FALSE(ValidateManifest(manifest, &error));
}

TEST(ModuleRegistryTest, SafeModeStartsOnlyRequiredModules) {
  std::unique_ptr<ModuleRegistry> registry = CreateModuleRegistry();
  std::string error;
  ASSERT_TRUE(RegisterEssentialModules(registry.get(), &error)) << error;
  ASSERT_TRUE(registry->StartAll(true, &error)) << error;

  EXPECT_TRUE(registry->Find("kore.navigation")->started());
  EXPECT_TRUE(registry->Find("kore.settings")->started());
  EXPECT_FALSE(registry->Find("kore.tabs")->started());
  EXPECT_FALSE(registry->Find("kore.omnibox")->started());
}

TEST(ModuleRegistryTest, CannotDisableNavigationOrSettings) {
  std::unique_ptr<ModuleRegistry> registry = CreateModuleRegistry();
  std::string error;
  ASSERT_TRUE(RegisterEssentialModules(registry.get(), &error)) << error;
  EXPECT_FALSE(registry->SetEnabled("kore.navigation", false, &error));
  EXPECT_FALSE(registry->SetEnabled("kore.settings", false, &error));
  EXPECT_TRUE(registry->SetEnabled("kore.tabs", false, &error));
}

TEST(ModuleRegistryTest, NormalStartEnablesEssentialModules) {
  std::unique_ptr<ModuleRegistry> registry = CreateModuleRegistry();
  std::string error;
  ASSERT_TRUE(RegisterEssentialModules(registry.get(), &error)) << error;
  ASSERT_TRUE(registry->StartAll(false, &error)) << error;
  EXPECT_TRUE(registry->Find("kore.tabs")->started());
  EXPECT_TRUE(registry->Find("kore.omnibox")->started());
}

}  // namespace
}  // namespace kore
