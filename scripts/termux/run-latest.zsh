# run-latest.zsh — run the newest matching .zsh from Downloads (Termux),
# logging by LOGICAL segments (the script's "== N/M ... ==" step headers):
# one log file per step + full log + summary, copied back to Downloads.
#
# Usage (pattern is required — a substring of the script filename):
#   zsh ~/run-latest.zsh <pattern>     # e.g. zsh ~/run-latest.zsh step4
#   LOG_ROOT=~/logs zsh ~/run-latest.zsh <pattern>
#
# Why: scripts handed to a phone arrive via Downloads with versioned or
# step-numbered names; "run the newest one matching X" plus step-split
# logs makes the result paste-able back to whoever sent the script.
# Companion convention: long installers print "== N/M <title> ==" headers
# (see templates/termux-idempotent-installer.zsh).
setopt pipe_fail

if [[ $# -lt 1 || -z $1 ]]; then
  echo "usage: zsh run-latest.zsh <filename-pattern>" >&2
  echo "  runs the newest *<pattern>*.zsh found in a Downloads directory" >&2
  exit 2
fi
PATTERN=$1
LOG_ROOT=${LOG_ROOT:-~/run-latest-logs}

# Downloads may be ~/storage/downloads (termux-setup-storage),
# /sdcard/Download (Android default, singular), /sdcard/Downloads, or
# ~/Downloads. Search all that exist.
DL_DIRS=()
for d in ~/storage/downloads /storage/emulated/0/Download /sdcard/Download /storage/emulated/0/Downloads /sdcard/Downloads ~/Downloads; do
  [[ -d $d ]] && DL_DIRS+=($d)
done
[[ ${#DL_DIRS} -gt 0 ]] || { echo "No Downloads dir found. Run: termux-setup-storage"; exit 1; }
echo "Downloads dirs: $DL_DIRS"
STAMP=$(date +%Y%m%d-%H%M%S)

# Partial-name match: PATTERN is a substring. Newest first, de-duplicated
# by basename across dirs, never matching this runner itself.
typeset -a MATCHES
MATCHES=($(for d in $DL_DIRS; do ls -t $d/*${~PATTERN}*.zsh 2>/dev/null; done \
  | grep -v '/run-latest.zsh$' | awk -F/ '!seen[$NF]++'))
if [[ ${#MATCHES} -eq 0 ]]; then
  echo "No script matching '*$PATTERN*' in: $DL_DIRS"
  for d in $DL_DIRS; do ls -t $d/*.zsh 2>/dev/null | head -5; done
  exit 1
fi
if [[ ${#MATCHES} -eq 1 ]]; then
  SCRIPT=$MATCHES[1]
elif command -v fzf >/dev/null; then
  SCRIPT=$(printf '%s\n' $MATCHES | fzf --prompt="run which? " --height=40% --reverse)
  [[ -n $SCRIPT ]] || { echo "cancelled"; exit 1; }
else
  echo "Multiple matches for '*$PATTERN*' (newest first):"
  PS3="choose number: "
  select SCRIPT in $MATCHES; do [[ -n $SCRIPT ]] && break; done
fi

# Logs go back to the same Downloads the script came from.
DOWNLOADS=${SCRIPT:h}
NAME=${SCRIPT:t:r}
LOGDIR=$LOG_ROOT/${NAME}-${STAMP}
mkdir -p $LOGDIR
echo "Running: $SCRIPT"
echo "Logs by logical step -> $LOGDIR"

# Status heartbeat every 10s: elapsed, current logical step, last line.
# Long silent installs otherwise look hung on a phone.
(
  SECONDS=0
  while sleep 10; do
    STEP=$(grep -E "^== .* ==$" $LOGDIR/full.log 2>/dev/null | tail -1)
    LAST=$(tail -1 $LOGDIR/full.log 2>/dev/null | cut -c1-100)
    echo "[status +${SECONDS}s] ${STEP:-starting} | $LAST"
  done
) &
HEARTBEAT=$!
zsh "$SCRIPT" 2>&1 | tee $LOGDIR/full.log
STATUS=${pipestatus[1]}
kill $HEARTBEAT 2>/dev/null

# Split full log at "== ... ==" step headers into named segment files.
awk -v dir="$LOGDIR" '
  /^== .* ==$/ {
    n++
    title=$0; gsub(/^== | ==$/, "", title)
    slug=title; gsub(/[^A-Za-z0-9]+/, "-", slug)
    file=sprintf("%s/step-%02d-%s.log", dir, n, slug)
  }
  { if (n==0) { n=1; file=dir "/step-01-preamble.log" } print >> file }
' $LOGDIR/full.log

# Summary: each step, line count, errors found in it.
{
  echo "script: $SCRIPT"
  echo "exit: $STATUS"
  for seg in $LOGDIR/step-*.log; do
    errs=$(grep -ciE "error|failed|traceback|modulenotfound" $seg)
    echo "${seg:t}: $(wc -l < $seg) lines, $errs error-ish lines"
  done
} | tee $LOGDIR/summary.txt

cp $LOGDIR/full.log $DOWNLOADS/${NAME}-${STAMP}-full.log
cp $LOGDIR/summary.txt $DOWNLOADS/${NAME}-${STAMP}-summary.txt
for seg in $LOGDIR/step-*.log; do cp $seg $DOWNLOADS/${NAME}-${STAMP}-${seg:t}; done
echo "Logs in Downloads: ${NAME}-${STAMP}-summary.txt + step-*.log + full.log"
exit $STATUS
