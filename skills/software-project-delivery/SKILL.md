---
name: software-project-delivery
description: "Use when planning, staffing, estimating, building, verifying, and shipping a software project in parallel workstreams — coding, migration, CI, and release work in a repository"
metadata:
  version: "1.0.0"
---

# Software Project Delivery

The workflow below is general; the specific toolchain and code disciplines (TypeScript strictness, oxlint, knip, file-size caps) are one worked example — agree the equivalents with the user and the project before enforcing them.

## Plan and record before building

- Read the repository first, including its README, handoff and decision docs, package manifest and CI config, before proposing a stack or estimating anything.

- Search the web for any unfamiliar tool, package or product name the user gives before treating it as a typo or substituting a better known alternative. Report what the search found and let the user correct the name.

- Follow the toolchain and coding preferences saved in memory and in the project files instead of defaulting to the most common option. When the user demotes a criterion such as bundle size, drop it from later arguments and gates instead of citing it as a supporting reason.

- Present a short plan, then grill the user only on choices that change the shape of the work. Number the questions and put a recommended default in brackets on each one, so a single yes accepts all of them and exceptions can be carved out by number.

- Pin down expected scale and fidelity in the grill, not after delivery. Separate total extent from the visible or rendered window, and agree counts, detail level for textures, animation and feedback, and the performance target on the real device. A prototype default is not a specification.

- Treat the deliverable form and destination as a grill choice too. A one-off visualization, document or data file defaults to an importable artifact the user can open in their own app, and pushing or publishing it to a repository, site or release needs its own yes. When the user says no, cancel or stop, halt at once, verify nothing changed or was sent, report that plainly, and only then ask what they meant instead.

- Build tools the user decides with for speed. Show one batch at a time at the size the user sets, pre-select the proposed answer, offer tap choices with one confirm action, and show progress and counts only. Skip drag interactions and decorative layout, preserve answers already given when rebuilding, and verify the saved count before and after.

- When the user reports what they feel in their hands, such as flicker, movement, sound, feedback or ugly status indicators, reorder the wave to that felt list ahead of planned correctness work they cannot feel. Say what moved and what parked, with a guard so parked work cannot silently harm data, instead of defending the planned order.

- Keep promised tests and spikes visible in the plan with their own slot. A promised test deliverable does not slip silently behind newer feature waves, and status names it as outstanding until the user has it.

- Write the user's requirements into a file in the project with timestamps, and keep questions, dilemmas, priors and decisions from both sides in an append-only decision log. Record an open dilemma as open instead of silently resolving it.

- Prefer generic, reversible seams such as ports and adapters around renderers, storage, input and external services, so a component choice can be changed later without a rewrite.

## Staff parallel workstreams

- Split the work into independent streams with disjoint files and give each stream its own git worktree and branch. Staff to the subagent count the user prefers in memory, and name one coordinator to integrate, resolve conflicts and run the full test suite.

- Brief each subagent with the outcome, the files it owns, the files it must not touch, the agreed decisions that bind it and the verification it must run. Pass the user's actual authorization and its limits, and nothing wider.

- Integrate seams, not just branches. The coordinator exercises each cross-stream path end to end in the assembled app, from producer through display to export, and searches the merged diff for stubs and placeholder wiring a stream left for another stream. Stream-level tests passing does not prove the data each stream produces reaches the stream that consumes it.

- Commit in logical chunks as work lands and push along the way when the user has authorized pushing. Keep a formatting or migration sweep in its own commit so review stays readable.

- Avoid destructive commands such as recursive deletes without a dry run or a check of the consequences first, and show what will be removed before removing it.

## Estimate, then learn from the actual

- Pre-register a prediction before starting each task, with a median and a p10 to p90 range, the hypothesis behind it and the task class it belongs to. Never invent a prior after the fact for work already done, and label retrospective actuals as retrospective.

- Log the actual wall clock and active minutes when the task ends, with a variance category and one improvement action. Keep the log where the user can see it, such as a live kanban, and update it whenever a status or field changes.

- Estimate integration separately from stream work. Give conflict resolution, rebasing onto a moved main, CI waits and staging verification evidence their own prediction instead of hiding that phase inside the streams, which finish faster than integration does.

- Update a per-class lognormal multiplier with Bayesian updating as observations accumulate, and quote the model-adjusted prediction rather than the raw estimate. Parallel subagent work usually finishes far faster than a serial estimate suggests, so let the multiplier say so instead of padding by feel.

- Quote a clock time as well as a duration when the user asks when work finishes, and restate the finish time in the same message that accepts scope added mid-flight. A prediction made before the addition no longer describes the wave the user is waiting on.

- When reconciling the board or log with repository reality, query the remote branch head directly on every run, through the provider API or `git ls-remote`. A local remote-tracking ref only proves the last fetch, and filesystem modification times only prove local activity, so either one alone misses commits that landed on the remote without touching this machine.

