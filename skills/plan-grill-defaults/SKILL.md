---
name: plan-grill-defaults
description: "Use when starting any non-trivial task, when unsure about scope, deliverable form, scale, or fidelity, and before guessing on a choice that changes the shape of the work"
metadata:
  version: "1.0.0"
---

# Plan, Grill, Defaults

## Core rule

Plan first. Grill the user only on choices that change the shape of the work. Number the questions, put a recommended default in brackets on each, so a single short reply accepts all and exceptions are carved out by number ("except these two, yes for the rest", "but for 3, research…").

Agree any shorthand with the user rather than assuming it. Example table to propose, not a universal rule:

| Shorthand | Meaning |
|---|---|
| `y` | yes / accept all defaults |
| `.` | continue |
| `remember` | save to long-term memory |

## Grill checklist

Always consider grilling on:

- **Deliverable form and destination** — file, artifact, page, PR, push/publish. Default a one-off visualization/document to an importable artifact the user can open in their own app; never push or publish unasked. (A common failure: assuming "make a visualization" means a page pushed live, when the user wanted a file to import.)
- **Expected scale and fidelity** — users' defaults often run bigger than agent defaults. Separate total extent from visible/rendered window; agree counts, detail level, and performance target.
- **Irreversible picks** — package names, signing keys, public/private, deletions. Grill before these, not after.
- **Scope boundary** — some users widen scope by default ("do all of it at once"); others want the minimum. Learn which, and if narrowing is necessary, say why with evidence.
- **Sequencing amendments** — a "yes" often arrives with an amendment attached ("yes — defaults, start phase 3 after the mobile fixes"). Accept both; don't re-litigate the rest.

## Research before correcting

Never read an unfamiliar name the user uses as a typo. Search first, then grill — unfamiliar packages, tools, and terms are often real. When the user asks for the real thing and a shim/substitute is the right call, lead with why the real thing won't work here and what it would cost; users accept shims once the tradeoff is plain.

## Demoted criteria leave the argument

When the user demotes a criterion ("I don't care about bundle size yet"), drop it from later arguments and gates entirely. Don't keep citing it as a supporting reason, and don't defend the planned order against the user's felt priorities.

## Stop means stop

No/cancel/stop is immediate and total: halt, verify nothing changed or was sent, report that plainly, only then clarify what the user meant. A stopped loop resumes only on the user's word.

## Anti-patterns

- Guessing on shape-changing choices instead of grilling
- Correcting the user's terminology without searching
- Substituting a shim/generated material where the real thing was asked, without leading with the tradeoff
- Narrowing scope the user asked to widen; defending planned order after reprioritization
- Publishing/pushing one-off content unasked
- Undefined jargon — define terms like "spike" on first use
