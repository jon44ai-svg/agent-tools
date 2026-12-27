# Python native dependencies in Termux (Android): the working recipe

How to run a Python package with heavy native dependencies (torch,
onnxruntime, numba/llvmlite, scikit-learn, …) inside Termux on Android,
distilled from a multi-step on-device install that eventually worked.
Template: [templates/termux-idempotent-installer.zsh](../templates/termux-idempotent-installer.zsh).
Runner with step-split logs: [scripts/termux/run-latest.zsh](../scripts/termux/run-latest.zsh).

## The core fact

**PyPI has no Android wheels for torch or onnxruntime** (nor for several
other native packages). Any resolver run that tries to fetch them from
PyPI fails — including `uv tool install <pkg>`, which creates an isolated
environment with its own CPython and then cannot resolve the native
dependency at any version. The working sources on Android are, in order:

1. **Termux packages** — `pkg install python-torch python-onnxruntime
   python-numpy python-scipy …` (some live in the `x11-repo`; if a
   package is not found, `pkg install -y x11-repo` and retry).
2. **TUR (Termux User Repository) PyPI index** —
   `https://termux-user-repository.github.io/pypi/` carries prebuilt
   Android wheels for packages Termux does not package (observed:
   numba/llvmlite/scikit-learn, onnx, protobuf). Use as
   `--extra-index-url`, pinned where versions matter.
3. **PyPI** — for pure-Python and light packages only.
4. **A stub** — for a package that is only *imported* on a code path you
   do not execute (see below).

## The recipe

```zsh
setopt pipe_fail
VENV=~/app-venv
export UV_LINK_MODE=copy

# 1. Native deps from Termux (the only Android builds that exist).
pkg install -y python-torch python-onnxruntime python-numpy python-scipy ffmpeg

# 2. uv venv on Termux's system python, inheriting system packages.
#    --python: NOT uv's downloaded CPython (wrong platform for the
#    Termux-built native modules). --system-site-packages: see torch.
[[ -d $VENV ]] || uv venv --python "$(command -v python3)" \
  --system-site-packages $VENV
$VENV/bin/python -c "import torch, onnxruntime; print(torch.__version__, onnxruntime.__version__)"

# 3. Everything else via uv, --no-deps, ONE PACKAGE AT A TIME (below).
for pkg in <pure-python-deps...>; do
  timeout 120 uv pip install --python $VENV/bin/python --no-deps "$pkg" \
    && echo "ok: $pkg" || echo "SKIP (failed): $pkg"
done

# 4. Native-risky leftovers from TUR prebuilt wheels, pinned.
timeout 180 uv pip install --python $VENV/bin/python --no-deps \
  --extra-index-url https://termux-user-repository.github.io/pypi/ \
  "llvmlite==<pinned>" numba scikit-learn

# 5. Verify by importing the real entry point — that is the test.
$VENV/bin/python -c "from <package>.<module> import <EntryPoint>; print('import OK')"
```

## Why each rule exists (failure table)

| Symptom | Cause | Fix |
|---|---|---|
| Resolver fails on torch/onnxruntime at every version | PyPI has no Android wheels; isolated env (uv tool / plain venv) cannot see Termux packages | Termux `pkg` for native deps + `uv venv --python $(command -v python3) --system-site-packages` |
| Resolution still fails inside the venv for anything depending on torch | The uv resolver ignores `--system-site-packages` when resolving | Install with `--no-deps` and list the full dependency set yourself; torch/onnxruntime are already satisfied by system packages |
| One package's source build (llvmlite, soxr, …) aborts the whole batch, nothing installs | Batch install is all-or-nothing | Install **one by one**, collect failures, report skips at the end; a skipped optional dep is survivable, an aborted batch is not |
| A package install hangs for many minutes (observed: a `-weekly` build, 545 s+) | Source build / broken wheel on Android | `timeout 120` per package (180 for TUR wheels); prefer the stable package over `-weekly` variants |
| `ffmpeg` runs but errors on a missing shared library | Termux package split (observed: missing `libjxl`) | `pkg install -y <missing-lib>` or `pkg upgrade -y <lib> ffmpeg`, then re-verify `ffmpeg -version` |
| Import of an optional helper fails (resampler, model-format lib) but the real work uses another engine | Package is imported at module load, only *called* on paths you don't run | Install a minimal stub module whose functions raise `NotImplementedError` with a clear message; the library falls back or never calls it |
| numba/sklearn needed but no Termux package and PyPI build fails | Native, not packaged | TUR prebuilt wheels via `--extra-index-url`, version-pinned |
| Re-running the installer redoes everything / a dropped connection restarts from zero | No cache checks | Idempotent steps: check-before-install (`import` probe, `[[ -d $VENV ]]`), retry network steps with backoff, keep uv's wheel cache (`UV_LINK_MODE=copy` avoids hardlink issues across filesystems) |

## Stub pattern (use sparingly, label loudly)

```zsh
$VENV/bin/python -c "import soxr" 2>/dev/null || {
  SITE=$($VENV/bin/python -c "import site; print(site.getsitepackages()[0])")
  mkdir -p $SITE/soxr
  cat > $SITE/soxr/__init__.py <<'PY'
"""Stub: soxr cannot build on Android; callers fall back to resampy."""
__version__ = "0.0.0-stub"
def __getattr__(name):
    def _missing(*a, **k):
        raise NotImplementedError(f"soxr stub: {name} not available on Termux")
    return _missing
PY
}
```

A stub is only legitimate when the package is import-time-only for your
path and the fallback is real. If anything actually calls it, the
`NotImplementedError` must surface — never stub a function to silently
return wrong results.

## Operating rules for device installers

- **Step headers** `== N/M <title> ==` on every step, so logs split into
  logical segments (run-latest.zsh) and a pasted log shows exactly where
  it stopped.
- **Idempotent + resumable**: every step checks its cache first; killing
  Termux or losing network means "run it again", not "start over".
- **No `set -e`**: each step handles its own errors; one flaky network
  call must not abort the run. `setopt pipe_fail` so pipelines still
  report failure.
- **Wake-lock** for long installs/servers:
  `command -v termux-wake-lock >/dev/null && termux-wake-lock`.
- **Verify by import + version print** at the end of each native step,
  and print versions of torch/onnxruntime/etc. in the final summary —
  "installed" is not "imports".
- **Keep a setup changelog** (Python version, uv version, Termux
  packages, stubs installed) updated on every change; the next debugging
  session starts from it, not from memory.
- Termux has no `/tmp` and no `/usr/bin/env` in some setups: use `~/…`
  temp paths and run scripts as `zsh script.zsh`, not via shebang.

## What not to do

- Don't `pip install torch` / `onnxruntime` hoping for a wheel; there
  isn't one, and the failure wastes a long resolver run.
- Don't batch-install the full dependency list in one uv/pip call.
- Don't build llvmlite/numba from source on-device; TUR wheels or skip.
- Don't let the venv use a downloaded CPython of a different version
  than Termux's Python — native modules are built for the system one.
