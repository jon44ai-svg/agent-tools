# GitHub LFS (template)

- Uploads and checks Git LFS objects through the LFS batch API on
  `github.com`, authenticated with the same fine-grained PAT as
  github-pat (Contents read/write on the target repo).
- Muse setup: register provider `github-lfs`, api_key, bearer header,
  api_hosts `["github.com"]`; copy to
  `~/workspace/custom-connectors/custom.github-lfs/`.
- General setup: `export GITHUB_TOKEN=...` from your secret store.
- Auth is applied ONLY to the batch request. Upload/download hrefs the API
  returns are pre-signed; file bytes go there with no credential header.

```text
python3 bin/github_lfs.py --help
```

```text
python3 bin/github_lfs.py --repo-dir <path> --owner <o> --repo <r> upload
python3 bin/github_lfs.py --repo-dir <path> --owner <o> --repo <r> check
```
