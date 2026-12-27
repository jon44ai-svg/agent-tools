---
name: live-deploy-version-truth
description: "Use when shipping a PWA/web app or its localhost companion — bump one version source, verify the deploy run and the live version string, bust service-worker caches, and keep PWA and companion versions in sync with safe self-update"
metadata:
  version: "1.0.0"
---

# Live Deploy and Version Truth

## The rule

- "Done" means deployed and verified live, never committed, pushed, or CI-green. Agree this definition with the user; until then say exactly which stage it is at: committed / pushed / CI green / deploy running / deploy failed / live verified.
- A green build job is not a green deploy job. Check the deploy workflow run itself (e.g. a GitHub Pages deploy job), by run id, for the exact commit being claimed. See also `ci-environment-parity`.
- HTTP 200 on the live URL proves nothing about version. Fetch the live HTML/bundle and assert the new version string (or bundle hash) is actually served before telling the user to test.

## One version source of truth

- Derive the displayed version from one place (e.g. `package.json` → build-time constant → UI header). Never hand-edit a version string in UI code; a header stuck at an old version while releases ship is the classic failure.
- Bump the version on every user-visible change, and enforce it in CI: fail the build when source/companion/public paths change without a version change. Forgotten bumps recur until a CI guard exists; do not rely on memory.
- The same version feeds: UI header, service-worker cache name, companion `VERSION` file, and release notes. If any surface can disagree, it eventually will, on the user's phone, during debugging.

## Service-worker cache reality

- Assume the user's installed PWA is serving a stale bundle until proven otherwise. Version is baked into the JS bundle; a successful deploy does not update an open/installed PWA by itself.
- Ship an update path from v1: network-first shell or versioned cache name, `skipWaiting`/`clients.claim` or an explicit "update ready — Reload" banner, and the version visible in the UI so the user can report what they are actually running.
- When the user reports a bug in a version where it was "already fixed", first hypothesis is stale service worker / deploy lag, not user error. Ask for the version shown in their screenshot/header before re-diagnosing; repeated "still broken" rounds are often stale bundles.
- Never mix new JS with old CSS/assets: cache the shell atomically per version, or version every asset URL.

## Companion version sync

- A localhost companion is a second deployed artifact with its own lag. It must report its version (`/health`, `/capabilities`), the PWA must display it, and there must be an update check (`current` vs `latest`, update command) — otherwise fixes keep being "done" server-side but absent on the phone.
- Self-update must actually restart the running process. Downloading new code while the old server stays healthy and keeps serving is a silent no-op.
- Never self-update mid-job. Check for an active job/build first; queue the update or refuse with a clear message.
- On version skew, the PWA says so in plain words with the exact update command, instead of failing with a downstream engine error.

## Release cadence guard

- If releases land faster than deploy + service-worker propagation + the user's testing, the user tests stale builds and every report is ambiguous. Consolidate fixes, wait for deploy verification, and label every handover with project, version, and what the user should see on screen.
- Before asking the user to retest, state: version they should see, where it is displayed, and the reload/update step needed to get it.

## Verification checklist before saying done

1. Deploy run for this commit: completed/success (run id recorded).
2. Live URL fetched; new version string found in served bundle/HTML.
3. Companion (if changed): version endpoint reports the new version after update, or the update command + expected version print is in the handover.
4. Handover names the on-screen version the user should confirm before testing.

## Tools

Use whatever CI/deploy connectors your platform provides to read the deploy run by id; fetching the live URL and grepping the served bundle for the version string needs no special tool and is the check that counts.
