#!/usr/bin/env bash
# scripts/rebuild_env.sh
# rewildingCities | environment maintenance
#
# Rebuilds the 'rewilding' conda environment FROM SCRATCH and checks it.
# Run from anywhere (macOS / Linux / Git Bash on Windows), with Miniforge installed:
#
#   bash scripts/rebuild_env.sh          # asks before deleting the old env
#   bash scripts/rebuild_env.sh --yes    # no questions (for automation)
#   bash scripts/rebuild_env.sh --keep   # skip delete/create; redo only the R steps + checks
#
# Every step stops with a plain-language message if it fails.
# A full log is written to compost/logs/rebuild-<date>.log.

set -euo pipefail

ENV_NAME="${REWILDING_ENV:-rewilding}"
YES=0; KEEP=0
for arg in "$@"; do
  case "$arg" in
    --yes|-y) YES=1 ;;
    --keep)   KEEP=1 ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)"; exit 2 ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p compost/logs
LOG="compost/logs/rebuild-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1

step() { echo; echo "=== [$1] $2"; }
die()  { echo; echo "STOPPED at step $1: $2"; echo "Fix: $3"; echo "Full log: $LOG"; exit 1; }
inenv() { conda run --no-capture-output -n "$ENV_NAME" "$@"; }

echo "rewildingCities environment rebuild  $(date '+%Y-%m-%d %H:%M')"
echo "project: $ROOT   env: $ENV_NAME   system: $(uname -s) $(uname -m)"

# --- 0. preflight -----------------------------------------------------------
step 0 "Preflight"
command -v conda >/dev/null 2>&1 || die 0 "conda not found" \
  "install Miniforge (https://github.com/conda-forge/miniforge), then open a NEW terminal"
[ -f environment.yml ] || die 0 "environment.yml not found in $ROOT" "run this from the project"
grep -qE '^\s*-\s*nodefaults' environment.yml || die 0 \
  "environment.yml is missing '- nodefaults'" "add '  - nodefaults' under channels (see field-guide/docs/ENVIRONMENT.md)"
if conda config --show channels 2>/dev/null | grep -qE '^\s*-\s*defaults\s*$'; then
  echo "note: your conda settings include 'defaults'. That's fine: environment.yml's 'nodefaults' blocks it."
fi
echo "conda: $(conda --version)"
echo "branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')  commit: $(git rev-parse --short HEAD 2>/dev/null || echo '?')"
if ! git diff --quiet -- environment.yml 2>/dev/null; then
  echo "note: environment.yml has UNCOMMITTED changes; you are testing those."
fi

# --- 1. remove the old env ---------------------------------------------------
if [ "$KEEP" -eq 0 ]; then
  step 1 "Remove old '$ENV_NAME' environment (if any)"
  if conda env list | awk '{print $1}' | grep -qx "$ENV_NAME"; then
    if [ "$YES" -eq 0 ]; then
      read -r -p "Delete and rebuild '$ENV_NAME'? Your project files and data are NOT touched. [y/N] " ans
      [[ "$ans" =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }
    fi
    [ "${CONDA_DEFAULT_ENV:-}" = "$ENV_NAME" ] && die 1 "'$ENV_NAME' is active in this terminal" \
      "run 'conda deactivate' first, then run this script again"
    conda env remove -n "$ENV_NAME" -y || die 1 "could not remove the old env" \
      "close other terminals using it; run 'conda deactivate'; try again"
  else
    echo "no existing env, nothing to remove"
  fi

  # --- 2. create it -----------------------------------------------------------
  step 2 "Create '$ENV_NAME' from environment.yml (10-20 minutes)"
  if ! conda env create -n "$ENV_NAME" -f environment.yml; then
    if grep -q "SafetyError\|appears to be corrupted" "$LOG"; then
      echo "Conda's package cache looks damaged; clearing it and retrying once."
      conda clean --all -y
      conda env remove -n "$ENV_NAME" -y >/dev/null 2>&1 || true
      conda env create -n "$ENV_NAME" -f environment.yml || die 2 "env creation failed twice" \
        "read the error above; PackagesNotFoundInChannelsError = a package has no build for this computer (like C-29)"
    else
      die 2 "env creation failed" \
        "read the error above; PackagesNotFoundInChannelsError = a package has no build for this computer (like C-29)"
    fi
  fi
else
  step 1-2 "Skipped (--keep): using the existing '$ENV_NAME'"
fi

# --- 3. R packages that do not come from conda --------------------------------
step 3 "Install landscapemetrics from CRAN (C-29)"
inenv Rscript -e "if (!requireNamespace('landscapemetrics', quietly=TRUE)) install.packages('landscapemetrics', repos='https://cloud.r-project.org') else cat('already installed\n')" \
  || die 3 "landscapemetrics did not install" "check your internet connection; see the R error above"

step 4 "Install the project's R package (rewildr)"
inenv R CMD INSTALL seeds/packages/rewildr || die 4 "rewildr did not install" \
  "an R package it needs is missing: read the error above, then add r-<name> to environment.yml"

# --- 5. check everything ------------------------------------------------------
step 5 "Health check"
if inenv python scripts/check_env.py; then
  echo; echo "DONE: '$ENV_NAME' rebuilt and healthy. Use it with: conda activate $ENV_NAME"
else
  die 5 "the health check found problems" "fix the FAIL lines above, top to bottom"
fi
echo "Full log: $LOG"
