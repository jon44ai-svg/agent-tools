# Termux scripts on a real device

> **UNVERIFIED** — syntax-checked and flow-tested on a desktop VM;
> the published copies have not run on Android/Termux.

## Claim

These work on a real Termux install:

- `scripts/termux/run-latest.zsh` — newest matching script from
  Downloads, step-split logs.
- `scripts/termux/resume-download.zsh` — multi-part download with
  probe, per-part md5 gates, assembled sha256 gate.
- `templates/termux-idempotent-installer.zsh` and
  `templates/termux-gradle-build.sh` — installer/build skeletons
  (wake-lock, noexec refusal, cache/retry, warm markers).

## Evidence

- `zsh -n` / `sh -n` / `bash -n` clean; `--help` works.
- resume-download exercised end-to-end against local `file://` parts:
  probe order, assembly, checksum gates, idempotent re-run,
  HTML-error-page abort.
- The patterns (step headers, wake-lock, Downloads locations,
  no-`/tmp`, no-`/usr/bin/env`) come from scripts that did run on a
  device in earlier, project-specific form — but the generalized
  published copies are not byte-identical to those.

## Verify recipe

1. Copy each script to the device exactly as a user would (Downloads
   import, filename preserved).
2. run-latest: run a dummy multi-step script; confirm log split +
   summary land back in Downloads.
3. resume-download: small real multi-part file over the network;
   interrupt once mid-part and confirm resume + gates.
4. Templates: dry-run the installer skeleton; run the Gradle skeleton
   against a trivial project; confirm wake-lock release on failure.
5. Record Termux/Android versions and any flag differences
   (`curl`, `md5sum`/`sha256sum`, `termux-wake-lock` availability).

## Risks

- Termux tool flags differ from desktop GNU tools; a flag verified
  on the VM may not exist or behave differently on device.
- Storage paths/permissions (scoped storage, noexec mounts) vary by
  Android version and vendor.
- Wake-lock and background-kill behaviour can silently truncate
  long runs; heartbeat logs are the detection mechanism.
- A failed package install mid-template can leave a half-configured
  environment; templates must stay idempotent and resumable.
