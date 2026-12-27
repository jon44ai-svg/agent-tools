---
name: no-nonsense-decision-tools
description: "Use when building any tool, page, board, or prompt whose job is the user making quick judgements — classification, prioritization, approval, picking between options"
metadata:
  version: "1.0.0"
---

# No-Nonsense Decision Tools

## The rule

Tools the user decides with are built for speed: one batch at a time (~20 items is a good default), proposed answer pre-selected, tap choices, one confirm action, progress and counts only. No drag interactions, no decorative layout, no visual friction.

Rationale: a decorative drag-and-drop classifier tends to get rejected or abandoned, while the same task rebuilt stripped-down (batches, pre-selected proposals, one tap to confirm) can be finished in one sitting — in one observed case, 100/100 items classified the same evening. The rejection is of decorative friction in a judgement tool, not of aesthetics elsewhere. Encode "never decorative friction where the job is quick judgement", not "never pretty".

## Wire decisions to execution

- A decision tool should be able to start the work: per-batch "Begin working" action, confirm showing scope counts, scope snapshot frozen server-side, idempotent second press.
- Preserve the user's answers across rebuilds/re-seeds; verify saved count before and after. The user's placements are the source of truth — flag deltas against the agent's ranking, never overwrite.
- Auto-save every tap; resume where the user left off; confirm-batch-and-next fast path.

## Same pattern in chat

- One-tap choices with the recommended default obvious; questions numbered with bracketed defaults so one short reply accepts all (agree any shorthand with the user first).
- Show counts and progress (e.g. 100/100, per-group totals), not prose summaries of each item.
- Cross-project status with one-tap choices lets the user steer several threads in seconds.

## Anti-patterns

- Drag-and-drop / decorative boards for classification
- One giant list instead of batches; no pre-selected proposal (the user must author every answer from scratch)
- Decision UI disconnected from execution (classify, then nothing happens)
- Losing or overwriting the user's answers on rebuild/re-seed
- Re-presenting the same pending choice repeatedly
