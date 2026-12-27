# Warm incremental builds on a phone (or any slow builder)

How to stop paying full cold-build price for every version of an app
built on-device (Android/Gradle is the worked example; the pattern
generalizes to any builder with incremental state). Distilled from a
real build pipeline where repeat builds dropped from cold two-phase
runs to warm single-invocation runs once the tree stopped being thrown
away between versions.

## Root causes: why repeat builds pay full price

1. **The build directory is named after the versioned artifact**
   (`app-v1.2.3/`), so every new version extracts into a fresh tree and
   discards incremental state (`app/build`, `.gradle`, compiler
   caches).
2. **Extraction touches every file** (unzip-over-everything), so mtimes
   change everywhere and incremental compilation sees a fully dirty
   tree even where content is identical.
3. **Cold daemon flags**: `--no-daemon`, killing the compiler daemon
   between phases, and rewriting build properties (heap sizes) between
   phases — all anti-warm.
4. **No build cache, no `--offline`** after dependencies are already
   cached from a successful build.

## The fix, in order

### 1. One persistent build tree per app, across versions

Strip the version suffix for the tree directory
(`app-v1.2.3.zip` → `~/builds/app`); keep job/log names versioned.
On first run, **adopt/migrate** the newest previous versioned tree
(`app-v*/`) into the stable location with a same-filesystem `mv`, so
the very next build reuses existing incremental state instead of
starting cold. Log it: `warm migration: adopted previous build tree …`.

### 2. Changed-files-only sync

Compare archive CRC32 (from the zip central directory) against the tree
file before writing:

- Unchanged files are left **completely untouched** — mtime and content
  preserved, so incremental state stays valid.
- Changed files are written atomically (tmp + replace, mode and archive
  timestamp preserved).
- Files removed from the archive are deleted (track the previous file
  list, e.g. `.zip-files`).
- Never touch build-state dirs (`app/build`, `.gradle`, `.git`), and
  preserve real large binaries over archive placeholders (e.g. an LFS
  pointer file in the zip vs the real `.aar` in the tree).
- Skip zip-slip paths. Fall back to plain unzip if the sync tool
  (python3) is unavailable.
- Log counts: `warm sync: N changed, M unchanged (untouched), K removed`
  plus the changed-file list (first ~50). **If `changed` is in the
  thousands, adoption missed and it is a cold build** — stop and fix
  that instead of spending the full build.

### 3. Warm single invocation, gated

Use the warm path only when all gates pass: incremental state exists,
dependencies are cached from a successful build, the build profile is
not the low-memory one, and available memory clears a gate (measure
`MemAvailable`; tune the gate from printed numbers, not guesses).
Warm means: daemons stay up (idle timeout ~30 min), build cache on,
`--offline` when deps are cached, one invocation instead of split
phases. Heap caps are caps, not allocations — the memory gate plus
fallback is the safety net.

### 4. Classified fallback, never silent

- Clean/first build, low-memory profile, or memory gate failed →
  proven cold path, with the reason printed.
- Warm OOM / phantom-process kill (exit 137, `OutOfMemoryError`,
  daemon disappeared) → cold path automatically.
- Offline missing-dependency failure → retry online once.
- Compile error → fail fast, **no** retry. Classify failures only from
  log lines the warm invocation itself produced — a banner mentioning
  "phantom-process" must not misclassify a compile error as OOM.
- Overrides for debugging: `WARM=0` (never warm), `WARM=1` (force,
  skip memory gate), `STOP_DAEMONS=1`, heap-size overrides.
  Configuration cache stays opt-in until proven compatible with your
  build scripts' mutations.

### 5. Stable build properties

Write `gradle.properties` (or equivalent) only when a value actually
changes (`set_prop` compare-then-write), never rewrite heaps every run
or between phases — property churn invalidates daemon/incremental
state.

### 6. Locking and patch idempotence

- **Build lock per stable tree** (not per versioned job), so two
  versions can never sync/build over the same tree concurrently.
