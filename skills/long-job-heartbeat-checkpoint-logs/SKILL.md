---
name: long-job-heartbeat-checkpoint-logs
description: "Use when building any job that runs minutes on phone/browser — progress heartbeat, OPFS/IndexedDB checkpoint + auto-resume, cancel, bounded logs, and Share/Copy log-export fallbacks that never fail silently"
metadata:
  version: "1.0.0"
---

# Long Jobs: Heartbeat, Checkpoint, Logs

Applies to any job the user waits on for minutes: media separation/processing, model download, on-device build, install steps. Build all four features below in from v1, not as a later version — their absence is what users report first ("no progress updates after minutes, logs don't export, it should auto-resume").

## Heartbeat: never look frozen

- Update visible progress at least every 1 s in-app (10 s in terminal scripts), driven by a timer, not only by engine callbacks. Engine callbacks can be minutes apart; a static screen for minutes reads as hung and the user will kill or duplicate the job.
- Show: current stage/segment (x/y), percent when honestly known, elapsed, ETA only when derived from a measured rate. Never fabricate a percent for a companion/remote job whose progress is unknown — elapsed + stage is honest, fake % is not.
- Label state captured at job start (e.g. heaviness/performance mode) as applying to this run, and settings changed mid-run as applying to the next run. Unlabeled snapshot state confuses ("this began as balanced" while Settings shows max).
- Show what the job is working on: source format, bitrate, sample rate, model, engine/provider actually executing. "WebGPU available" is not "WebGPU ran"; log and display the provider that executed.

## Checkpoint and auto-resume

- Checkpoint after each unit of work (segment/chunk) to durable storage (OPFS/IndexedDB), with metadata: input id, model, config snapshot, unit index/count, format. On reload/crash/kill, offer Resume/Discard with progress shown; resume replays finished units without re-inference and continues at the next unit.
- Resume correctness is a test, not a hope: resumed output must match uninterrupted output in an automated test.
- Clear checkpoints on success and explicit cancel; keep them on failure/crash. A fresh run clears stale checkpoints. State plainly which paths cannot checkpoint (e.g. companion-side jobs) instead of implying universal resume.
- Single-flight the job: disable start controls while running, guard re-entry in the engine queue too. A second tap can cause overlapping inference and "session already started" errors. Cancel must say "cancelled", not "failed", and only be enabled while something runs.

## Logs that actually export

- Never rely on a single export path on Android. A detached `<a download>` element click is silently ignored by Android browsers; append to DOM before clicking, and still provide fallbacks: Web Share (file, then text), clipboard copy with legacy fallback, and a visible readonly textarea for manual copy.
- Never set success status unconditionally. A "logs exported" message displayed while nothing downloaded destroys trust in every other status. Report what actually happened per path, and point to the fallback when Downloads stays empty.
- Keep logs bounded (ring buffer), timestamped, and structured enough to paste to an agent: version, device, engine/provider, model, timings, error with stack. Users export logs instead of re-describing failures; make that path work before they need it.
- Read the whole log the user sends — grep it, including the tail. Dismissing an attached log after reading only its head, when the relevant output was at the end, costs a round trip and trust.

## Pre-flight honesty

- Before a long job starts, show estimated time and cost on the user's actual device class, and warn on low battery. A long estimate delivered after starting at low battery is too late.
- If the measured on-device rate makes the job impractical (example: a browser engine measured at tens of minutes per item where a companion/native path takes minutes), say so before the user runs it, route to the viable path, and do not ship the slow path as a coequal option. Label any example rates as examples; measure on the target device class before quoting.

## Tools

No platform-specific tooling required: OPFS/IndexedDB, Web Share, and clipboard APIs are the implementation surface. For the companion/version side of a long job, see `live-deploy-version-truth`; for routing work to the right engine, see `model-registry-engine-routing`.
