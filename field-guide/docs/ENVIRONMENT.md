# The rewilding environment: setup, updates and test plan

The `rewilding` conda environment holds everything the project needs: Python,
R, and the geospatial libraries (GDAL, GEOS, PROJ) they share. This guide is
for anyone who sets it up or changes it.

**Rule of thumb: never patch the environment by hand. Change `environment.yml`,
then rebuild from scratch.** A hand-patched environment works on one laptop and
nowhere else.

## Set up (first time)

1. Install [Miniforge](https://github.com/conda-forge/miniforge) (not Anaconda
   or Miniconda), then open a new terminal.
2. From the project folder:

   ```bash
   bash scripts/rebuild_env.sh
   conda activate rewilding
   ```

   On Windows, run it from **Git Bash** (comes with Git for Windows) after
   `conda init bash`, or follow the README steps by hand in Miniforge Prompt.

It takes 15 to 25 minutes. It ends with `HEALTHY` or `STOPPED at step N` plus
what to do. A full log is saved in `compost/logs/rebuild-<date>.log`.

## The three scripts

| Script | What it does | When |
|---|---|---|
| `scripts/rebuild_env.sh` | Deletes and rebuilds the env, installs the R packages that do not come from conda, runs the health check | First setup; after any change to `environment.yml` |
| `scripts/check_env.py` | 8 read-only checks (below); saves a version snapshot | Any time something feels off: `python scripts/check_env.py` |
| `scripts/find_undeclared.py` | Lists packages the code imports that `environment.yml` does not declare | After adding an import; runs inside the health check too |

Options: `rebuild_env.sh --yes` (no questions), `--keep` (redo only the R steps
and the checks on the existing env). `check_env.py --skip-dry-run` skips the
slowest check.

## Automatic check (GitHub Actions)

`.github/workflows/environment.yml` rebuilds the environment from scratch on
macOS (Apple Silicon), Linux and Windows and runs `scripts/check_env.py`. It
runs when `environment.yml`, `scripts/`, `canopy/`, `rewildr` or
`pyproject.toml` change, every Monday (to catch drift), and on demand from the
repository's **Actions** tab ("environment" → "Run workflow"). A red result
names the platform and the failing check; the job's logs and version snapshot
are attached to the run under "Artifacts".

## How to change the environment

1. Make a branch: `git checkout -b env-<what-you-change>`.
2. Edit `environment.yml`. Add a short comment on the line saying why.
3. Before adding a package, check it exists on conda-forge for **every**
   platform, not just yours:

   ```bash
   for p in osx-arm64 osx-64 linux-64 win-64; do
     echo "== $p"; conda search -c conda-forge <package> --platform $p | tail -1
   done
   ```

   If one platform has nothing (as with `r-landscapemetrics` on osx-arm64,
   issue C-29), do not add it to `environment.yml`: install it from CRAN or
   PyPI in `rebuild_env.sh` step 3 and add it to `ALLOWED_*` in
   `find_undeclared.py` with the reason.
4. Rebuild and check: `conda deactivate && bash scripts/rebuild_env.sh`.
5. Work through the test plan below.
6. Commit `environment.yml` (and any script change) together, with a message
   saying what changed and why. Record the decision in the decisions log.

## Test plan: what to check every time the environment changes

Run `bash scripts/rebuild_env.sh`. It covers checks 1 to 8 automatically;
you do 9 to 12 by hand.

| # | Check | Pass means | If it fails |
|---|---|---|---|
| 1 | channels | `environment.yml` lists `conda-forge` then `nodefaults`, never `defaults` | Restore those two lines |
| 2 | sources | Every installed package came from conda-forge | Rebuild from scratch; check nobody added another channel |
| 3 | python | All declared Python packages import | Usually a broken build: `conda clean --all`, rebuild |
| 4 | r | sf, terra, arrow, yaml, landscapemetrics, rewildr and the rest load | Missing CRAN package: rerun step 3; missing conda one: add `r-<name>` |
| 5 | readers | `canopy.pr_io.read_table` reads CSV, Parquet and Excel | openpyxl or pyarrow missing or broken |
| 6 | declared | No package is used but undeclared | Add it to `environment.yml`, or to `ALLOWED_*` with a reason |
| 7 | dry-run | The NYC experiment validates | Read the error; often a package or schema change |
| 8 | drift | Shows which versions changed since the last snapshot | WARN is normal after a rebuild. If something broke, compare the two `compost/logs/env-snapshot-*.json` files to find what moved |
| 9 | full run | `python -m canopy.cli.experiment plots/nyc/experiments/nyc_park_cooling_pedestrian.yml --profile dev` completes (needs `plots/nyc/.data/lst_summer.tif`) | A package changed behaviour; check the drift list |
| 10 | results | The dev run's PCI numbers are close to the last known-good run | Investigate before merging: results must not silently change |
| 11 | other platform | The automatic check (GitHub Actions) is green on macOS, Linux and Windows | Read that platform's log; often a package missing for that platform |
| 12 | docs | README and this guide still match what you did | Update them in the same commit |

## Known issues and drift to expect

- **SafetyError ... r-base ... appears to be corrupted**: R edits a file in
  conda's package cache. Harmless; clear it with `conda clean --all`.
  `rebuild_env.sh` does this automatically if creation fails.
- **Versions float.** `environment.yml` does not pin versions, so a rebuild a
  month later can pick up a new R or GDAL (R went 4.5.3 to 4.4.3 between two
  builds in November 2026). The drift check makes this visible. If a release
  needs exact reproducibility, save `conda list --explicit > env-lock-<platform>.txt`
  at release time.
- **README's `install.packages(c('sf', 'terra', 'lwgeom'))` line** fails on the
  conda route (it tries to rebuild what conda already installed). Not needed:
  conda provides sf and terra, and lwgeom is optional.
- **Docker**: the `Dockerfile` uses pip and `requirements.txt` (which no longer
  exists), not this environment. It is not covered by these checks yet.
