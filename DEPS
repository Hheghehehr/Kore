# Copyright 2026 The Kore Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# gclient DEPS for the Kore overlay. During a build this repository is mounted
# at <chromium>/src/kore. Phase 1 has no extra third-party checkouts; hooks
# keep the overlay wired into the Chromium tree.

use_relative_paths = True

vars = {}

deps = {}

hooks = [
  {
    # Record the Kore overlay revision next to Chromium's LASTCHANGE consumers.
    'name': 'kore_lastchange',
    'pattern': '.',
    'action': ['python3', 'scripts/write_lastchange.py'],
  },
  {
    # Copy placeholder branding assets into the Chromium theme directories.
    # Binary icon replacement is done here so the patch series stays textual.
    'name': 'kore_branding_assets',
    'pattern': '.',
    'action': ['python3', 'scripts/install_branding.py'],
  },
]

include_rules = [
  '+kore',
]
