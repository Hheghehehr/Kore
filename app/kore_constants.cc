// Copyright 2026 The Kore Authors
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

#include "kore/app/kore_constants.h"

namespace kore {
namespace {

// Translation unit so the constants header is part of the GN source set.
[[maybe_unused]] constexpr const char* kProductNameAnchor = kProductName;

}  // namespace
}  // namespace kore
