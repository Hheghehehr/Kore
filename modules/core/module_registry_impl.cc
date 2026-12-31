// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "kore/modules/core/module_registry_impl.h"

#include "kore/modules/public/module_manifest.h"

namespace kore {

bool ModuleRegistryImpl::Register(std::unique_ptr<Module> module,
                                  std::string* error) {
  if (!module) {
    if (error) {
      *error = "module is null";
    }
    return false;
  }
  const ModuleManifest& manifest = module->manifest();
  if (!ValidateManifest(manifest, error)) {
    return false;
  }
  if (modules_.count(manifest.id) != 0) {
    if (error) {
      *error = "module already registered: " + manifest.id;
    }
    return false;
  }
  Entry entry;
  entry.module = std::move(module);
  entry.enabled = true;
  modules_.emplace(manifest.id, std::move(entry));
  if (error) {
    error->clear();
  }
  return true;
}

Module* ModuleRegistryImpl::Find(const std::string& id) {
  auto it = modules_.find(id);
  if (it == modules_.end()) {
    return nullptr;
  }
  return it->second.module.get();
}

std::vector<ModuleStatus> ModuleRegistryImpl::List() const {
  std::vector<ModuleStatus> out;
  out.reserve(modules_.size());
  for (const auto& pair : modules_) {
    ModuleStatus status;
    status.id = pair.first;
    status.enabled = pair.second.enabled;
    status.started = pair.second.module->started();
    status.required = pair.second.module->manifest().required;
    out.push_back(status);
  }
  return out;
}

bool ModuleRegistryImpl::StartAll(bool safe_mode, std::string* error) {
  for (auto& pair : modules_) {
    Entry& entry = pair.second;
    const ModuleManifest& manifest = entry.module->manifest();
    const bool should_start =
        manifest.required || (!safe_mode && entry.enabled);
    if (!should_start) {
      continue;
    }
    if (!entry.module->Start()) {
      if (error) {
        *error = "failed to start module: " + manifest.id;
      }
      return false;
    }
  }
  if (error) {
    error->clear();
  }
  return true;
}

void ModuleRegistryImpl::StopAll() {
  for (auto& pair : modules_) {
    pair.second.module->Stop();
  }
}

bool ModuleRegistryImpl::SetEnabled(const std::string& id,
                                    bool enabled,
                                    std::string* error) {
  auto it = modules_.find(id);
  if (it == modules_.end()) {
    if (error) {
      *error = "unknown module: " + id;
    }
    return false;
  }
  const ModuleManifest& manifest = it->second.module->manifest();
  if (!enabled && !manifest.disableable) {
    if (error) {
      *error = "module cannot be disabled: " + id;
    }
    return false;
  }
  it->second.enabled = enabled;
  if (!enabled) {
    it->second.module->Stop();
  }
  if (error) {
    error->clear();
  }
  return true;
}

std::unique_ptr<ModuleRegistry> CreateModuleRegistry() {
  return std::make_unique<ModuleRegistryImpl>();
}

}  // namespace kore
