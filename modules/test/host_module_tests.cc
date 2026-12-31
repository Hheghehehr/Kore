// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

// Host-side tests that compile without a Chromium checkout. The Chromium
// gtest target is modules/test/module_registry_unittest.cc.

#include <iostream>
#include <string>

#include "kore/modules/essential/skeleton_module.h"
#include "kore/modules/public/module_manifest.h"
#include "kore/modules/public/module_registry.h"

namespace {

int g_failures = 0;

void Expect(bool condition, const char* message) {
  if (!condition) {
    std::cerr << "FAIL: " << message << "\n";
    ++g_failures;
  }
}

}  // namespace

int main() {
  kore::ModuleManifest bad;
  bad.id = "kore.navigation";
  bad.name = "Navigation";
  bad.version = "0.1.0";
  bad.kind = kore::ModuleKind::kEssential;
  bad.essential = true;
  bad.required = true;
  bad.disableable = true;
  bad.replaceable = false;
  std::string error;
  Expect(!kore::ValidateManifest(bad, &error),
         "required modules must not be disableable");

  std::unique_ptr<kore::ModuleRegistry> registry = kore::CreateModuleRegistry();
  Expect(kore::RegisterEssentialModules(registry.get(), &error),
         "essential modules register");
  Expect(registry->StartAll(true, &error), "safe mode starts");
  Expect(registry->Find("kore.navigation")->started(),
         "navigation starts in safe mode");
  Expect(registry->Find("kore.settings")->started(),
         "settings starts in safe mode");
  Expect(!registry->Find("kore.tabs")->started(),
         "tabs stay stopped in safe mode");
  Expect(!registry->SetEnabled("kore.navigation", false, &error),
         "navigation cannot be disabled");
  Expect(registry->SetEnabled("kore.tabs", false, &error),
         "tabs can be disabled");
  Expect(registry->SetEnabled("kore.tabs", true, &error),
         "tabs can be re-enabled");

  Expect(registry->StartAll(false, &error), "normal start");
  Expect(registry->Find("kore.tabs")->started(), "tabs start normally");
  Expect(registry->Find("kore.omnibox")->started(), "omnibox starts normally");

  if (g_failures) {
    std::cerr << g_failures << " failure(s)\n";
    return 1;
  }
  std::cout << "host module tests passed\n";
  return 0;
}
