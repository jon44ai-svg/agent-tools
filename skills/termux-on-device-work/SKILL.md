---
name: termux-on-device-work
description: "Use when giving the user commands and scripts to run in Termux on their Android phone, for local LLM benchmarks and on-device app builds, that work first try within the phone memory budget"
metadata:
  version: "1.0.0"
---

# Termux On-Device Builds and Benchmarks

For the Python dependency layer specifically, see `termux-python-native-deps`; this skill covers builds, benchmarks, memory, and packaging.

## Preflight the actual environment

- Treat the phone as a different platform from the desktop and from your machine. A flag, package, or default that works elsewhere is unproven there until checked against that device and that build.
- Get the exact binary version and help output before composing commands when either is unknown. Flags differ between sibling binaries, so check each flag against the help of the binary that will receive it rather than a related one. Never carry a short flag across siblings by analogy, and add a regression test asserting the exact argument list. A classic failure: a `-c` flag belonging to a share sibling used with an open sibling that only accepts `--content-type`, in both a handed-over script and the app delegation, dying on `getopt: invalid option`.
- Verify a Termux package exists before telling the user to install it. Some familiar tools have no Termux package at all, and a failed install mid-script wastes a long run.
- Check the architecture of every native tool a script depends on. SDK and build-tool downloads often ship x86_64 binaries that cannot run on the phone, so plan an arm64 replacement or a pure-language substitute for each one.
- Keep builds and model files in the Termux home directory. Shared storage such as `/sdcard` is mounted noexec and breaks scripts and binaries placed there.
- Remember that another app driving Termux through its run-command interface needs `allow-external-apps=true` in `~/.termux/termux.properties`. Surface that step up front instead of letting the first run fail on it.
- Use the exact case-sensitive filenames already on the device. List the directory or resolve the file with a glob at the start of the command block and fail early with the candidates shown, rather than guessing a lowercase variant of a model or archive name.
- Never assume desktop paths or shebangs. `/tmp` does not exist in Termux, so write scratch files under `$TMPDIR` or the home directory, and invoke scripts with `bash script.sh` and `bash gradlew` instead of relying on a `/usr/bin/env` shebang.
- Run one build at a time in one tree. Take a lock such as `flock` before extracting anything, never extract a new package over a tree a running build is using, and never update the app managing the build while it runs. A mixed tree produces redeclaration and unresolved-reference errors that are impossible in the shipped files, and even a success from it cannot be trusted.
- Preserve the exact package filename through download and import when a warm build tree is keyed by that name. A renamed zip can silently get a fresh tree and a cold build, so state the expected warm-sync counts in the handover and treat a sync with zero unchanged files as cold whatever the mode label says. Bundled assets cloning again is another fresh-tree signal.

## Budget memory before handing anything over

- Compare the job against available memory, not total RAM. Ask for or estimate `MemAvailable` from `/proc/meminfo`, then leave headroom for Android itself.
- Count copies, not just file size. Model loading modes that repack or duplicate weights can need the model size several times over, and Android kills the whole Termux process when the budget is exceeded, which looks like the app simply closing.
- Choose the low-memory loading mode for large models, such as `--repack 0 -lm mmap` in llama-bench or `--no-repack --load-mode mmap` in llama-cli, verified against that binary's help first, and say plainly when a model is close enough to the limit that a run may be killed.
- Split heap budgets deliberately for on-device Gradle builds. The Kotlin daemon, the Gradle daemon, and dex packaging compete for the same RAM, so cap workers, size each heap for the phase that needs it, and stop daemons between phases when one phase needs what another was holding.
- Tell the user to stop resident servers and heavy apps before a memory-tight run. A model server left running from an earlier test silently eats the headroom the next command needs.
- Start with the smallest run that proves the path works, such as a short prompt, few generated tokens, and one repetition, before any sweep. A crash on the small run costs seconds instead of a long benchmark.

## Pin defaults explicitly

- State every backend choice in the command itself. When a GPU backend is installed, llama.cpp can offload by default, so a CPU benchmark must pin GPU layers to zero with `-ngl 0` or it measures the wrong thing and may hang.
- Read the startup log before trusting a result. A line saying no GPU devices were found means a supposed GPU run silently fell back to CPU, and its numbers are invalid for either backend.
- Check which CPU variant library the runtime dispatched to and whether the instruction features the plan assumes are present. A missing feature changes which quant formats and kernels are viable, sometimes by an order of magnitude.
- Distrust a speed figure that implies more memory bandwidth than the device has, or that counts requested tokens instead of generated ones. Recompute from actual tokens and elapsed time before reporting it (see `benchmark-comparison-truth`).
- Run a known baseline as a paired control in the same session before interpreting a new number. A baseline far below its established value means a phone-wide cap such as thermal throttling, battery saver, or background load, and neither number from that session counts as a benchmark. Rerun only after cooling, plugging in, and seeing the control back near its known value.
- Sequence phone jobs instead of overlapping them. A build compiling during a benchmark eats the CPU and memory being measured and invalidates the comparison, so give the order and the total phone minutes when two jobs are queued.
- Prove each A/B variant actually took effect. Some switches fail silently, such as a memory-lock request denied by Android limits, and an environment flag can leak into the next run. Require a positive log line per variant and reset the environment between runs, or call the variant a no-op rather than a result.

## Verify artifacts before packaging them

