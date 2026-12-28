# Skills

Reusable agent skills: short, trigger-first playbooks (`SKILL.md` with `name` + `description` frontmatter) that any Muse or general coding/chat agent can load. Each was distilled from real working history, then generalized — no personal data, and every preference-shaped rule is marked as something to re-agree with your user.

## Index

| Skill | When to use | Summary |
|---|---|---|
| [plan-grill-defaults](plan-grill-defaults/SKILL.md) | Starting any non-trivial task; unsure about scope, form, scale | Plan first, grill only shape-changing choices, numbered questions with bracketed defaults so one short reply accepts all |
| [communication-proactivity-limits](communication-proactivity-limits/SKILL.md) | Status reports, proactive updates, watches/loops, acting for the user | Brevity with evidence, batch silence, verify before claiming, respect agreed proactivity limits |
| [parallel-waves-and-estimation](parallel-waves-and-estimation/SKILL.md) | Large tasks, subagent staffing, duration estimates, shipping gates | Parallel streams with one coordinator; pre-registered estimates, logged actuals, Bayesian calibration; act inside agreed gates |
| [felt-first-iteration](felt-first-iteration/SKILL.md) | Anything the user touches/sees/installs; bug reports; device decisions | Order fixes by what the user feels, ship a testable build every release, decide by spike on the real device |
| [no-nonsense-decision-tools](no-nonsense-decision-tools/SKILL.md) | Building classification/prioritization/approval tools or prompts | Batches of ~20, pre-selected proposals, one-tap confirm, wired to execution; no decorative friction |
| [persistence-research-spikes](persistence-research-spikes/SKILL.md) | Remembering, decision logs, research questions, dependency choices | Write the prior down, test it, append the result; reversible seams; secrets/BYOK hygiene |
| [software-project-delivery](software-project-delivery/SKILL.md) | Coding, migration, CI, and release work in a repository | End-to-end delivery: grill, parallel workstreams, estimation loop, enforced code disciplines, verified deploys |
| [marketplace-haggle-ladder](marketplace-haggle-ladder/SKILL.md) | Buying used goods when the user pre-authorizes negotiation | Haggle autonomously inside a pre-approved price ladder with fallbacks; prove the send path before promising a time |
| [skill-create](skill-create/SKILL.md) | Generating a skill from a repo / extracting patterns from git history | Measure conventions from commits, generate a guarded, validated `SKILL.md` (adapted from ECC) |
| [benchmark-comparison-truth](benchmark-comparison-truth/SKILL.md) | Speed benchmarks, correctness comparisons vs a reference, perplexity/logit gates | Label every number with machine+threads, same-machine interleaved comparisons, gates set from the reference's own spread |
| [ci-environment-parity](ci-environment-parity/SKILL.md) | CI fails but local passes; before pushing CI-sensitive changes | Pin versions to CI, reproduce under CI's exact versions, tarball exec-bit/repo-format losses |
| [live-deploy-version-truth](live-deploy-version-truth/SKILL.md) | Shipping a PWA/web app or its localhost companion | "Done" = deployed + live version string verified; one version source, service-worker cache reality, companion sync |
| [testing-vitest-e2e-perf](testing-vitest-e2e-perf/SKILL.md) | Adding/running unit, integration, e2e, perf, regression tests | Vitest-first layers, mock at the boundary, measured perf budgets, named regression test per bug |
| [ui-color-audit](ui-color-audit/SKILL.md) | Building, restyling, or reviewing a UI's colors | Exact token pairs judged against WCAG 2 + APCA; MCP routes labelled unverified, local computation fallback |
| [long-job-heartbeat-checkpoint-logs](long-job-heartbeat-checkpoint-logs/SKILL.md) | Any job that runs minutes on phone/browser | Timer-driven heartbeat, checkpoint + auto-resume, cancel semantics, log-export fallbacks that never fail silently |
| [model-registry-engine-routing](model-registry-engine-routing/SKILL.md) | App routes model ids to multiple engines/backends | One registry as source of truth, explicit id→engine dispatch, unknown ids fail loud, catalog/license honesty |
| [ephemeral-remote-compute](ephemeral-remote-compute/SKILL.md) | Colab/ephemeral notebook runtimes, expensive build caches, large artifacts | Checkpoint + prove resume, idempotent paste-in cells, hashed transfers, connect without widening credential access |
| [repo-cloning](repo-cloning/SKILL.md) | Cloning a repository | Example agreement: gix, default branch only first, restore fetch refspec, fetch other branches later |
| [termux-on-device-work](termux-on-device-work/SKILL.md) | Commands/scripts for Termux on an Android phone; on-device builds/benchmarks | Preflight the real device, budget memory, pin backends, verify artifacts, labelled handovers |
| [termux-python-native-deps](termux-python-native-deps/SKILL.md) | Python ML/audio dependencies in Termux | No PyPI Android wheels: Termux packages + uv system-site venv, `--no-deps` one-by-one, stubbing, no phone source compiles |
| [multi-agent-coordination](multi-agent-coordination/SKILL.md) | Several agents share one board/repo/queue; handoffs and relayed questions | Claim-first rows, never edit others' claims, fresh superseding handoff packets, ground-truth relay answers, reconcile on publish |
| [hypothesis-driven-experiments](hypothesis-driven-experiments/SKILL.md) | Benchmarks/experiments/spikes whose result decides something | Pre-register ## Hypotheses with pass lines, ## Hypotheses checked after, failed hypothesis is a finding, not done without the checked section |
| [codegraph-language-support](codegraph-language-support/SKILL.md) | CodeGraph cannot index a language; adding a tree-sitter language/extractor | Measure the extension-remap baseline first, pin grammar + wasm reproducibly, telemetry off, corpus recall vs ground truth, shard the full suite in fork Actions when upstream has no PR CI |

## Install

### Muse

Copy the skill folder(s) into your custom-skills directory:

```bash
cp -r skills/<skill-name> ~/workspace/custom-skills/
```

Muse discovers `~/workspace/custom-skills/<skill-name>/SKILL.md` automatically; the frontmatter `description` decides when it triggers.

### Claude Code / other agents

- **Claude Code:** copy the folder into your skills directory (e.g. `.claude/skills/<skill-name>/SKILL.md` in a project, or your user-level skills dir), keeping the folder name equal to the frontmatter `name`.
- **Any other agent:** paste the body of `SKILL.md` (below the frontmatter) into the agent's system prompt / instructions file, or point the agent at the file and tell it to follow the skill when the `description` matches the task. The skills are plain Markdown with no platform-specific tool calls; where a skill mentions connectors or skill search, substitute your platform's equivalents.

## Personalize before relying on them

These skills encode working preferences that happened to suit one user. Before treating any preference-shaped rule as standing instruction, re-agree it with your user — in particular:

- shorthand (e.g. `y` = yes, `.` = continue, `remember` = save to memory) — proposed in the skills as an example table, not a universal rule;
- proactivity level and reporting cadence;
- default subagent counts and batch sizes;
- toolchain and code disciplines (TypeScript/oxlint/knip specifics in `software-project-delivery` are an example set);
- timing/observance constraints for contacting third parties, and negotiation ceilings/ladders (always per-deal).

The non-preference substance — verify before claiming, batch silence, pre-register estimates, preserve the user's answers, prove the send path — transfers as-is.
