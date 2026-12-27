# GitHub PAT (template)

- Connects an agent to the GitHub REST API (`api.github.com` only) with a
  fine-grained personal access token, for pushing branches and creating
  pull requests when no built-in GitHub connector is available.
- Muse setup: `credentials.request_api_access` with
  `{"provider": "github-pat", "auth_scheme": "api_key",
  "placement": "bearer_header", "api_hosts": ["api.github.com"]}`, then
  copy this folder to `~/workspace/custom-connectors/custom.github-pat/`.
- General setup: `export GITHUB_TOKEN=...` from your secret store.

## Verify before first write

```text
python3 bin/github_pat.py whoami
python3 bin/github_pat.py repo <owner> <repo>
```

## Push a branch / open a PR

```text
python3 bin/push_branch.py --repo-dir <path> --owner <o> --repo <r> \
    --branch <branch> [--base origin/main]
python3 bin/github_pat.py create-pr <owner> <repo> --title "<t>" \
    --head <branch> --base main --body "<body>"
python3 bin/github_pat.py request POST /repos/<o>/<r>/git/refs  # generic, --stdin for JSON body
```

`push_branch.py` recreates commits exactly (blobs/tree/commit) and stops
before touching the ref if SHAs mismatch or the push is not a fast-forward
(`--force` only for the empty-repo bootstrap case). See ../README.md for
the gotchas and credential rules.