- If local git inspection is blocked or unavailable, use the provider API route before declaring the sync partial. When no route can verify the remote head, record the sync as partial with the last verified head and when it was verified, report that gap once, and stay silent on identical repeats until verification resumes, the state changes or the user answers a pending choice. Never present a partial sync as no material change.

## Code disciplines (enforce in skill, hooks, and lint)

- Every discipline below must exist in three layers where feasible: this skill (judgment), git hooks (pre-commit/pre-push gates), and oxlint rules (machine enforcement). A rule that only lives in prose decays. A rule that only lives in lint gets gamed. When adding a discipline, add it to all three and record it in the project decision log.

- TypeScript strictest typing. Nonos: excessive `?` optionals masking invariants, `any`, `as` casts, non-null `!`, excessive `?.`/`??` null-escaping. Model absence explicitly (discriminated unions, result types) instead of escaping it.

- Files at most 150 lines, split for cohesion with documented exceptions. Keep tiny functions, one level of abstraction, few parameters (parameter object past ~3).

- Indicative (intention-revealing) names: no cryptic abbreviations, no generic buckets (data/manager/helper/process), booleans as predicates, functions as verbs, units in names where ambiguous, one term per concept across code and docs.

- Constructors used well: explicit dependency injection, invariants established at birth, readonly/private fields, no side effects, async work, DOM access, storage access or global access inside, no two-phase init or dead placeholder initializers. A class with no invariant or lifecycle becomes a function plus a state record. `this`-heavy god-objects are a smell.

- Config lives in config: tunables, thresholds, seeds, timings in named, grouped, derived constants. No magic numbers or strings. Identifiers (modes, states, events, storage keys, entity ids) are const objects plus union types or registries, never scattered stringly-typed comparisons. Legitimate 0/1/indices/local math are not magic.

- No globals. Inject dependencies and context. DOM manipulation only at true seams (canvas mount, pointer lock, fullscreen, export) behind adapters. The UI framework owns the DOM.

- Explicit state machines where transitions are implicit (session lifecycle, save/load, pointer lock, entity AI). Use small typed FSMs over boolean soup, and require transition tests. Evaluate libraries (XState, Redux/Zustand, TypeORM, etc.) for fit with evidence. Never add by default.

- SOLID, DRY, YAGNI verified, not asserted: ports/factories only where a real second implementation or test seam exists. Delete ceremonial abstraction.

- Async correctness: no floating promises, cancellation and error paths owned, races and lifecycle disposal handled. Type-aware lint must actually be on.

- Dead code verified with knip (config, script, hook/CI gate). List removals dry-run style before deleting.

- Comments verified truthful and consistent with code and docs. Docs live in docs, not comments. In-code comments only for local why, invariants, and safety constraints code cannot express. Encode claimed guarantees in types and tests.

- Hooks: pre-commit runs format check, type-aware lint, knip, and fast tests on the change. Pre-push runs the full check plus build. Hooks are committed in the repo (native `.githooks` or equivalent), installed by a documented setup step, and mirrored in CI so bypassing locally does not bypass the gate.

- Oxlint rules encode the machine-checkable subset: no any/as/non-null, floating promises, magic numbers (tuned ignores), file/function size and complexity caps, naming conventions, restricted globals/DOM access outside seams, import boundaries between layers. Every disabled rule carries a narrow, justified exception in the decision log.

## Integrate external providers honestly

- Degrade on the error class, not on one provider's message text. When a provider rejects a structured request with a client error, walk the agreed fallbacks such as strict schema, then looser structured output, then prompt only, because a generic provider message will not match a pattern written for another provider.

- Preserve the provider's structured error detail, redacted of secrets, and show it with a retry action. Dropping error metadata turns a diagnosable rejection into a dead end, and cache the learned working mode per provider and model so the failure is not paid for on every call.

- Count usage and cost from the response the provider actually returned, including on failed and truncated turns, and verify the counters move in the real flow. A feature that spends the user's own API tokens without counting them is a bug even when the answer renders.

- Make fallback and configuration state visible where the user works, not buried in settings. If a decision or provider path is unconfigured and a heuristic fallback is running, say so in place, and offer one tap to reuse a key the user already configured for a sibling provider plus a test action that proves it.

- Keep timeout budgets coherent across layers. An inner deadline shorter than the outer proxy or native call aborts work that would have succeeded, so set each layer from one budget, show progress with cancel and retry, and cache catalog and model lists with a stale label plus a built-in shortlist. A configured key with no model chosen is a dead end, so preselect a sane model instead of blocking first use on a fetch.

