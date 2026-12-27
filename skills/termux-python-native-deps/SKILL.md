---
name: termux-python-native-deps
description: "Use when setting up Python ML/audio deps in Termux — no PyPI Android wheels for torch/onnxruntime, Termux packages + uv system-site venv, --no-deps installs, stubbing unimportable imports, and source-compile budgeting"
metadata:
  version: "1.0.0"
---

# Termux Python Native Dependencies

Boundary: `termux-on-device-work` covers builds, benchmarks, memory, and packaging. This skill owns the Python dependency layer on an aarch64 Android phone under Termux (bionic libc; exact Python version varies — check on device).

## Check the right repo first

- PyPI has no Android wheels for torch, onnxruntime, and most native ML packages. manylinux/glibc wheels never work on bionic. A failed PyPI install proves nothing about availability.
- Check in this order before writing any install script: (1) Termux packages (`pkg search python-torch python-onnxruntime python-numpy` — these exist and are the verified route), (2) TUR (Termux User Repository) prebuilt Android wheels matching the device's Python (numba/llvmlite/scikit-learn have been available there), (3) pure-Python wheels from PyPI, (4) stubbing (below), (5) source compile — last resort, budgeted, preferably not on the phone.
- Never assert impossibility from one failed route. "Torch can never install on the phone" is the kind of claim that turns out wrong within the hour. Say "not on PyPI; checking Termux/TUR" instead.
- Check wheel tags per dependency before promising: `cp<version>` + `android_<api>_arm64_v8a` (for example `cp314` on a Python 3.14 install; use the phone's actual tags). One wrong-tag native dep poisons a batch.

## The verified recipe

- Native stack from Termux packages; venv with `uv venv --system-site-packages` so the venv sees them.
- Remember uv's resolver ignores system-site-packages when resolving: it will try to re-resolve torch and fail. Install pure-Python deps with `uv pip install --no-deps`, one package at a time, so one failure cannot abort the batch. A batch abort on one native package silently skips everything after it.
- Every install step gets a timeout. A nightly/weekly pin can hang for many minutes with no progress. Pin stable versions; never accept a package's nightly/weekly pin without checking it resolves to a real Android-compatible artifact.
- Partial `pkg` upgrades break shared libraries (a tool dying on a missing `.so` version). Upgrade coherently or not at all, and re-verify the tools the job needs (e.g. `ffmpeg -version`, imports) after any pkg change.

## Stubbing unimportable imports

- Before compiling anything from source on the phone, check whether the dependency is actually executed or only imported. A library may only import heavy modules on paths the user never exercises, with inference running elsewhere; a small stub module can satisfy both.
- Stub only when: the import is top-level but the symbols are unused on the exercised code path, and a test/import check proves the path works. Record the stub in the setup changelog with why it is safe, so a future failure is diagnosable.
- Source compilation on the phone is a failure mode, not a plan: no progress visibility, thermal/battery cost, and users object to it. If a build is truly needed, build/verify on a desktop/VM first and state the phone minutes before the user runs anything.

## Script shape

Example agreement to re-agree with the user, not a universal rule: a separate runnable shell file apart from the instructions, comments in the shell explaining steps. The substance that transfers:

- Split into logical steps (separation of parts — not line chunks), each idempotent and cache/restart/network aware: skip done work, resume after interruption, retry downloads with a method that actually works (some tarball redirect routes do not support `curl -C -` byte ranges; that loops forever).
- Progress heartbeat at least every 10 s during long steps, with step name and elapsed time. Silence reads as stuck (see `long-job-heartbeat-checkpoint-logs`).
- No `/tmp`, no `/usr/bin/env` shebang in Termux: scratch under `~/` or `$TMPDIR`, invoke with the shell explicitly (e.g. `zsh script.zsh` or `bash script.sh`). Grep every script and every library default path for `/tmp` before handing over, including defaults inside third-party tools (model/cache dirs should live under `~/.cache/...`).
- The Downloads folder is `/storage/emulated/0/Download` (singular), with aliased paths that can list the same file multiple times; dedupe by canonical path and never let a runner script match itself.
- Keep a Termux setup changelog updated on every change (Python, uv, Termux packages, stubs, versions), e.g. at the project's `docs/termux-setup-changelog.md`. It is the only way the next session knows what is actually on the phone.
- Verify flags against the actual tool before shipping (not every tool has a `--dry-run`). If the tool is not available locally, install it there or check its docs; do not ship unverified flags to the phone.

## Tools

Termux `pkg`, TUR, `uv`, and PyPI are the package surface; no platform-specific connector is needed. Verify package existence on the device or in the Termux/TUR indexes before promising an install route.
