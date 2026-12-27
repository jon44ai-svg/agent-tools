---
name: repo-cloning
description: "Use when cloning a repository — clone with gix starting from its default branch only, then fetch other branches later when they are needed"
metadata:
  version: "1.0.0"
---

# Clone Repositories Default Branch First

The `gix`-first, default-branch-only order below is an example agreement that suited one user (faster clones, less up-front fetching); re-agree the clone tool and branch scope with your user rather than assuming them.

## Choose the clone route

- Prefer `gix clone` (gitoxide) over `git clone` when that is the agreed route. Check for an existing gix binary on the path or in your tools directory before downloading one, prefer a prebuilt release over building from source, and report the version used.
- Start from the default branch only and fetch other branches later, when that order is agreed. Apply it without re-asking unless the user names a different branch or asks for all branches up front.
- Verify the remote default branch instead of assuming it is `main`. Read the remote HEAD with `git ls-remote --symref <url> HEAD`, because some repositories default to `master` or another name.
- Check the destination and any partial clone before starting. Do not clone over an existing checkout, and say what a partial directory holds before removing or reusing it.

## Clone the default branch only

- Use `gix clone --no-tags --revision refs/heads/<default-branch> <url> <destination>` for a true single-branch clone. The `--ref <branch>` form alone still fetches all branches.
- Expect a detached HEAD after a `--revision` clone. Create the local branch with `git -C <destination> switch -c <default-branch>` once the clone finishes.
- Restore the standard fetch refspec with `git -C <destination> config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'`, then set `branch.<default-branch>.remote` to `origin` and `branch.<default-branch>.merge` to `refs/heads/<default-branch>` with the same config command, so fetching the other branches later is one ordinary fetch.
- Set a local identity in the fresh repository before any fetch or reflog operation that needs one, e.g. `git -C <destination> config user.name <agent-name>` and `git -C <destination> config user.email <agent>@localhost` (placeholders — substitute the identity agreed with the user). A missing identity can fail the first fetch-all-branches attempt in an otherwise good clone.
- Run large clones in the background and report progress from observed output. Parallel clones share one network link and slow each other, so sequence or stagger them when the link is the bottleneck and say which are still running.

## Verify and hand over

- Verify the result before reporting it done. Show the checked-out commit with `git -C <destination> log --oneline -1`, the branch list, and the checkout size, and state the clone duration when it was timed.
- Distinguish what is present from what is not. Name the branch cloned, note that other branches and tags were skipped, and give `git -C <destination> fetch origin` as the command that brings the other branches in later.
- Fetch all other branches only when the user asks or the task needs them. After fetching, report the branch count or names that arrived rather than assuming the fetch covered everything.
- Keep research or audit claims honest while a clone is still running. Flag findings that come from web sources until the local checkout lands and can be checked directly.

## Tools

`gix` (gitoxide) and `git` on the command line are the whole surface; no platform connector is needed for public clones. For private repos, use whatever repository connector or credential flow your platform provides, with credentials in secure storage referenced by name only.

## Alternatives for better results

- Use `git clone --single-branch --branch <default-branch>` when gix is unavailable or fails on that repository. It reaches the same single-branch result through the slower route.
- Add a shallow depth only when the user wants speed over history. A shallow clone changes what blame, bisect, and audit work can see, so name that trade-off before using it.
