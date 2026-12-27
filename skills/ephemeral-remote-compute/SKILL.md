---
name: ephemeral-remote-compute
description: "Use for Google Colab or another ephemeral notebook runtime, paste-in update cells, preserving an expensive build cache, moving large artifacts to the phone or this machine, and connecting that runtime without widening credential access"
metadata:
  version: "1.0.0"
---

# Ephemeral Remote Compute

## Keep expensive state alive

- Treat the runtime disk as borrowed. Checkpoint anything that took many minutes to build before starting the next risky step, and say what a reset would lose.
- Measure before packing. A whole build cache can be many gigabytes of dependencies and intermediates while the proved results worth keeping are a small slice, so list sizes by directory and pack the slice that makes a resume fast.
- Pack a resume archive with a manifest. Record the source commit, tool versions, each part name and size, a hash per part, and a hash for the whole archive, so a later runtime can prove it restored the same state.
- Prove the resume, not only the archive. Restore into a clean runtime or clean directory, run the smallest cached step, and report cached versus rerun counts and minutes before calling the checkpoint good.
- Detect a reset before acting on stale paths. Check that expected files exist with plausible sizes at the start of every cell or script, and stop with the evidence shown instead of uploading, extracting, or rebuilding over a fresh runtime by accident.

## Hand over cells that run first try

- Update the warm notebook in place when the user asks for speed. Give one paste-in cell for the current runtime instead of a replacement notebook that costs a new runtime and a cold cache.
- Make each cell idempotent and self-checking. It prints what it found, what it changed, the process id or output path, and the exact line that means success, and running it twice does not start a second build or corrupt the first.
- Separate launch, status, and packaging into separate cells. A launch cell returns at once with a log path, a status cell only reads that log and process state, and a pack cell runs only after the finish line appears.
- Never hand over a placeholder. Every host name, token directory, path, and file name in a command comes from output the user or the runtime just produced, copied exactly, because one invented segment turns the whole transfer into a debugging round.
- Check names against the tool that will reject them. Crate, target, and package names have identifier rules that differ from file names, so verify the name form before a long build discovers it in seconds.
- Keep one writer at a time. Do not pack, download, or rebuild a tree while its build is still writing it, and say plainly which running process must finish first.

## Move large artifacts and prove them

- Probe the route with a small file before committing gigabytes to it. Measure real throughput and estimate total minutes from that measurement, then switch routes early when the estimate is bad.
- Test range support before giving a multi-connection resumable download command. A plain static file server may ignore range requests and fail every parallel chunk, so request a byte range through the actual tunnel or host first and require a partial-content reply.
- Prove the serving side from outside itself. Confirm the server process is alive, the port answers locally, and the public address returns the file, all in the same cell that prints the download command for the other device.
- Generate the address and the secret path segment in one place. Print the complete ready-to-paste command with both already filled in, and keep each command on its own line so a wake lock or directory change cannot fuse with the next command.
- Receive into a clean directory and quarantine partials. Downloader control files and half-written parts stay out of every glob, hash check, and concatenation, and only an explicit list of exact part names is ever joined.
- Verify in order and stop at the first mismatch. Check each part size and hash, then the joined archive hash, then extract, and never extract or run anything from an archive whose hash failed.
- Prefer a private route for build state and delete public copies after a verified receipt. A public file-host link and its guest token are bearer credentials, so treat them as secrets and close them once the secure copy is proved.
- Respect the destination the user chose. When the user says download because drive space is short, do not keep proposing drive storage, and size the parts for the phone or machine that will actually receive them.
- Answer provenance questions from what actually ran. When another agent asks where a compiler came from, name the exact artifact the builds used rather than the bootstrap output it might have used, with its source commit, size, hash, portability evidence such as static linking, and the memory bounds actually observed instead of an invented peak. State which restore paths are baked into a cache archive, because restoring anywhere else misses silently.

## Connect without widening access

- Put credentials in secure storage or a registered connector only. Never ask the user to paste a code, token, or client secret in chat, never extract and print a secret from inside a notebook, and never fall back to a plaintext token file or a plaintext keyring backend the user rejected.
- Explain every requested permission before the user approves it. Name what each scope allows, which ones the task truly needs, and which ones only came along as a tool default, because wide cloud and drive scopes draw a fair question.
- Verify the exact authorization strings before giving step-by-step setup. Copy scope names character for character from a verified source, check the redirect address matches the client type being registered, and test with a harmless read before promising the connection works.
- Honor the domain boundary the user set. Example per-user security preference to re-agree, not a universal rule: one user required no connection to Colab through `google.com` subdomains, with runtime-proxy and `googleapis.com` endpoints only. A route that needs wider domain access than the user agreed is a new decision for them rather than a silent substitution.
- Prefer the persistent registered connection over hourly pasted tokens. When a short-lived token is the only route, state its expiry up front and plan the renewal so a long run does not die quietly at the boundary.
- Treat "connected" as a registration state, not proof the token works. Before diagnosing a dead runtime, run one harmless read through the registered connector or its proxy tool. Report the tested result, such as a subscription read succeeding or an invalid-credentials reply, instead of inferring health from the connected label.
- Separate the failure layers before naming a cause. An expired proxy token, an invalid OAuth access token, and a reclaimed runtime look alike from one status code, and a runtime first reported reclaimed can turn out alive with its cache intact once the token refreshes. Test each layer with its own harmless read, and when the diagnosis flips, say plainly which earlier claim was wrong.
- Keep a fallback route warm for proved or gated work. When the ephemeral runtime or its OAuth refresh breaks mid-run, move the gate to CI such as GitHub Actions when the user authorizes it and it saves time, label runner results as runner results (see `benchmark-comparison-truth`), and keep the ephemeral route as the backup instead of blocking the run on reconnecting.

## Tools

Use whatever registered connector your platform provides for the runtime (for Colab, a persistent OAuth connector with its tunnel helpers and verified hosts/scopes), and your platform's connector/skill search to find others. If nothing fits, look for a maintained API or MCP server and set it up through your platform's secure credential flow — never a plaintext token file.

## Alternatives for better results

- Shrink the checkpoint before moving it. Trimming dependencies and intermediates that a fresh runtime can refetch often beats a faster transfer of the whole cache.
- Split the artifact only when the route needs it. Parts help with size limits and retries, and each part adds a join and hash step that a single verified file avoids.
- Run the job where the state already lives. Restoring a cache into a fresh runtime and proving the hit there can cost less than moving the same gigabytes to the phone and back.