- **Already-applied patch skip**: on a persistent tree, detect a patch
  applied by a previous build via reverse dry-run and skip it instead
  of aborting as a conflict.

### 7. Measurement in the log

Every build logs mode + reason + wall time + task summary, e.g.
`BUILD_TIMING mode=warm|two-phase duration_sec=… mem_available_mb=… tasks="…"`,
and the result block / exported excerpt carries the same fields. The
first warm run still starts daemons cold if previous builds used
`--no-daemon`; the **second** warm build is the true steady-state
measure. Estimates are estimates — dex/package imposes a floor even
when compilation is mostly up-to-date.

## Verify from the log: was the warm path chosen?

Don't guess — the log decides it, in order:

1. Wrapper/sync lines (before the build script starts):
   - `build tree: …/builds/app (stable across versions; job …)`
   - first time only: `warm migration: adopted previous build tree …`
   - `warm sync: ~13 changed, ~2180 unchanged (untouched), 0 removed`
     (or `zip unchanged: cached extraction, skipping unzip`)
2. Mode decision — **the** line:
   - Warm: `Build mode: warm (incremental state + cached deps, MemAvailable …MB)`
   - Cold: `Build mode: two-phase (<reason>)` — reason always printed:
     clean/first build, low-memory profile, `WARM=0`, deps not cached,
     or memory below the gate.
3. Warm only: `--- Warm build: single invocation (daemons warm, build
   cache, --offline, …) ---`. Cold only: phase 1/2, phase 2/2 lines.
   Giveaway: `single-use Daemon process will be forked … Daemon will be
   stopped at the end of the build` is the `--no-daemon` cold path; a
   warm build never prints it.
4. End: `BUILD_TIMING mode=…` either way.

One grep over the newest log settles it:

```bash
LOG=$(ls -t <log-dir>/app-*.log | head -1)
grep -E "build tree:|warm migration|warm sync:|cached extraction|unzipping|Build mode:|Warm build:|Phase 1/2|BUILD_TIMING" "$LOG"
ls -dt ~/builds/app*
```

Diagnosis from those lines:

| Evidence | Meaning |
|---|---|
| No `build tree:`/`warm` lines at all | Old wrapper version, or built manually outside the pipeline |
| `build tree:` but no `warm migration`, sync in the thousands | Adoption missed (stable dir already existed from an older layout, or previous tree named differently) |
| Migration + small sync, still cold | Adopted tree genuinely had no incremental state (extracted but never successfully built) — let this build finish; it creates the state the warm path needs |
| Source dependencies being **cloned/fetched** instead of `ok`/cached | Fresh tree, whatever the mode line claims |
| Large binary re-fetched instead of preserved | Fresh tree (in a reused tree it is never refetched) |

If a build is already running cold, let it finish — it produces the
artifact and creates the incremental state + deps-cached stamp. Then
build the same (or next) version again and judge by
`BUILD_TIMING mode=warm`. Don't update the wrapper or start a second
build while one is running.

## Verify before handing the package over

- Simulate end-to-end in a fake HOME: migration of a previous tree,
  sync counts on a fixture, unchanged-file mtime preserved, removed
  file deleted, build-state marker preserved, real binary preserved
  over placeholder, cached rerun skips sync, patch already-applied
  detection.
- Pre-flight against the **real** previous and new archives: sync
  counts should be small (changed ≈ files you actually changed); a
  second sync is 0 changed.
- Stub-builder simulations: warm success, offline-retry, OOM fallback,
  compile-fail (no fallback), clean cold path, low-memory gate,
  stable-properties rerun rewrites nothing.
- Archive diff vs previous version is exactly the files you intended;
  version strings and script hashes inside the archive verified.
- Label what remains unverified (real compile, on-device timing, daemon
  memory under caps, whether the memory gate clears at build time) —
  the `Build mode:` and `BUILD_TIMING` lines from the first real build
  are the evidence, not the estimate.
