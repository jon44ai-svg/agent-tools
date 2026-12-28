# Colab connector with narrowed OAuth scopes

> **UNVERIFIED** — the wide scope set in `connectors/google-colab/` is
> the verified one. Everything narrower below is inference.

## Claim

The Colab hosted MCP endpoint and/or tunnel API work with a subset of
the verified scopes — plausibly `auth/colaboratory` alone for MCP, and
without `cloud-platform` / `drive.file` / profile scopes for tunnel
use — reducing the consent surface a user must grant.

## Evidence

- Verified working set (one deployment): `openid`,
  `userinfo.profile`, `userinfo.email`, `cloud-platform`,
  `colaboratory`, `drive.file`.
- Scope semantics suggest `cloud-platform` (broad) and `drive.file`
  (only for Drive-mediated files) may be unnecessary for pure
  runtime/exec use. This is reasoning, not observation.
- No trimmed-scope connection has been attempted; which route needs
  which scope is unknown. Note the spelling trap either way:
  `auth/colaboratory`, one `l`.

## Verify recipe

1. Create a second OAuth client (or re-consent) with a candidate
   trimmed set; keep the working connection untouched as fallback.
2. Harmless read first: MCP `get_subscription`, tunnel `list`.
3. One write per route: create/exec a trivial cell, then clean up.
4. Record per-route minimum scopes with dates; update
   `connectors/google-colab/CONNECTOR.md` and this doc together.
5. If a route fails, capture the exact error (scope vs quota vs
   endpoint) before widening — widen one scope at a time.

## Risks

- Trimming may break refresh or only fail on specific tools
  (Drive-backed notebooks, subscription/quota checks).
- Re-consent churn can invalidate the working refresh token if done
  on the same client; use a separate client for the experiment.
- A set that works today may be tightened server-side later;
  re-prove with the harmless read before relying on it.
