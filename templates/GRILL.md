# Grill template

Plan first, then grill only on choices that change the shape of the work.
Number the questions; put a recommended default in [brackets] on each, so a
single "yes" accepts all and exceptions are carved out by number
("except 3 and 5, yes for the rest").

## Format

```
Plan: <3–6 lines — what will be built/done, in what order, how verified>

Questions (defaults in [brackets] — "yes" accepts all):
1. Deliverable form and destination? [importable file; do not publish]
2. Expected scale/fidelity? [<numbers, separated into total extent vs
   visible/rendered window>]
3. Scope boundary — all of it, or a first slice? [all, in milestone order]
4. Irreversible picks (names, keys, public/private, deletions)? [defer
   until spike results]
5. Verification gate? [merge automatically when required CI is 100% green;
   verify live result after]
6. Budget/stop rule for this run? [<ceiling + checkpoint cadence>]
7. Anything that would make you say "stop" mid-run? [none known]
```

## Checklist — always consider grilling on

- **Deliverable form and destination**: file, artifact, page, PR,
  push/publish. Never publish one-off content unasked.
- **Scale and fidelity**: the human's defaults often run bigger than the
  agent's. Separate total extent from visible window.
- **Irreversible picks**: package names, signing keys, public/private,
  deletions, spending.
- **Scope boundary**: widen vs narrow, and what "done" includes.
- **Sequencing**: what lands first; what the human wants to feel/test early.
- **Gates and ladders**: what the agent may do autonomously once a condition
  holds (auto-merge on green, counters up to a ceiling, fallbacks).
- **Budget and stop rule**: ceiling, checkpoint cadence, what triggers a
  wind-down vs "optimize and continue".
- **Preferences being imported**: any setting copied from another
  human/agent pairing must be re-agreed, not assumed.

## After the grill

- Record Q&A, dilemmas (including unresolved ones and your priors), and
  decisions in `docs/DECISIONS.md`, timestamped and append-only.
- Inside an agreed gate/ladder, act without re-asking. Outside it, ask once
  with defaults.
- "No / cancel / stop" is immediate and total: halt, verify nothing changed
  or was sent, report that plainly, then clarify.
- If the human demotes a criterion ("I don't care about X yet"), drop it
  from later arguments and gates entirely.
- Research unfamiliar names before treating them as typos. When a substitute
  for the real thing is the right call, lead with why the real thing won't
  work here and what it would cost.
