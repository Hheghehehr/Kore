// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef KORE_MODULES_PUBLIC_MODULE_REGISTRY_H_
#define KORE_MODULES_PUBLIC_MODULE_REGISTRY_H_

#include <memory>
#include <string>
#include <vector>

#include "kore/modules/public/module.h"

namespace kore {

struct ModuleStatus {
  std::string id;
  bool enabled = false;
  bool started = false;
  bool required = false;
};

// Process-wide registry for essential modules. Installable modules join this
// registry in a later phase through the extended extensions system.
class ModuleRegistry {
 public:
  virtual ~ModuleRegistry() = default;

  virtual bool Register(std::unique_ptr<Module> module, std::string* error) = 0;
  virtual Module* Find(const std::string& id) = 0;
  virtual std::vector<ModuleStatus> List() const = 0;

  // Starts required modules always. In safe mode, disableable modules stay
  // stopped even if they are essential.
  virtual bool StartAll(bool safe_mode, std::string* error) = 0;
  virtual void StopAll() = 0;

  virtual bool SetEnabled(const std::string& id, bool enabled, std::string* error) = 0;
};

std::unique_ptr<ModuleRegistry> CreateModuleRegistry();

}  // namespace kore

#endif  // KORE_MODULES_PUBLIC_MODULE_REGISTRY_H_
