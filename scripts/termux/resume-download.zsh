# resume-download.zsh — generic multi-part resumable downloader (Termux/zsh).
#
# Downloads a file split into parts, verifying every part before assembly.
# The smallest part is fetched first as a probe: if the source is serving
# error pages or wrong bytes, you find out after one small download, not
# after all of them. Verified parts are skipped on re-run (idempotent).
#
# Usage:
#   zsh resume-download.zsh <manifest.tsv> <output-file> [expected-sha256]
#
# Manifest: one part per line, TAB-separated, in assembly order:
#   name<TAB>url<TAB>size-bytes<TAB>md5-hex
# Blank lines and lines starting with # are ignored. Part names must be
# plain filenames (no slashes). Expected sha256 may instead come from
# EXPECTED_SHA256 in the environment; without one, assembly still
# verifies every part md5 but the final file is not sha256-gated.
#
# Optional auth: set DOWNLOAD_AUTH_HEADER to a full header line
# (e.g. 'Authorization: Bearer ...') in the environment. It is passed to
# curl and never printed. Do not put credentials in the manifest or argv.
#
# Exit codes: 0 success (sha256 gate passed if given), 1 verification or
# download failure (nothing assembled), 2 usage error.
setopt pipe_fail
setopt no_unset

usage() {
  print -r -- "usage: zsh resume-download.zsh <manifest.tsv> <output-file> [expected-sha256]"
  print -r -- "manifest lines: name<TAB>url<TAB>size-bytes<TAB>md5-hex  (assembly order)"
  print -r -- "env: EXPECTED_SHA256, DOWNLOAD_AUTH_HEADER (never printed)"
}

if [[ ${1:-} == --help || ${1:-} == -h ]]; then usage; exit 0; fi
if (( $# < 2 || $# > 3 )); then usage >&2; exit 2; fi

MANIFEST=$1
OUT=$2
EXPECTED_SHA256=${3:-${EXPECTED_SHA256:-}}
PARTS_DIR="${OUT}.parts"
mkdir -p -- "$PARTS_DIR" || exit 1

md5_of() {  # file -> hex digest (coreutils md5sum, else BSD md5)
  if command -v md5sum >/dev/null 2>&1; then
    md5sum -- "$1" | awk '{print $1}'
  else
    md5 -q -- "$1"
  fi
}
sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -- "$1" | awk '{print $1}'
  else
    shasum -a 256 -- "$1" | awk '{print $1}'
  fi
}
size_of() { wc -c < "$1" | tr -d ' '; }

# A part is good only if size AND md5 match the manifest.
part_ok() {  # index
  local f="$PARTS_DIR/${names[$1]}"
  [[ -f $f ]] || return 1
  [[ $(size_of "$f") == ${sizes[$1]} ]] || return 1
  [[ $(md5_of "$f") == ${md5s[$1]} ]]
}

# Error pages saved as data are the classic failure: sniff for HTML.
looks_like_html() {
  head -c 512 -- "$1" 2>/dev/null | grep -qiE '<!doctype[[:space:]]+html|<html[[:space:]>]'
}

download_part() {  # index; resumes into .part, falls back to fresh fetch
  local i=$1 dest="$PARTS_DIR/${names[$i]}" tmp="$PARTS_DIR/${names[$i]}.part"
  local -a auth=()
  [[ -n ${DOWNLOAD_AUTH_HEADER:-} ]] && auth=(-H "$DOWNLOAD_AUTH_HEADER")
  # Resume first; some CDNs reject range requests (416/403), then refetch.
  if ! curl -fsSL --retry 3 -C - "${auth[@]}" -o "$tmp" -- "${urls[$i]}"; then
    print -r -- "resume failed for ${names[$i]}; fresh download"
    rm -f -- "$tmp"
    curl -fsSL --retry 3 "${auth[@]}" -o "$tmp" -- "${urls[$i]}" || return 1
  fi
  mv -f -- "$tmp" "$dest"
}

fetch_and_verify() {  # index
  local i=$1
  if part_ok $i; then
    print -r -- "skip (verified): ${names[$i]}"
    return 0
  fi
  print -r -- "fetch: ${names[$i]} (${sizes[$i]} bytes)"
  download_part $i || { print -r -- "FAIL download: ${names[$i]}" >&2; return 1; }
  if ! part_ok $i; then
    local f="$PARTS_DIR/${names[$i]}"
    if looks_like_html "$f"; then
      print -r -- "FAIL ${names[$i]}: server returned an HTML page, not data (error-page masquerade); not assembling" >&2
    else
      print -r -- "FAIL ${names[$i]}: size/md5 mismatch (got $(size_of "$f") bytes, want ${sizes[$i]}); not assembling" >&2
    fi
    return 1
  fi
  print -r -- "ok: ${names[$i]}"
}

print -r -- "== 1/4 parse manifest =="
typeset -a names urls sizes md5s
while IFS=$'\t' read -r name url size md5 || [[ -n $name ]]; do
  [[ -z $name || $name == \#* ]] && continue
  if [[ $name == */* || $name == *..* ]]; then
    print -r -- "bad part name (plain filename only): $name" >&2; exit 2
  fi
  if [[ $size != <-> || ! $md5 =~ ^[0-9a-fA-F]{32}$ ]]; then
    print -r -- "bad size/md5 for part: $name" >&2; exit 2
  fi
  names+=("$name"); urls+=("$url"); sizes+=("$size"); md5s+=("${md5:l}")
done < "$MANIFEST"
(( ${#names} > 0 )) || { print -r -- "manifest has no parts" >&2; exit 2; }
print -r -- "${#names} parts"

print -r -- "== 2/4 probe (smallest part first) =="
probe=1
for (( i = 2; i <= ${#names}; i++ )); do
  (( sizes[i] <= sizes[probe] )) && probe=$i
done
fetch_and_verify $probe || exit 1

print -r -- "== 3/4 fetch remaining parts =="
for (( i = 1; i <= ${#names}; i++ )); do
  (( i == probe )) && continue
  fetch_and_verify $i || exit 1
done
# Identical bytes for parts that should differ = mirrored error page.
for (( i = 1; i <= ${#names}; i++ )); do
  for (( j = i + 1; j <= ${#names}; j++ )); do
    if [[ ${md5s[$i]} != ${md5s[$j]} ]] && cmp -s "$PARTS_DIR/${names[$i]}" "$PARTS_DIR/${names[$j]}"; then
      print -r -- "FAIL: ${names[$i]} and ${names[$j]} are identical but manifest md5s differ; not assembling" >&2
      exit 1
    fi
  done
done

print -r -- "== 4/4 assemble + verify =="
tmp_out="${OUT}.tmp"
: > "$tmp_out"
for (( i = 1; i <= ${#names}; i++ )); do
  cat -- "$PARTS_DIR/${names[$i]}" >> "$tmp_out"
done
if [[ -n $EXPECTED_SHA256 ]]; then
  actual=$(sha256_of "$tmp_out")
  if [[ ${actual:l} != ${EXPECTED_SHA256:l} ]]; then
    print -r -- "FAIL sha256: got $actual want $EXPECTED_SHA256; not publishing $OUT" >&2
    rm -f -- "$tmp_out"
    exit 1
  fi
  print -r -- "sha256 ok"
else
  print -r -- "warning: no expected sha256 given; part md5s verified only" >&2
fi
mv -f -- "$tmp_out" "$OUT"
print -r -- "done: $OUT ($(size_of "$OUT") bytes)"
