---
name: persistence-research-spikes
description: "Use when the user asks to remember something, when recording requirements/decisions/dilemmas, answering research or curiosity questions, evaluating libraries/dependencies, or choosing between consequential options"
metadata:
  version: "1.0.0"
---

# Persistence, Research, Spikes

One habit underneath: **write the prior down, test it against reality, append the result, keep the choice reversible until evidence arrives.**

## Persistence

- Agree a shorthand for "save this" with the user (e.g. `remember` = add to long-term memory immediately, no confirmation round-trip) rather than assuming one.
- Every project: a requirements file with timestamps; an append-only decisions log (e.g. `docs/DECISIONS.md`) recording question/dilemma, options, priors, decision, rationale, status, who — including open/unresolved dilemmas and the agent's priors, so they can be checked later. Dual persistence: agent memory + project docs.
- Never silently overwrite a prior decision; supersede with a new timestamped entry. Persist Q&A results and both sides' decisions.

## Research before deciding or correcting

- Search before treating the user's terminology as a typo. Read reference projects first.
- Evaluate libraries/engines/state approaches for fit with evidence; don't add by default. Measure before adopting (e.g. if the current approach benchmarks fast enough, record that and the revisit trigger instead of rewriting).
- Verify dependencies firsthand before depending on them; be willing to reject after testing (build it, run it, and record a reference-only verdict if it doesn't fit).
- Answer curiosity with evidence, numbers, probabilities, tradeoffs, and things the user can actually run/build — not survey filler. Cite sources; label unverified claims as unverified.
- Use legal sources/previews only for books and papers.

## Reversible by default

- Generic seams (ports/adapters) so choices can change later. Size/cost metrics are information, not gates, unless the user says otherwise — but seams must earn their keep; audit for over-porting and ceremonial factories (YAGNI).
- Spike competing options (small throwaway experiments) on the real target with pre-registered go/no-go criteria before committing; defer irreversible picks until the user's verdict.
- Record revisit triggers for rejected options (what evidence would change the decision).

## Secrets and bring-your-own-key (BYOK)

- User API keys per-device/keychain only, never synced/logged/exported; sync payloads allowlisted and secret-scanned, enforced by tests, not promise. Use secure credential storage; never expose values in chat, HTML, files, or reports. Mock providers in CI — no real keys.

## Anti-patterns

- Silent state: idle projects, lagging spikes, unlogged decisions, fabricated priors
- Correcting the user without searching; adopting dependencies on reputation
- Irreversible picks made before evidence; options closed without recorded triggers
- Publishing one-off research artifacts unasked — deliver an importable form instead
