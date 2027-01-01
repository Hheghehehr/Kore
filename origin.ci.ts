import { origin } from "@origin/ci";

// Lightweight checks only. A full Chromium/Kore build needs ~100 GB of disk,
// 16 GB+ RAM, and tens of CPU hours, and a Mac build also needs Xcode. Those
// builds do not fit in this CI sandbox.
origin({
  on: { pull_request: true, push: { branches: ["main"] } },
  jobs: {
    lint: {
      name: "Lint overlay scripts and layout",
      inputs: [
        "**/*.py",
        "**/*.gn",
        "**/*.gni",
        "**/*.json",
        "**/*.mojom",
        "patches/**",
        "origin.ci.ts",
        "CHROMIUM_VERSION",
        "DEPS",
      ],
      steps: ["python3 scripts/lint.py"],
    },
    host_tests: {
      name: "Host module unit tests",
      inputs: ["modules/**", "scripts/run_host_tests.py"],
      steps: ["python3 scripts/run_host_tests.py"],
    },
    script_dry_run: {
      name: "Script dry runs",
      inputs: ["scripts/**", "gn/args/**", "CHROMIUM_VERSION"],
      steps: [
        "python3 scripts/check_host.py",
        "python3 scripts/bootstrap.py --dry-run --skip-chromium",
        "python3 scripts/sync.py --dry-run",
        "python3 scripts/gn_gen.py --preset linux-x64-debug --dry-run",
        "python3 scripts/gn_gen.py --preset linux-x64-release --dry-run",
        "python3 scripts/gn_gen.py --preset mac-x64-debug --dry-run",
        "python3 scripts/gn_gen.py --preset mac-x64-release --dry-run",
        "python3 scripts/gn_gen.py --preset linux-x64-ci --dry-run",
        "python3 scripts/gn_gen.py --preset mac-x64-ci --dry-run",
        "python3 scripts/build.py --preset linux-x64-debug --dry-run",
        "python3 scripts/build.py --preset mac-x64-debug --dry-run",
      ],
    },
  },
});
