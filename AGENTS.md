# AGENTS.md — working in this repo (for agents)

This repo is a shared toolbox for AI agents (Muse first, general agents
equally) and the humans who work with them: skills, connector templates,
scripts, an MCP server, docs, templates, and standalone artifacts. Read
[README.md](README.md) for the map and [CONTRIBUTING.md](CONTRIBUTING.md)
before adding anything. Machine-readable index: `catalog.json` /
`llms.txt` (generated, see below).

## Rules that apply to every change

1. **Reusable + generalized.** No personal data, no one project's
   specifics, no secrets. Preference-shaped rules are marked as examples
   to re-agree with your own user, never presented as universal.
2. **No secrets, ever.** Credentials are referenced by name only and live
   in secure storage / environment. Run
   `python3 scripts/secret_scan.py .` before committing; CI runs it too.
3. **Stdlib only for code.** Python scripts, the MCP server, and tests use
   the standard library only — no `pip install` step for adopters. Shell
   helpers target zsh on Termux/Android and say so in their header.
4. **Tested.** Code ships with stdlib `unittest` tests in `tests/`
   (`python3 -m unittest discover -s tests -v`). Docs and skills state
   how claims were verified or label them unverified; research snapshots
   carry a date banner and a re-verify note.
5. **Regenerate the catalog.** After adding/removing/renaming anything
   under `skills/`, `connectors/`, `scripts/`, `docs/`, `templates/`,
   `artifacts/`, or changing MCP tools, run
   `python3 scripts/build_catalog.py` and commit `catalog.json` +
   `llms.txt` with the change. `python3 scripts/validate_repo.py`
   checks catalog freshness, internal links, skill frontmatter
   (`name` == folder, `description` present), artifact offline-ness,
   and README skill counts.
6. **Counts stay true.** When skills are added/removed, update the
   "N agent skills" count in README.md and the table in
   skills/README.md in the same change (validate_repo.py enforces it).
7. **Artifacts stay offline.** Single-file HTML, no external requests
   (no CDN, fonts, or analytics); validate_repo.py enforces this.
8. **Record decisions** in the PR body (template:
   [templates/PR-BODY.md](templates/PR-BODY.md)): what, why,
   verification, remainder. Add a CHANGELOG.md entry under Unreleased.

## Layout

| Path | What |
|---|---|
| `skills/` | Agent skills (`SKILL.md` with `name` + `description` frontmatter) |
| `connectors/` | Connector templates (docs + `bin/` helpers, credential by name only) |
| `scripts/` | Stdlib Python CLIs; `scripts/termux/` holds zsh device helpers |
| `mcp/` | Dependency-free MCP server (stdio) |
| `docs/` | Guides; `docs/research/` holds dated research snapshots |
| `templates/` | Copy-and-fill templates (decisions, requirements, handoff, …) |
| `artifacts/` | Standalone single-file HTML tools |
| `tests/` | Stdlib unittest suite |
| `.claude-plugin/`, `.mcp.json` | Claude Code packaging (below) |

## Installing into a harness

```bash
git clone https://github.com/jon44ai-svg/agent-tools
cd agent-tools
python3 scripts/install.py --harness muse --skills all          # dry-run
python3 scripts/install.py --harness muse --skills all --apply  # copy
python3 scripts/install.py --harness claude-code --skills all --apply
python3 scripts/install.py --harness generic --skills all       # paste guide
```

Install never overwrites an existing destination without `--force`.

## Claude Code packaging

`.claude-plugin/plugin.json` + `.claude-plugin/marketplace.json` package
this repo as a Claude Code plugin named `agent-tools` (skills from
`skills/`, MCP server from `mcp/agent_tools_mcp.py`); `.mcp.json` at the
repo root declares the same stdio server for project-level use. The
plugin/marketplace schema evolves — verify field names against current
Claude Code plugin documentation before relying on this packaging, and
prefer `scripts/install.py --harness claude-code` if anything disagrees.

## Verification before you claim done

```bash
python3 -m unittest discover -s tests -v
python3 scripts/secret_scan.py .
python3 scripts/validate_repo.py
```

All three green, plus the catalog regenerated, is the bar. Label
anything you could not verify (e.g. on-device Termux behaviour) as
unverified in the PR body rather than implying it was tested.