- Inspect every bundled binary artifact for size and format before zipping it for the phone. A Git LFS pointer is a tiny text file where a real archive should be, and it only fails deep into a build on the device.
- Check that submodules and vendored checkouts are actually populated. An interrupted clone leaves empty or dirty directories that pass a casual listing and fail at compile time.
- Expect the Android Gradle Plugin to install its own SDK build-tools version, which may differ from the one a script prepared. Apply native-tool replacements to the version the build will really use, or handle both.
- Give downloads a resume path and a checksum. Multi-gigabyte model and SDK downloads on a phone get interrupted, so prefer a resumable downloader and verify the final size or hash before running anything against the file.
- Test what can be tested on your machine first, such as script syntax, archive integrity, and patch application. Say clearly which parts only the phone can confirm.
- Cross-check every embedded version string before packaging. The zip name, any build manifest inside it, the package-version constant in the build script, and the app version must all agree, and a search for the previous version number across the package must come back clean outside changelogs and history files. A mismatch that fails in seconds on the phone still wastes an import and a build slot.
- Treat replacement scripts, patches, and overrides left over from a previous version as suspect. Revalidate each one against the new package or tell the user to remove it, and canonicalise download names first because Android and browsers rename duplicates with a ` (n)` postfix that breaks exact-name matching for both zips and replacement targets.
- Do a compile-level static check on changed source when the full build cannot run on your machine. Search each new API or member name against existing usage in the codebase and framework, and check imports, duplicate declarations, and unresolved references in the changed files. One wrong member name, such as `minHeight` where the framework exposes `minimumHeight`, costs the user a full build cycle to discover.
- Check runtime contracts, not only that names compile. Trace changed code for thread confinement, such as player and UI objects that must be touched on the main thread, and read the exact library version sources for overloads whose deprecated default throws instead of working. Check inactive or identity settings too, where a processor may produce no output and silently consume its input.
- Search the whole codebase for the same latent pattern once one call site fails. A second copy in an offline or alternate path will fail the same way in a later build.
- Check UI builder semantics and state reset in changed screens. Some builder combinations hide the very items they add, such as a dialog message set together with an items list, and navigation back must clear playing or selected state so the same item can be chosen again. Verify the export or log path renders its actions, because a broken export blocks diagnosis of every other bug (see `long-job-heartbeat-checkpoint-logs`).
- Reuse the settings the app already exposes in new code paths. A new download, playback, or rendering path that ignores an existing concurrency, quality, or range setting looks like a device limit and wastes a build cycle on a setting that does nothing.
- Verify any archive before telling the user to download or import it. Stage everything under one root first, because a `tar -C` directory change reinterprets every following path and can archive nothing. Check the exit code, list the contents, and compare the size with what the contents should weigh, since an archive of a few bytes is a failure even when the command appeared to run.
- Preserve the real exit code through pipes and excerpts. Capture build output to a file first and excerpt from the file afterwards, because a `head` or `grep -m` closing a pipe under `pipefail` turns the failure into exit 141 and masks the compiler exit code. Test the failure path with a simulated failing run before handing the script over.
- Make the failure excerpt root-cause-first and current-run-only. Keep the `FAILURE` and `What went wrong` block plus the first compiler `e:` and `error:` lines and a short tail, capped in size, instead of the last lines of a stack trace. Verify the excerpt file exists and is non-empty before copying it to the clipboard, and leave it at a known path in the home directory as a fallback.

## Hand over and recover

- Give one copy-paste block at a time, tuned to the device facts already known, with the expected output and a rough duration. The user should not have to assemble commands from prose.
- Label every handover with the project, the exact version or filename, where its logs land or how to export them, and what to send back. With several projects queued, an unlabelled duration or log request forces the user to ask which project it belongs to.
- Tell the user to keep the phone plugged in with Termux in the foreground until the run finishes. Exiting Termux or closing the phone can get the build killed by Android background limits while the managing app still shows it as running.
- Verify a stuck status against evidence before calling a job running or finished. Check for live build processes, the log modification time and tail, and the output file timestamp. No processes, a stale log, and no success line mean it was killed, and a fresh output with a success line means only the callback was lost.
- Verify a button or menu item exists in the version and state the user is actually in before telling them to tap it. Conditional actions may appear only after a restart, a timeout, or a state change, so check the code or their screenshot and give the path that reaches that state.
- Warn before any command that could be killed for memory, hang on a wrong backend, or take many minutes, and give the interrupt and the smaller fallback in the same message.
- Explain how to verify progress after a failure, such as which Gradle tasks show as up-to-date or from cache on a rerun, so a restart does not look like starting over.
- Ask for the exact log lines that settle the diagnosis, and read them for backend, dispatch, and memory clues before changing the command.
- Fix every copy of a corrected command, including app code, scripts, report pages, and handovers already sent. Grep for the old form to prove none remain, because a stale copy gets copied again and repeats the failure.
- Record what the device proved, such as a rejected flag, a missing package, or a working heap split, so the next command starts from that knowledge instead of rediscovering it.
- Consolidate fixes into one package instead of shipping rapid superseding versions. Name the exact version and hash to build and which earlier ones to discard, and say plainly when the user must not update, import, or start anything until a running build finishes.
- Read the latest exported log and build history before giving the next step. The user may already have run the step in another chat or on the device, and repeating finished instructions wastes the cycle the preflight was meant to save.

## Tools

Termux itself, `pkg`, and the on-device binaries' own `--help` output are the source of truth; no platform connector substitutes for checking the actual device build. Record device-proved facts in the project docs or your platform's memory so the next session starts from them.

## Alternatives for better results

- Build or benchmark on your machine instead when the user has not chosen the phone. It removes the architecture, package, and memory constraints entirely, so offer it once and respect the choice made.
- Use or ship a small app that drives Termux and reports structured results when the user will run many variants or builds. It beats pasting raw logs, provided it enforces one build at a time and its own memory and log rendering stay bounded.
- Reduce the model or quant size before adding optimisation flags. On a memory-bound phone, fitting comfortably usually beats tuning a model that barely loads.
