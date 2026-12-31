// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#ifndef KORE_MODULES_PUBLIC_MODULE_H_
#define KORE_MODULES_PUBLIC_MODULE_H_

#include "kore/modules/public/module_manifest.h"

namespace kore {

// A compiled-in essential module. Phase 1 implementations are skeletons that
// wrap Chromium features behind the module boundary.
class Module {
 public:
  virtual ~Module() = default;

  virtual const ModuleManifest& manifest() const = 0;
  virtual bool Start() = 0;
  virtual void Stop() = 0;
  virtual bool started() const = 0;
};

}  // namespace kore

#endif  // KORE_MODULES_PUBLIC_MODULE_H_
