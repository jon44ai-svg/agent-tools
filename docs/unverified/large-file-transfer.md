# Moving multi-GB files between ephemeral runtime and phone

> **UNVERIFIED** as a general recipe — each route below worked once,
> on one network, with checksum gates. Speeds and failure modes will
> differ. No site-specific token or anti-bot logic is included or
> endorsed; use each host's documented access method.

## Claim

A multi-GB artifact (build cache, model, archive) can move between an
ephemeral cloud runtime and a phone by either:

- **A. Tunnel + range-capable file server** on the runtime, pulled by
  a resumable downloader on the phone; or
- **B. Split into parts, upload to a file host, download parts on the
  phone, verify, assemble** (see `scripts/termux/resume-download.zsh`).

## Evidence (single observations, labelled as such)

- Route A: a plain Python `http.server` ignored Range requests, so
  parallel/resume download collapsed to a slow single stream; a
  range-capable server fixed correctness but tunnel throughput was
  still low enough (order of 100 KiB/s in that instance) to make a
  ~2 GB transfer impractical. Tunnel bandwidth, not the endpoints,
  was the bottleneck.
- Route B: parts uploaded from the runtime in minutes; phone-side
  download worked after per-part verification was added. First
  attempt without gates produced identical error-page files instead
  of parts — size+md5 per part and a final sha256 gate caught it.
  Smallest/last part first is a cheap probe before committing to
  the full download.
- Public file-host copies are a liability until deleted: plan
  delete-after-verify as part of the transfer, and only delete once
  the assembled checksum passes on the destination.

## Verify recipe

1. Use a throwaway file of known sha256, sized like the real one.
2. Route A: confirm Range support (`206` responses) before starting;
   measure sustained throughput for 60 s and extrapolate honestly.
3. Route B: split, upload, download with gates; interrupt once;
   confirm resume and that a corrupted/error part aborts assembly.
4. Verify assembled sha256 on the destination, then delete public
   copies and confirm deletion.
5. Record sizes, times, network, and failure modes with dates.

## Risks

- File hosts: public links leak by URL; retention/expiry and
  download quotas vary; terms may forbid the content type/size.
- Error pages masquerading as parts are the classic silent-corruption
  path — never assemble without per-part size+checksum gates.
- Ephemeral runtimes die mid-transfer; keep the source until the
  destination checksum passes, and checkpoint smaller than the whole.
- Checksums prove integrity, not confidentiality; encrypt before
  upload if the content is sensitive.
