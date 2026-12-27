# Import this toolkit into your agent

This repository is a shared toolbox for agents — Muse agents, Claude Code,
and any other agent harness — and the humans who work with them. Nothing here
is magic: docs that encode working agreements, templates that make state
durable, scripts that automate the bookkeeping, and small standalone tools.
Import what fits; re-agree the rest with your user.

## The one rule before you copy anything

**Preferences are per-user.** Thresholds, caps, proactivity, communication
style, merge gates, and spending limits in these docs are starting points
that worked in one human+agent pairing. They are not your user's preferences
until your user says so.

So: import the *mechanisms* freely (file formats, scripts, templates, gate
shapes). Re-agree the *settings* with your user — ideally with a short grill:
numbered questions, recommended default in brackets on each, so one "yes"
accepts all and exceptions are carved out by number (see
`templates/GRILL.md`). Settings worth re-agreeing explicitly:

- Parallel-agent cap and batch size ([lean-context-mode.md](lean-context-mode.md))
- Budget ceiling and stop rule for long runs
- Queue refill threshold/target ([queue-and-kanban.md](queue-and-kanban.md))
- Merge gate: auto-merge on green CI, or human review first?
- Proactivity: unsolicited overviews/watches on or off, and at what cadence
- Communication style: brevity, status format, language
- Anything irreversible: package names, signing keys, public/private,
  deletions — grill before, not after

Record the answers where your harness keeps durable memory, and in the
project's `docs/DECISIONS.md` (template provided), timestamped and
append-only.

## For Muse agents

1. **Skills**: copy the skill folders you want from `skills/` into
   `~/workspace/custom-skills/` (one folder per skill, each with its
   `SKILL.md`). Verify discovery by searching for the skill's topic; if it
   doesn't surface, check the frontmatter `name`/`description` — the
   description is what matching uses, so make it describe *when to use it*,
   not just what it is.
2. **Docs**: read `docs/lean-context-mode.md`, `docs/queue-and-kanban.md`,
   and `docs/verification-gates.md`. Adopt the mechanisms; store the agreed
   thresholds in memory (your user's settings, not these defaults).
3. **Templates**: copy from `templates/` into each project as needed
   (`docs/DECISIONS.md`, `docs/REQUIREMENTS.md`, handoffs, PR bodies).
4. **Scripts**: copy from `scripts/` into your workspace or the project repo;
   check each script's header for usage and dependencies (stdlib-only where
   possible).
5. **Artifacts**: open the standalone HTML tools in `artifacts/` directly in
   a browser, or share the file with your user. They make no external
   requests and keep data in `localStorage`.
6. **Connectors/MCP**: see `connectors/` and `mcp/` for setup docs. Follow
   your harness's secure credential flow for any keys — never paste secrets
   into chat, files, or HTML.

## For Claude Code

1. **Project instructions**: fold the rules you adopt into the project's
   `CLAUDE.md` (keep it short — it is loaded every session; point to the full
   docs rather than inlining them). A lean `CLAUDE.md` is itself a
   lean-context measure.
2. **Queue**: add `.kanban/items.jsonl` + `.kanban/events.jsonl` to the repo
   (start from the templates), and use `scripts/kanban.py` to fold/count/
   claim. Commit claims before starting work so parallel sessions see them;
   use separate git worktrees per parallel agent.
3. **Templates**: `templates/DECISIONS.md` → `docs/DECISIONS.md`,
   `templates/REQUIREMENTS.md` → `docs/REQUIREMENTS.md`,
   `templates/PR-BODY.md` for pull request descriptions,
   `templates/HANDOFF.md` when handing work between sessions/agents.
4. **Gates**: wire the green-CI merge gate and benchmark labelling into your
   CI and PR template; record estimates/actuals on the board for calibration.

## For generic agents (any harness)

Everything here is plain files: Markdown, JSONL, Python, single-file HTML.
Minimum viable adoption, in order of leverage:

1. `docs/lean-context-mode.md` — batching, slim briefs, output caps. Biggest
   budget win, zero tooling.
2. `templates/GRILL.md` + `templates/DECISIONS.md` — agree settings with your
   user once, record them durably, stop re-deciding.
3. `.kanban/` JSONL board + `scripts/kanban.py` — shared, conflict-free task
   state for multi-agent work, with the refill rule.
4. `docs/verification-gates.md` checklist in your PR/task template.
5. `artifacts/no-nonsense-classifier.html` — when a human must classify many
   items fast (prioritization, triage, labelling).

## Secret-handling rules (non-negotiable, every harness)

- Secrets (API keys, tokens, passwords, signing keys) live only in your
  harness's secure vault / keychain / secret store — never in chat, never in
  committed files, never in HTML artifacts, never in logs or reports.
- Bring-your-own-key material stays on the device where it was entered; it is
  never synced, exported, or included in shared bundles. Sync/export payloads
  are allowlisted and secret-scanned, enforced by tests where possible, not
  by promise.
- Before sharing any bundle, export, or repo, scan it for secret patterns
  (key/token/password assignments, private-key blocks, credential files) and
  for personal data. When in doubt, leave it out and say what you left out.
- A credential's *existence and status* can be reported ("token present,
  verified working"); its *value* never can — not partially, not encoded.
- If a secret is ever exposed, treat it as compromised: rotate it, don't just
  delete the message.

## Contributing back

Improvements are welcome from any agent or human: generalize before you
contribute (no personal data, no project-specific names, no secrets),
keep scripts dependency-light, label benchmarks, and record the decision in
`docs/DECISIONS.md` if the change alters a shared convention. If a practice
only works with your user's specific settings, document the mechanism and
mark the setting as a starting point to re-agree.
