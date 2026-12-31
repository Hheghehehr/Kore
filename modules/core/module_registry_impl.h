// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef KORE_MODULES_CORE_MODULE_REGISTRY_IMPL_H_
#define KORE_MODULES_CORE_MODULE_REGISTRY_IMPL_H_

#include <map>
#include <memory>
#include <string>

#include "kore/modules/public/module_registry.h"

namespace kore {

class ModuleRegistryImpl : public ModuleRegistry {
 public:
  ModuleRegistryImpl() = default;
  ~ModuleRegistryImpl() override = default;

  bool Register(std::unique_ptr<Module> module, std::string* error) override;
  Module* Find(const std::string& id) override;
  std::vector<ModuleStatus> List() const override;
  bool StartAll(bool safe_mode, std::string* error) override;
  void StopAll() override;
  bool SetEnabled(const std::string& id, bool enabled, std::string* error) override;

 private:
  struct Entry {
    std::unique_ptr<Module> module;
    bool enabled = true;
  };

  std::map<std::string, Entry> modules_;
};

}  // namespace kore

#endif  // KORE_MODULES_CORE_MODULE_REGISTRY_IMPL_H_
