---
name: benchmark-comparison-truth
description: "Use for any speed benchmark or correctness comparison against a reference such as ggml or llama.cpp, perplexity or logit gates, fair bench claims, or deciding whether a gap is real, numerics, or measurement error"
metadata:
  version: "1.0.0"
---

# Benchmark and Comparison Truth

## Label every number with its machine

- Tag every speed number with the machine and thread count that produced it, in the same line as the number. A bare tok/s figure answers neither where it ran nor what it transfers to.
- Keep the tags distinct and never merge them. A VM, a hosted notebook runtime, a CI runner, a phone, and the user's PC are different races, so a runner number proves a build or a gate and never serves as comparison hardware against a VM or phone number.
- State what the number does not transfer to. A quota-limited VM result does not predict the user's PC or phone, and saying so beside the number prevents a fair local ratio from becoming a false claim about their hardware.
- Correct a flattering number as soon as it collapses. When an interleaved rerun shows the reference was slowed by contention or steal, report the corrected ratio in the same status slot and retire the earlier claim explicitly instead of letting it linger in docs or board rows.

## Make the comparison fair before quoting it

- Run both sides on the same machine before calling a comparison done. A cross-machine pair can point at a gap, but it cannot settle one, so rerun one side on the other side's machine and label which run replaced which.
- Interleave the two sides in one quiet window with the same model, quant, prompt, context depth, and thread count. Sequential blocks under changing load manufacture gaps and hide real ones.
- Pin one reference build and use it everywhere. When a restore pack pins a source commit while every fair bench used a prebuilt release, pick one, verify its hash, retire the other pin in writing, and update every doc and row that named it.
- Prefer the official prebuilt reference over building it from source when a prebuilt exists. A source build can die under load and drift from the standard configuration; the prebuilt tarball with a verified hash is usually the faster and more standard reference.
- Record the reference configuration beside the result, including backend, cache precision, and thread count. A reference run at a different precision or backend is a different reference, not a second opinion on the same one.

## Verify the procedure actually runs

- Run the documented procedure exactly as written before marking its row done. A procedure another agent cannot execute is a failed deliverable even when its conclusion is right.
- Check the tool's own input rules against the fixture. A common failure: a perplexity procedure scores a short text the tool refuses, because it needs at least twice the context length in tokens and scores only the second half of each chunk — so the written claim about which tokens were scored is wrong in both directions.
- Write a small raw-output scorer when the stock tool cannot score the fixture honestly. Comparing raw logits or ids directly beats bending a perplexity tool past what it measures.
- Keep the failing command and its refusal in the doc when a route is retired. The next agent should learn why the route is closed from the evidence, not rediscover it.

## Set gates from the reference's own spread

- Measure the reference against itself before setting pass limits. Vary one legitimate reference setting, such as cache precision, and record how far perplexity, logits, and greedy output move on the same model and prompts.
- Set misalignment limits outside that measured spread, never inside it. Limits tighter than the reference's own variation call ordinary numerics a bug — for example when a perplexity delta limit sits below the movement one cache setting alone produces.
- Treat a greedy split at an exact near-tie as numerics when prompt ids match. A split only signals misalignment when the prompt ids differ or the divergence happens at a large top-two gap, and the split position alone proves nothing.
- Report agreement in counts with their denominators, such as top-one matches out of prompts and common prefix lengths per prompt. A verdict of "numerics only" or "misaligned" must show the counts that carry it.
- Update the docs and the board rows together when a gate changes. A corrected limit in one file and the old limit in the row note guarantees the next agent re-litigates it.

## Tools

Use whatever benchmarking, CI, and compute connectors your platform provides. For related guidance, see the sibling skills in this repo (for example `ci-environment-parity` for runner-versus-local differences and `ephemeral-remote-compute` for hosted-runtime runs); substitute your platform's skill search if it has one.

## Alternatives for better results

- Bench on the user's real target hardware when the question is about their machine, and label every earlier VM or runner number as a proxy until then.
- Add a second reference configuration as a deliberate data point when backend noise is the question, and keep it labelled as its own configuration rather than averaging it into the main comparison.
