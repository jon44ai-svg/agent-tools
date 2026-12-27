---
name: ci-environment-parity
description: "Use when CI fails but local passes (or before pushing CI-sensitive changes) — pin Node/tool versions to match CI, preserve exec bits through tarballs, and check repo format (SHA-1 vs SHA-256) against tooling"
metadata:
  version: "1.0.0"
---

# CI Environment Parity

Version numbers below are examples as of time of writing; the rule is to check the exact versions in your lockfile and CI image, not to copy these.

## Assume CI is a different machine, because it is

- "Works locally" is evidence about your machine, not about CI. Before pushing CI-sensitive changes, list every version that differs: Node, Java, Python, package manager, OS image, and each CLI's minimum-version requirement from its package metadata.
- Pin one version in one place and reference it everywhere: `.nvmrc`/`engines` in `package.json`, the CI setup step's version input, and local runs. Example failure mode: a CLI whose current major requires a newer Node than CI sets up, so its sync step fails only in CI and diagnostic releases get spent before the annotation is even read. Reading the failing step's annotation/log is step one, not step three.
- Check flags against the exact CLI version in the lockfile before adding them to a workflow. A `--verbose` flag added for debugging can itself be rejected by a newer CLI major, masking the original failure for another release cycle.

## Reproduce before pushing a guess

- Reproduce the CI failure locally under CI's exact versions (same Node major, clean tree, no cached `dist`/generated dirs) before pushing a fix. A clean-tree local run that passes proves the failure is environmental; then diff environments, do not add diagnostics blindly.
- When CI logs are hard to reach, make the workflow emit the real error as an annotation — but verify that diagnostic step itself runs. An annotation attempt can fail and leave the next run still only saying "exit code 1".
- Each CI iteration costs a version bump, a deploy cycle, and the user's attention. Batch environment fixes (runtime version + flags + exec bits) into one push when they are independent and each is verified by reading metadata, not by trial.

## Tarball and publish-path losses

- Know how code reaches CI. If publishing is tarball-based (e.g. SHA-256-format repos where the standard checkout action fails and workflows download a tarball), the tarball loses: exec bits (a wrapper script exiting 126 — fix with `chmod +x` in the workflow or invoke via `bash gradlew`), symlinks in some paths, and empty directories.
- A publish script that uploads the whole working tree will sweep in parallel agents' uncommitted work. Check `git status` before publishing; publish only the intended commit's tree, and say what else was in the tree.
- SHA-256 object-format repos break assumptions in checkout actions, some git tooling, and hash-length parsing. Record the workaround (tarball download) in the repo docs so the next session does not rediscover it.

## Workflow hygiene

- Split workflow steps so the failing step names itself (install / build web / sync / assemble as separate steps). One opaque step can turn a one-line version fix into a multi-release hunt.
- Deprecated action versions (setup-action major-version warnings, as of time of writing) are noise that hides real annotations; bump them when touching the workflow.
- After a CI fix, verify the whole matrix for that commit — CI, deploy, and platform builds separately. Green CI can coexist with a red deploy (or green Android with red Pages); report each by name, never a blanket "green". See also `live-deploy-version-truth`.

## Tools

Use whatever CI and repository connectors your platform provides to read run logs and annotations; when none can, reproduce locally under CI's versions and treat the workflow file plus lockfile metadata as the source of truth.
