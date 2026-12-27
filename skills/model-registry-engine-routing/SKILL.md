---
name: model-registry-engine-routing
description: "Use when an app routes model ids to multiple engines/backends — one registry as source of truth, explicit id-to-engine dispatch, unknown ids fail loud, and imported model entries validated against engine capabilities"
metadata:
  version: "1.0.0"
---

# Model Registry and Engine Routing

## One registry, explicit dispatch

- A model id is not a filename, and a catalog entry is not a runnable model. Keep one registry as source of truth: id, display name, engine, engine-specific filename/artifact, format, size (exact bytes where verified, marked approximate where not), license, stems/capabilities, heaviness.
- Dispatch is an explicit id→engine table derived from the registry. Unknown or unroutable ids fail loud with a clear message and a fallback offer — never fall through to a default engine. Passing a model id straight to a backend tool as a filename, and later passing another model's artifact filename the same way, is the same bug twice when routing is fixed per-model instead of as a class.
- When a companion/backend cannot run a model, it returns a structured "cannot run this" (e.g. 501 with reason) and the client falls back to another engine with the reason shown — not a raw traceback as the user-facing error.
- Every engine in the table gets a routing test: given this id, this engine is invoked with this artifact name. Test the mapping, not just each engine in isolation. A mapping that never matches the filename the client actually sends can silently swap a higher-capability model for a lesser one.

## Catalog honesty

- Separate "runnable here" from "catalogued" in the UI, with size and reason shown up front. Many catalogued models with few runnable, dead dropdown entries, and "size unknown" labels read as broken software.
- Verify license before listing a model as usable: model weights and bundled libraries regularly carry license problems discovered only after listing. Record license in the registry; unlicensed or copyleft-restricted entries are labelled, not silently offered.
- Validate imported entries (e.g. CSV import) per row against engine capabilities: known engine, required fields, parseable size, quoted commas. An unquoted comma in one catalog row shifts every field after it. Report per-row errors; never import a silently corrupted row.
- UI labels (engine name, stems, size, heaviness) derive from the registry, never hardcoded strings that can drift from routing reality.

## Fix the class, not the instance

- When a routing bug is found, grep every other model/engine pair for the same shape before shipping the fix, and add the class-level test. Routing, path, version-bump, and native-dependency bugs all recur in a sibling path hours after the first fix. The fix is not done until the sibling paths are checked.
- Sweep stale assumptions after new facts land: a hint claiming a framework "can't run on this platform" can stay in the companion long after it was proven working. When a fact changes, grep the codebase and docs for claims that depended on the old fact.

## Tools

No platform-specific tooling required. Pair with `testing-vitest-e2e-perf` for the routing tests and `long-job-heartbeat-checkpoint-logs` for showing which engine actually executed.
