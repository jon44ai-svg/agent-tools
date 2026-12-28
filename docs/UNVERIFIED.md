# Unverified surfaces — index

> **UNVERIFIED** means: included because it is useful and the evidence is
> promising, but nobody has run the verification recipe yet. Treat every
> claim below as a hypothesis. If you verify one, update this index and
> the linked doc in the same change, with what you ran and what happened.

| Surface | Claim | Evidence so far | What would verify it | Detail |
|---|---|---|---|---|
| Claude Code plugin packaging (`.claude-plugin/`, `.mcp.json`) | Installing this repo as a Claude Code plugin exposes the skills and the stdio MCP server | JSON is valid; field names checked against secondary sources (docs summaries, other plugins); **never run inside Claude Code** | Install in a clean Claude Code profile, confirm skills trigger and MCP tools list/call, record versions | — (see AGENTS.md packaging note) |
| MCP Registry `server.json` | This repo's MCP server can be listed in the official MCP Registry | Draft written to the 2025-12-11 schema shape; JSON valid. **No published PyPI/npm package exists** — the `packages` entry is a placeholder; ownership proof (an `mcp-name` line in README) not done | Publish a real package (or a remote), add ownership proof, submit, record registry response | this file |
| APCA MCP color routes | Third-party color MCP servers can audit palettes incl. APCA Lc | Routes identified; **trial calls timed out**; local WCAG fallback (`scripts/contrast.py`) is verified instead | Re-run each route on a known palette, compare against reference values | [unverified/apca-mcp-routes.md](unverified/apca-mcp-routes.md) |
| Colab narrow OAuth scopes | Colab MCP/tunnel work with fewer scopes than the verified wide set | Wide set verified working in one deployment; narrower set is inference from scope semantics only | Connect with trimmed scopes, run harmless read + one write, record which scopes each route needs | [unverified/colab-narrow-scopes.md](unverified/colab-narrow-scopes.md) |
| Termux on-device scripts | `scripts/termux/*` and Termux templates work on a real Android/Termux device | Syntax checks + local-file flow tests on a desktop VM only; **no on-device run of the published copies** | Run each on device, capture logs, note Termux/Android versions | [unverified/termux-on-device.md](unverified/termux-on-device.md) |
| Contrast-checker artifact rendering | `artifacts/contrast-checker.html` renders/works at phone width, light+dark | Formula parity with `scripts/contrast.py` checked numerically; zero external requests grep-verified; **not rendered in a browser** | Open at phone width in light+dark, exercise inputs/persistence/copy | — |
| Estimate-calculator artifact rendering | `artifacts/estimate-calculator.html` mirrors `scripts/estimate.py` and renders correctly | Formula parity spot-checked against the Python implementation; offline grep clean; **not rendered in a browser** | Same browser pass; compare outputs for a fixed history | — |
| Large-file transfer routes | Multi-GB artifacts can move between ephemeral runtimes and a phone via tunnel+range server or file-host parts | One real transfer each way with checksum gates; speeds and failure modes observed once, on one network | Repeat with a fresh file, record throughput/failures, confirm delete-after-verify | [unverified/large-file-transfer.md](unverified/large-file-transfer.md) |

## Rules for adding unverified items

1. Banner at the top: **UNVERIFIED**, then claim / evidence / verify
   recipe / risks. No banner, no merge.
2. Evidence is what was actually observed, labelled by machine/context;
   inference is labelled inference.
3. No personal data, real codes, hashes, or URLs with IDs — generic
   values and placeholders only, same as the rest of the repo.
4. When verified, move the claim into the relevant doc/skill, delete or
   update the unverified doc, and update this index in the same change.
