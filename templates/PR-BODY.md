## What

<One or two sentences: what this change does and why. Link queue ids,
e.g. "Closes s101, s102.">

## Prediction vs actual

- Predicted: <median estimate + range, recorded before starting>
- Actual: <wall/active time; variance ratio; one-line explanation>
<!-- Label retroactive estimates as retroactive. -->

## Verification

- [ ] Required CI checks green on final head (advisory checks labelled)
- [ ] Tests: <count passing; new tests added for this change>
- [ ] Benchmarks (if any): <numbers with [machine + threads] labels;
      baseline measured same machine/conditions; no cross-machine claims>
- [ ] Downloads (if any): hash-verified, versions pinned, hashes recorded
- [ ] No tests/proofs weakened to pass
- [ ] Real-target check: <done, with evidence | outstanding: list items>
- [ ] Post-merge: <how main/live result will be verified>

## Notes for reviewers / next agent

- <Settled decisions this relies on, with DECISIONS.md dates>
- <Gotchas, fences, follow-up queue ids>
- <What was deliberately not done (non-goals)>
