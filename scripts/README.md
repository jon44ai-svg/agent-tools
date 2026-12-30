# Scripts

Stdlib-only Python (no `pip install`) plus one zsh device helper.
Run from a clone of this repo; every script's `--help` is authoritative.

| Script | What | Example |
|---|---|---|
| [secret_scan.py](secret_scan.py) | Scan files/dirs for likely secrets; reports path:line + pattern, never values | `python3 scripts/secret_scan.py .` |
| [estimate.py](estimate.py) | Bayesian lognormal duration estimates per task class (predict / record / stats) | `python3 scripts/estimate.py predict --median 30 --class coding` |
| [kanban.py](kanban.py) | JSONL kanban helper: count by status, refill check, next id | `python3 scripts/kanban.py count .kanban/items.jsonl` |
| [wait_for.py](wait_for.py) | Wait for a file/command/HTTP condition inside one process, so the agent makes one call instead of a sleep/poll loop (exit 0 met, 124 timeout) | `python3 scripts/wait_for.py file /tmp/done --timeout 300` |
| [contrast.py](contrast.py) | WCAG 2.x colour-contrast checker (AA/AAA, normal/large); APCA deliberately not reimplemented — see NOTICE.md | `python3 scripts/contrast.py '#111111' '#ffffff'` |
| [build_catalog.py](build_catalog.py) | Generate `catalog.json` + `llms.txt` from the repo tree (deterministic, sorted) | `python3 scripts/build_catalog.py --check` |
| [install.py](install.py) | Install skills/connectors into muse / claude-code / generic harnesses; dry-run by default, never overwrites without `--force` | `python3 scripts/install.py --harness muse --skills all` |
| [validate_repo.py](validate_repo.py) | Repo consistency: internal links, skill frontmatter, artifact offline check, catalog freshness, README skill counts | `python3 scripts/validate_repo.py` |
| [termux/run-latest.zsh](termux/run-latest.zsh) | Termux: run newest `*<pattern>*.zsh` from Downloads, logs split by `== N/M ==` step headers + summary | `zsh scripts/termux/run-latest.zsh step4` |
| [termux/resume-download.zsh](termux/resume-download.zsh) | Generic multi-part resumable download: TSV manifest, smallest-part probe, per-part size+md5 gates, error-page detection, assembled sha256 gate | `zsh scripts/termux/resume-download.zsh parts.tsv out.tar <sha256>` |
| [bench_harness.py](bench_harness.py) | bench-harness 1.0.0: interleaved A/B with manifests, A/A control, paired ratios, identity gates, host-stamped labels, parity bands, pin classes (successor to bench_interleaved.py; legacy flags still accepted) | `python3 scripts/bench_harness.py manifest.json --out result.json` |
| [bench_interleaved.py](bench_interleaved.py) | Deprecated shim re-exporting the legacy CLI/API from bench_harness.py | `python3 scripts/bench_interleaved.py --config bench.json` |
| [warm_path_check.py](warm_path_check.py) | Classify a build log warm/cold/unknown from cache markers (unverified heuristic, evidence lines returned) | `python3 scripts/warm_path_check.py build.log` |
| [uv-audit.sh](uv-audit.sh) | Audit pinned requirements / current env via `uvx pip-audit` (uv has no built-in audit) | `sh scripts/uv-audit.sh 'requests==2.32.3'` |

## Copy-paste

```bash
# Verify a fresh clone
python3 -m unittest discover -s tests -v
python3 scripts/secret_scan.py .
python3 scripts/validate_repo.py

# Estimate, then record the actual so the next estimate calibrates
python3 scripts/estimate.py predict --median 30 --class coding
python3 scripts/estimate.py record --class coding --predicted 30 --actual 47
python3 scripts/estimate.py stats

# Kanban board (append-only JSONL; see docs/queue-and-kanban.md)
python3 scripts/kanban.py count .kanban/items.jsonl
python3 scripts/kanban.py check-refill .kanban/items.jsonl --threshold 10 --target 100
python3 scripts/kanban.py next-id .kanban/items.jsonl --prefix s

# Contrast pairs (exit 1 if any pair fails the level)
python3 scripts/contrast.py '#111111' '#ffffff' '#777777' '#ffffff'
python3 scripts/contrast.py --level AAA --json pairs.json

# Catalog (regenerate after adding/removing anything; CI checks freshness)
python3 scripts/build_catalog.py
python3 scripts/build_catalog.py --check

# Install (dry-run prints exact copies; add --apply to copy)
python3 scripts/install.py --harness muse --skills all
python3 scripts/install.py --harness muse --skills plan-grill-defaults --apply
python3 scripts/install.py --harness claude-code --skills all --dest ~/myproj --apply
python3 scripts/install.py --harness generic --skills all

# On-device (Termux): run the newest matching installer from Downloads
zsh ~/run-latest.zsh step4
```
