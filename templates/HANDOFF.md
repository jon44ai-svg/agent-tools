# Handoff — <from agent> → <to agent> (YYYY-MM-DD HH:MM TZ)

Agent-to-agent handoff. Goal: the receiving agent can act without
re-exploring, re-deciding settled choices, or re-verifying verified results.
Keep it slim (see docs/lean-context-mode.md): facts and pointers, not a
transcript dump. No secrets, no personal data — reference where credentials
live in the secure vault, never their values.

## Task

- What: <one or two sentences>
- Queue ids: <e.g. s101–s105, already claimed by <owner> / unassigned>
- Acceptance: <exact criteria, including verification method>
- Non-goals: <what explicitly not to do>

## State

- Repo/branch/commit: <repo @ branch, short SHA; worktree path if any>
- Board: <todo/doing/done counts at handoff; refill needed? yes/no>
- Budget: <usage so far in current window; stop rule agreed with the human>
- Verified so far: <checks run, with evidence — CI state, test counts,
  benchmark labels [machine + threads]>
- Unverified / outstanding: <what still needs real-target or human checks>

## Settled decisions (do not re-litigate)

- <decision> — <one-line rationale> (see docs/DECISIONS.md <date>)
- <decision> — <one-line rationale>

## Open dilemmas

- <question> — options, current prior, what evidence would settle it

## Gotchas

- <tool/site quirk, fence, or trap the next agent would otherwise rediscover
  the hard way>
- Files to read first: <exact paths, in order>
- Files not to touch: <other agents' claimed rows/files, generated files>

## Next step

<The single next action, and the report format expected back: verdict,
numbers with labels, commit/PR, blockers — ≤300 words.>
