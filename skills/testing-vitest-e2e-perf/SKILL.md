---
name: testing-vitest-e2e-perf
description: "Use when adding or running tests — unit, integration, end-to-end, performance budgets, and bug regression tests with Vitest (and Playwright when a real browser is needed)"
metadata:
  version: "1.0.0"
---

# Testing: unit, e2e, performance, regression (Vitest-first)

Vitest-first is an example toolchain agreement; re-agree the test runner with the user/project. The layering and rules transfer to other runners.

## Layers — add to every layer a change touches

1. **Unit** (`tests/*.test.ts`): pure functions, parsers, ranking, formatting, DSP math. Fast, no network, no DOM unless jsdom env per-file.
2. **Integration**: modules together with mocked fetch/runtime/storage. Assert contracts (size/sha verification, cancellation, progress reaching 1).
3. **End-to-end**: the real user journey. Prefer, in order: (a) spawn the real companion/server with a fake CLI on PATH (a fake downloader script emitting canned JSON/bytes) and drive HTTP; (b) jsdom full-App journey with mocked fetch; (c) Playwright only when layout/browser APIs must be real (install is heavy — ask/justify).
4. **Performance** (`tests/perf.test.ts`, `npm run bench`): timing budgets with printed table, `fileParallelism: false` for uncontended numbers. Budgets are regression gates: set ~3–5x measured time on the test machine so CI noise passes but real regressions fail. Label phone/PC extrapolations as estimates, and label every number with its machine (see `benchmark-comparison-truth`).
5. **Regression**: every bug report gets a named test (`bug #N: ...`) that fails before the fix and passes after. Include static guards for UI bugs that jsdom can't see (manifest icons exist at declared sizes, hidden-file elements actually `display:none`, overflow-x clip, no native `<select>` rendered where custom UI is required).

## Rules

- Never fabricate sizes/timings; measure, then budget.
- Mock at the boundary (fetch, runtime session, CLI on PATH), not internals.
- A test that only asserts "doesn't throw" is not a test; assert values/state.
- Run the full suite + typecheck before push; CI must be green before claiming fixed (and a green build is not a green deploy — see `live-deploy-version-truth`).
- Keep tests deterministic: seeded/no randomness, no real network, temp dirs under the OS temp dir on desktop/CI — but scripts meant for Termux use `~/` paths (no `/tmp` there; see `termux-on-device-work`).
- Report counts by layer (unit/integration/e2e/perf/regression) and total.

## Tools

Vitest and, when justified, Playwright from the project's own dependencies; no platform-specific tooling. Check the project's lockfile for exact versions before adding flags (see `ci-environment-parity`).
