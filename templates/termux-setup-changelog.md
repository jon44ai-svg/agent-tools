# Termux setup changelog — TEMPLATE

Copy this file to wherever you track device setup (e.g.
`docs/termux-setup-changelog.md` in your project) and append an entry
whenever the Termux environment changes: Python/uv versions, Termux
packages installed or removed, environment variables, shell config.
Append-only, newest first. The point: when a script breaks months
later, you can see what changed instead of re-deriving the environment
by failure. Delete this banner and the example rows.

## Entry format

```markdown
## YYYY-MM-DD — <short title>
- Python/uv: <versions, venv changes>
- Termux packages: <pkg install/remove ...>
- Env/config: <variables, dotfile changes, paths>
- Why: <what needed this>
- Verified by: <command + observed output, or "unverified">
```

## Example entries (fictional — delete)

## 2026-01-15 — EXAMPLE: add native build toolchain
- Python/uv: uv 0.0.0-example; venv recreated with
  `--system-site-packages` (example)
- Termux packages: `pkg install example-compiler example-headers`
- Env/config: `EXAMPLE_HOME=~/example` added to shell rc
- Why: example native dependency had no prebuilt wheel
- Verified by: `python -c 'import example'` printed `ok` (example)

## 2026-01-02 — EXAMPLE: initial setup
- Python/uv: Python 3.0.0-example, uv 0.0.0-example
- Termux packages: `pkg install python uv git curl`
- Env/config: none
- Why: baseline for on-device scripts
- Verified by: `uv --version` and `python --version` (example output)