- Spend repair budget deterministically first. Salvage malformed structured output, drop or retarget unknown references and shrink the repair prompt before paying for another model call, cap each turn by time, tokens and cost with a non-convergence stop, and never retry an identical request after a length or truncation finish. Label any model recommendation or evaluation seed unverified until it has run against a live key.

## Verify access, CI and the live result

- Preflight credentials against the files the branch actually touches before the first push. Account level permission and a successful identity read do not prove token write scope, and workflow files, releases and release asset uploads each need their own permission on top of contents write.

- Name the exact missing permission and the manual step only the user can do when access fails, then re-run immediately when the user says it is fixed. Check what a failed push already created before retrying, so a retry does not duplicate branches or pull requests.

- Preflight every deploy gate up front before promising a live link or a time. Confirm the repository exists or the credential can create it, the credential covers that repository, hosting can be enabled by someone, and the local history format and pinned action versions match what the host expects. For an installable build, also confirm signing key custody and backup, since a locally re-signed build upgrades in place only while that keystore survives. Surface every manual step known at preflight in one list instead of discovering them one failure at a time.

- Compile the native shell early when a wave adds a native plugin, permission or manifest change. Make the native CI build a first integration checkpoint rather than a step after the web suite goes green, because web tests cannot catch plugin manifest fields, unresolved native API symbols or missing runtime permission declarations.

- Merge only inside the gate the user agreed, such as a milestone done plus CI fully green. Label advisory checks as advisory, and never report a gate as green while a required check is still running, skipped or failing.

- Ask only when the next step falls outside a gate or ladder the user already agreed.

- Verify the deployed result after merge by fetching the live URL and checking both the status and the content. A green build job does not prove the deploy step ran or that hosting was enabled.

- Test on the real target when the user has one, such as their phone or browser, and say plainly what remains unverified on real hardware instead of implying emulator or headless results settle it. For a phone target, review screenshots at phone size on the actual flow and check for duplicated headers, navigation overlapping content, clipped controls and labels overflowing their stage. Green CI and a desktop check do not settle a mobile layout.

- Route every export, download and share through one platform save port and prove it in the actual runtime. A web download that works in a browser can silently do nothing inside a mobile WebView with no download manager, so the native path writes to a real location and every export reports visible success with its path or visible failure, never silence. Test the error-card export path itself, since that is where the user reaches for it.

- Guard mobile layout and state mechanically. Run no-horizontal-overflow checks at the real device widths across every screen, remembering that fieldset and other min-content sizing stretches panels past the viewport, hydrate configuration synchronously from one source of truth so first paint cannot show contradictory key or toggle banners, and derive platform labels from the runtime instead of shipping a desktop label inside the phone build.

- Check co-visibility and lazy mounting at phone size too. A panel can pass overflow checks while pushing the primary content off screen, and a lazy-mount or visibility gate rooted on the wrong ancestor never fires for a target below the fold, so test it inside the real scroll container.

- Test persistence as a round trip, not a first load. For any save format, world size or storage migration, prove migrate, then save, then reload, then enter a second time, with a backup taken before migration and a recovery path for saves already broken by an earlier build. Warn plainly about anything dropped, clamped or truncated by the new bounds instead of dropping it silently, and check exported metrics and logs field by field so unavailable values mean truly unavailable, not unbound.

- Ship a testable build with every release when the user tests on a device. Keep the same package and signing for throwaway test builds so each version upgrades in place, version the file, and say in the delivery report where the build is and how to install or check it. A release the user cannot run is not yet delivered to them.

- Keep the install version code monotonic across every build ever handed to the user, including spikes and parallel waves that shipped out of order. Check the highest code already shipped before numbering the next build, because a lower code cannot upgrade in place even when its version name is newer, and name any earlier build the user should skip.

## Report status

- Lead with what landed, what is verified, what is blocked and what is next, with numbers tied to evidence such as tests passing, CI state, commit hashes and predicted versus actual minutes.

- When something fails, say exactly what failed, what was already tried and what would unblock it. Own a misread in one line, fix it and move on.

- Define jargon on first use in a report, such as what a spike is and what decision it feeds. Do not assume the user tracked every artifact, file or check delivered earlier.

- Never leave a project silently idle at a decision point. Surface the pending grill or blocker without waiting to be asked, cover every active project when reporting status, and sequence an approved next phase to start as soon as the phase before it lands so no gap opens between them.

## Tools

Use whatever repository, CI, and deployment connectors your platform provides (official MCP servers, provider APIs, or a personal access token through secure storage). Verify write scope against the files the branch actually touches before relying on any of them.

## Alternatives for better results


- Spike competing approaches in throwaway builds on the real device before committing to one, when the choice is hard to reverse and cheap to test.

- Research a library or engine choice with pros and cons before recommending it, and record the losing options and why they lost in the decision log.

- Break a large wave into milestones that each end in a verified, merged state, so progress survives an interruption at any point.
