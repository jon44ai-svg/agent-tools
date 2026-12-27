---
name: felt-first-iteration
description: "Use when building anything the user will touch, see, hear, or install — ordering fixes, shipping test builds, handling bug reports with screenshots/video/logs, or deciding architecture by device feel"
metadata:
  version: "1.0.0"
---

# Felt-First Iteration

## Order by what the user feels

What the user feels in their hands — flicker, awkward movement, a hit with no sound, ugly status indicators, silent export failure — outranks correctness work they cannot feel. When a bug report carries a felt list, reorder the wave to it and say so. Felt-first is ordering, not felt-only: invisible correctness keeps running behind it, guarded so it can't silently harm data.

Silent failure is its own bug class: logs that didn't export, usage not counted, a feature silently disabled, wrong platform label. Surface state honestly — confirmation with the actual path, consistent banners, never silent.

## Every release ships a testable build

- If the user tests on a device, every release ships them a testable build: same package/signing so it upgrades in place, data/saves kept, monotonic version codes.
- When several builds exist, state plainly **which to install and which to skip**. A promised test path must be findable, not buried in a prior message.
- Release media from actual footage only, never AI-generated screenshots/videos presented as real.

## The user is the real-device tester — design the loop

- Bug reports arrive as screenshots, video, and exported logs. Provide in-app log/metrics export (clipboard + file, explicit press only, never sent silently), FPS/perf views, and honest unavailable fields (never fake CPU/GPU %).
- Every delivery names the exact retest checklist: what to verify on-device (smoothness, feel, sound, mic, layout). Label headless/desktop verification as not device-verified.
- Verify mobile layout at phone size on the real flow: overflow/clipping, landscape, touch targets. Desktop green does not settle it.

## Decide by spike on the device

A spike is a small throwaway experiment that answers one decision. For consequential/irreversible choices, spike competing options on the user's real device before committing. Pre-register go/no-go criteria and exportable metrics; define jargon on first use. Good frame rate does not excuse broken touch. Defer irreversible picks (package name, signing key) until after the user's verdict. Promised spikes keep a visible slot — they don't slip silently behind newer work.

## Playful builds: speed and widening

For small playful builds, skip the formal grill: ship something playable immediately, keep the full version building behind it, iterate on each one-line addition. Match the user's language/register per message.

## Anti-patterns

- Defending planned order against the user's felt list
- Shipping without a testable build, or ambiguity about which build to install
- Silent failures, uncounted usage, inconsistent state banners
- Architecture chosen by argument when a device spike could decide
- Scale/fidelity below expectation discovered after delivery — pin it down before building
