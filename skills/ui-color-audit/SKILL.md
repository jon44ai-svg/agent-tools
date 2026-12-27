---
name: ui-color-audit
description: "Use when building, restyling, or reviewing a UI — verify colors against WCAG 2 and APCA best practices with a color MCP or local computation before calling the colors done"
metadata:
  version: "1.0.0"
---

# UI Color Audit

## When to run it

- Run a color audit whenever you build, restyle, or review a UI the user will use, before calling the colors done.
- Report ratios and fixes first. Change app colors only when the user asks or the task already authorizes the fix.

## Get exact pairs, not vibes

- Extract the real tokens and foreground/background pairs from the CSS or theme files, including active and selected states, links, muted text, status text, focus outlines, borders, and disabled opacity composites.
- Sample screenshots for rendered colors when the user sends one. A rendered color that matches no token is a finding by itself, so name the discrepancy instead of auditing only the token.

## Tool routes, in order

The MCP routes below are **unverified**: in one trial they timed out on tool calls (one hosted server answered `initialize` but its tool calls did not return), so treat both as unproven until a call actually returns results in your environment. The local computation fallback is the route that is known to work.

- Prefer a local color MCP when one is already trusted. Example (unverified): a Coolors MCP server offering WCAG and APCA checks, Material 3, and color-vision-deficiency tools over stdio with no credentials. Inspect any new package before running it, and stop if an execution-risk check flags it.
- Use a hosted color MCP (unverified; example: one exposing `check_contrast`, `fix_contrast`, and `audit_palette` tools returning WCAG 2 and APCA results over streamable HTTP with no account) when local is unavailable. Send only color values, never user data.
- Fall back to local computation. In this repo, `../../scripts/contrast.py` is the fallback: edit its pair list to the app under audit and run it with `python3`. If you copy this skill standalone, copy that script alongside it (or reimplement the WCAG ratio math, which is a short public formula) so the fallback travels with the skill.
- APCA licensing note: use the official `apca-w3` implementation/package for APCA Lc values. APCA is under a restrictive license — do not reimplement its constants from memory or copy them into MIT-licensed code; depend on the official package or report WCAG-only results and say so.

## Judge against both standards

- Require WCAG AA 4.5:1 for normal text, 3:1 for large text and essential non-text UI such as focus outlines and control boundaries. Treat AAA 7:1 as a bonus, not a gate.
- Check APCA too, because WCAG passes some dark-theme pairs that read poorly. Aim for Lc 75 for body text, 60 for content text, and 45 for large or bold text. Flag muted small text below Lc 60 even when WCAG passes.
- Remember disabled controls are exempt from WCAG contrast, but still report the composite ratio so the user can judge readability.
- Never rely on color alone for state. Selected tabs and options need weight, border, icon, or label differences beyond hue.

## Report

- Give a pass/fail table with the pair, ratio, APCA Lc (when computed via the official implementation), and the closest fix that keeps the hue, such as the nearest lightness change or swapping to white or dark text.
- Separate token findings from screenshot findings when they disagree, and say which tool route produced the numbers — including when a route was unverified or timed out and local computation was used instead.

## Tools

A trusted local color MCP, a hosted color MCP (send color values only), or local computation via `../../scripts/contrast.py` in this repo (copy it alongside the skill for standalone use). APCA values only via the official `apca-w3` package.
