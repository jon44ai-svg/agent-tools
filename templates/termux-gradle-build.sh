#!/data/data/com.termux/files/usr/bin/bash
# termux-gradle-build.sh — TEMPLATE: build an Android app with Gradle in
# Termux. Copy it into your project, replace <APP> / <TASK> placeholders
# (or set the env vars), and delete this banner.
#
# Usage (in Termux, from your Termux home — NOT /sdcard, which is noexec):
#   bash termux-gradle-build.sh            # build only
#   bash termux-gradle-build.sh install    # build, then open the APK
#
# Idempotent/resumable: re-running skips nothing explicitly, but Gradle
# continues incrementally from its cache — a warm rebuild should show
# UP-TO-DATE / FROM-CACHE markers in the log (step 4 counts them; zero
# markers on a rebuild means the warm path was NOT taken, investigate
# before assuming). First run downloads the JDK/SDK/Gradle/dependencies,
# so keep the phone plugged in and Termux in the foreground.
#
# Env overrides: APP_NAME, GRADLE_TASK, VERSION, PROJECT_DIR, WORKERS,
# GRADLE_HEAP_MB, KOTLIN_HEAP_MB, GRADLE_USER_HOME, HEARTBEAT_SEC.
set -u
set -o pipefail

APP_NAME="${APP_NAME:-<APP>}"
GRADLE_TASK="${GRADLE_TASK:-<TASK>}"          # e.g. assembleDebug
VERSION="${VERSION:-0.0.0}"
PROJECT_DIR="${PROJECT_DIR:-$PWD}"
WORKERS="${WORKERS:-2}"
GRADLE_HEAP_MB="${GRADLE_HEAP_MB:-2048}"
KOTLIN_HEAP_MB="${KOTLIN_HEAP_MB:-2048}"
export GRADLE_USER_HOME="${GRADLE_USER_HOME:-$HOME/.cache/gradle}"
HEARTBEAT_SEC="${HEARTBEAT_SEC:-30}"
LOG="$PROJECT_DIR/build.log"
OUT_NAME="${APP_NAME}-v${VERSION}.apk"        # versioned: same-name
                                              # downloads get "(n)" suffixes

step() { echo "== $1/$2 $3 =="; }
TOTAL=5

step 1 $TOTAL "preflight"
case "$PROJECT_DIR" in
  /storage/*|/sdcard/*)
    echo "ERROR: project is on shared storage (noexec)." >&2
    echo "Move it into Termux home (~) and build there." >&2
    exit 1 ;;
esac
[ -x "$PROJECT_DIR/gradlew" ] || {
  echo "ERROR: no executable gradlew in $PROJECT_DIR" >&2; exit 1; }
[ "$(uname -m)" = "aarch64" ] || \
  echo "WARNING: uname -m is $(uname -m), expected aarch64."
df -h "$HOME" | tail -1
echo "Free space above should cover SDK + Gradle cache + build output."

# Single-build lock: two builds in one tree corrupt each other.
LOCK_DIR="$HOME/.cache/${APP_NAME}-build.lock.d"
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "ERROR: another build may be running (lock: $LOCK_DIR)." >&2
  echo "If none is, remove it: rmdir $LOCK_DIR" >&2
  exit 1
fi
HEARTBEAT_PID=""
cleanup() {
  [ -n "$HEARTBEAT_PID" ] && kill "$HEARTBEAT_PID" 2>/dev/null
  command -v termux-wake-unlock >/dev/null 2>&1 && termux-wake-unlock || true
  rmdir "$LOCK_DIR" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock || true

step 2 $TOTAL "caches"
mkdir -p "$GRADLE_USER_HOME" "$HOME/.cache/${APP_NAME}-build"
echo "GRADLE_USER_HOME=$GRADLE_USER_HOME (keep it: deleting = cold build)"

step 3 $TOTAL "gradle $GRADLE_TASK"
START=$(date +%s)
( while sleep "$HEARTBEAT_SEC"; do
    echo "heartbeat: building $(( $(date +%s) - START ))s elapsed"
  done ) &
HEARTBEAT_PID=$!
cd "$PROJECT_DIR"
./gradlew "$GRADLE_TASK" \
  --max-workers="$WORKERS" \
  -Dorg.gradle.jvmargs="-Xmx${GRADLE_HEAP_MB}m" \
  -Dkotlin.daemon.jvm.options="-Xmx${KOTLIN_HEAP_MB}m" \
  2>&1 | tee -a "$LOG"
STATUS=${PIPESTATUS[0]}
kill "$HEARTBEAT_PID" 2>/dev/null; HEARTBEAT_PID=""
echo "gradle exit $STATUS after $(( $(date +%s) - START ))s"
[ "$STATUS" -eq 0 ] || { echo "BUILD FAILED — see $LOG" >&2; exit "$STATUS"; }

step 4 $TOTAL "warm-path check"
UPTODATE=$(grep -c 'UP-TO-DATE' "$LOG" || true)
FROMCACHE=$(grep -c 'FROM-CACHE' "$LOG" || true)
echo "UP-TO-DATE markers: $UPTODATE, FROM-CACHE markers: $FROMCACHE"
echo "(both zero on a rebuild = cold path; check cache dirs survived)"

step 5 $TOTAL "package"
APK=$(find "$PROJECT_DIR" -path '*/outputs/apk/*' -name '*.apk' \
        -newer "$PROJECT_DIR/gradlew" 2>/dev/null | head -1)
[ -n "$APK" ] || { echo "ERROR: no APK found under outputs/apk" >&2; exit 1; }
cp -f "$APK" "$PROJECT_DIR/$OUT_NAME"
echo "BUILD OK: $PROJECT_DIR/$OUT_NAME"
if [ "${1:-}" = "install" ]; then
  command -v termux-open >/dev/null 2>&1 && \
    termux-open "$PROJECT_DIR/$OUT_NAME" || \
    echo "termux-open unavailable; open $OUT_NAME manually to install."
fi
