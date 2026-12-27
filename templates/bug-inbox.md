# Bug inbox — spec (template)

A specification for a small bug-report inbox shared between a human and
their agent: the human submits bugs from a UI (title + description
required; project/version/severity/steps/logs/screenshots optional),
the agent is notified in seconds, fixes proactively if authorized, and
records the fix against the bug. This file is a spec only — implement it
as a Space/app/CLI in whatever harness you have; no database is included
here, and **the bug database must never be published** (it contains
logs, screenshots, and device details).

## Data model

One record per bug:

```json
{
  "id": 1,
  "title": "short summary (required)",
  "description": "what happens, in the reporter's words (required)",
  "project": "which app/project (optional)",
  "version": "version where seen (optional)",
  "severity": "low | medium | high | critical (optional)",
  "steps": "reproduction steps (optional)",
  "logs": "exported log text or attachment refs (optional)",
  "screenshots": ["attachment refs (optional)"],
  "status": "open | investigating | fixed | wontfix | duplicate",
  "fixNotes": "what was done, root cause (set on fix)",
  "fixedInVersion": "version containing the fix (set on fix)",
  "createdAt": "ISO-8601 timestamp",
  "updatedAt": "ISO-8601 timestamp",
  "notifiedAt": "ISO-8601 timestamp or null",
  "notifyError": "last notification failure, or null"
}
```

Rules:

- `title` and `description` are the only required fields; everything
  else is optional so reporting stays one-tap cheap.
- Status transitions are append-friendly: never delete history to make
  the list look clean; `wontfix`/`duplicate` keep the record.
- Attachments (logs/screenshots) are stored with the record, access-
  controlled like the record itself, and never committed to a public
  repo. Scrub secrets from logs before storing if the app can emit any.

## Agent actions (API surface)

The agent-facing interface — implement as artifact actions, MCP tools,
or CLI subcommands, names illustrative:

| Action | Arguments | Returns |
|---|---|---|
| `listbugs` | `status?`, `project?`, `since?` (ISO date/timestamp) | bugs matching all given filters, newest first |
| `getbug` | `id` | full record incl. logs/attachments |
| `createbug` | `title`, `description`, optional fields above | created record with assigned `id` |
| `updatebug` | `id`, any of `status`, `fixNotes`, `fixedInVersion`, `severity`, `project` | updated record |
| `deletebug` | `id` | confirmation (only on explicit human request) |

## Notification with retry

- Submitting or updating a bug in the UI notifies the agent immediately
  (task/message with the bug id + title + description) — feedback speed
  is the point; "in seconds, not minutes".
- Persist `notifiedAt` on success and `notifyError` on failure; a
  failed notification must be **visible in the UI** with a retry
  button, never silently dropped. A notify path that fails when tapped
  destroys trust in the whole inbox.
- The agent, on each new message/session (if the human opted into this
  loop), also checks `listbugs(status=open)` so a missed notification
  is caught by polling as a backstop. This loop is opt-in and revocable
  ("stop checking the bug inbox" ends it immediately).

## Agent behaviour contract

- Fix proactively without asking first **only if** the human authorized
  that standing rule; otherwise triage and report.
- "Fixed" means verified on the real target (deployed version live /
  on-device retest), not merely committed. Record `fixedInVersion`
  only then.
- Fix the class, not the instance: a bug report usually stands for a
  family (same failure in sibling screens/apps); check and note it in
  `fixNotes`.
- Cluster screenshot/video batches into felt-first fix order; the
  reporter's placements/priorities are source of truth.
- Never publish the database, export it to a public place, or paste
  another reporter's logs into a shared channel.
