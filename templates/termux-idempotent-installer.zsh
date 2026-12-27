# termux-idempotent-installer.zsh — template for on-device (Termux/zsh)
# installers that are safe to re-run: every step checks its cache first,
# network steps retry with backoff, native Python deps come from Termux
# packages / TUR wheels, everything else installs one-by-one with a
# timeout so a single failure cannot abort the batch.
# Recipe + failure table: docs/termux-python-native-deps.md
#
# Usage:
#   zsh termux-idempotent-installer.zsh [pure-python-pkg ...]
#   VENV=~/app-venv TERMUX_PKGS="python-torch python-onnxruntime" \
#     zsh termux-idempotent-installer.zsh librosa soundfile pydub
#
# Env knobs:
#   VENV           venv path            (default ~/app-venv)
#   TERMUX_PKGS    native Termux pkgs   (default "python-numpy")
#   TUR_PKGS       TUR-wheel pkgs       (default "")
#   VERIFY_IMPORT  module to import at the end (default "")
#   UPDATE=1       upgrade uv-managed tool instead of skipping if present
#   SKIP_START=1   setup only (for templates that also start a server)
#
# Copy this file, rename it for your app, fill in the package lists.
# Keep the "== N/M ==" step headers: scripts/termux/run-latest.zsh splits
# logs on them.

setopt pipe_fail
# NOTE: no `set -e` — each step handles its own errors so one flaky
# network call doesn't abort the whole run; failures print what to retry.

VENV=${VENV:-~/app-venv}
TERMUX_PKGS=${TERMUX_PKGS:-python-numpy}
TUR_PKGS=${TUR_PKGS:-}
TUR_INDEX=https://termux-user-repository.github.io/pypi/
export UV_LINK_MODE=copy
export PATH="$HOME/.local/bin:$PATH"
typeset -a PURE_PKGS FAILED
PURE_PKGS=($@)

log()  { print -P "%F{cyan}[install]%f $*"; }
ok()   { print -P "%F{green}  ok%f $*"; }
warn() { print -P "%F{yellow}  !!%f $*"; }
die()  { print -P "%F{red}FAIL%f $*"; exit 1; }

# retry <attempts> <command...> — backoff for network steps
retry() {
  local attempts=$1; shift
  local i=1 delay=2
  while (( i <= attempts )); do
    "$@" && return 0
    warn "attempt $i/$attempts failed: $*"
    (( i == attempts )) && return 1
    sleep $delay; delay=$(( delay * 2 )); (( delay > 30 )) && delay=30
    (( i++ ))
  done
}

command -v termux-wake-lock >/dev/null && termux-wake-lock

echo "== 1/6 base packages (python, uv) =="
missing=()
command -v python3 >/dev/null || missing+=(python)
command -v curl    >/dev/null || missing+=(curl)
if (( ${#missing[@]} )); then
  retry 3 pkg install -y $missing \
    || die "pkg install failed — check network, then re-run (finished steps are cached)."
else
  ok "base present ($(python3 --version 2>&1))"
fi
if command -v uv >/dev/null; then
  ok "uv present ($(uv --version))"
else
  retry 3 pkg install -y uv || retry 3 pip install uv \
    || die "could not install uv — check network and re-run."
  ok "uv installed ($(uv --version))"
fi

echo "== 2/6 native deps from Termux (no Android wheels on PyPI) =="
# torch/onnxruntime/numpy/scipy class packages: Termux build or nothing.
# Some live in x11-repo; retry once after enabling it.
retry 2 pkg install -y ${=TERMUX_PKGS} || {
  pkg install -y x11-repo && retry 2 pkg install -y ${=TERMUX_PKGS}
} || die "Termux native packages failed: $TERMUX_PKGS"
ok "native packages installed"

echo "== 3/6 uv venv on system python, inheriting system packages =="
# --python: Termux python, NOT uv's downloaded CPython.
# --system-site-packages: inherit the native Termux packages from step 2.
[[ -d $VENV ]] || uv venv --python "$(command -v python3)" \
  --system-site-packages $VENV
ok "venv at $VENV ($($VENV/bin/python --version 2>&1))"

echo "== 4/6 pure-python deps, one by one, --no-deps, 120s timeout =="
# --no-deps: the resolver ignores --system-site-packages, so anything
# depending on a native package would fail resolution; list deps fully.
# One by one: a single source-build failure must not abort the batch.
for pkg in $PURE_PKGS; do
  mod=${pkg%%[=<>\[]*}; mod=${mod//-/_}
  if $VENV/bin/python -c "import $mod" 2>/dev/null && [[ -z ${UPDATE:-} ]]; then
    ok "$pkg present"
    continue
  fi
  if timeout 120 uv pip install --python $VENV/bin/python --no-deps "$pkg" \
       >/dev/null 2>&1; then
    ok "$pkg"
  else
    warn "SKIP (failed): $pkg"
    FAILED+=($pkg)
  fi
done
echo "skipped: ${FAILED[*]:-none}"

echo "== 5/6 TUR prebuilt wheels (native, not in Termux repos) =="
for pkg in ${=TUR_PKGS}; do
  if timeout 180 uv pip install --python $VENV/bin/python --no-deps \
       --extra-index-url $TUR_INDEX "$pkg"; then
    ok "$pkg"
  else
    warn "SKIP (failed): $pkg"
    FAILED+=($pkg)
  fi
done

echo "== 6/6 verify by import (the real test) =="
if [[ -n ${VERIFY_IMPORT:-} ]]; then
  $VENV/bin/python -c "import $VERIFY_IMPORT; print('$VERIFY_IMPORT import OK')" \
    || die "verify import failed: $VERIFY_IMPORT (skipped: ${FAILED[*]:-none})"
else
  $VENV/bin/python -c "import sys; print('python', sys.version)"
fi
echo "Done. venv: $VENV  skipped: ${FAILED[*]:-none}"
echo "Record versions + any stubs in your Termux setup changelog."
