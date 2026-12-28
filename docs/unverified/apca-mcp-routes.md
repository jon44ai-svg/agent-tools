# APCA via third-party color MCP servers

> **UNVERIFIED** — included as a lead, not a recommendation. The verified
> route in this repo is WCAG 2.x via `scripts/contrast.py` /
> `artifacts/contrast-checker.html`.

## Claim

Hosted color-tool MCP servers exist that report APCA Lc (perceptual
contrast) alongside WCAG ratios, so an agent can audit a palette against
both models without implementing APCA itself. Implementing APCA locally
is deliberately avoided here: its constants/licensing are restrictive
(see `NOTICE.md`), so a hosted/official route is the compliant path.

## Evidence

- Candidate MCP color servers were identified during UI-tooling
  research and named in the `ui-color-audit` skill.
- In the one trial, calls to the candidate routes **timed out**; no
  Lc value was ever returned, so nothing about accuracy, latency, or
  availability is established.
- The WCAG fallback numbers are verified (black/white = 21:1 etc.);
  that says nothing about the MCP routes.

## Verify recipe

1. Pick a palette with known reference values (e.g. black/white,
   mid-gray on white) and compute expected Lc with the official
   `apca-w3` package.
2. Call each candidate MCP route with the same pairs; record latency,
   returned Lc, and error behaviour (timeout, auth, rate limit).
3. Check the server's own licensing/attribution for APCA and whether
   sending palette data to it is acceptable for the project.
4. Update this doc with dated results, or delete the route if dead.

## Risks

- Availability/latency unknown; a timeout in an audit gate blocks work.
- Palette data leaves the machine to a third party.
- Wrong or stale APCA constants would silently produce
  authoritative-looking Lc values; compare against `apca-w3` first.
- APCA thresholds are draft guidance, not a conformance standard;
  do not present Lc pass/fail as WCAG compliance.
