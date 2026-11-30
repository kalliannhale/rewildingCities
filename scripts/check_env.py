#!/usr/bin/env python3
"""
scripts/check_env.py
rewildingCities | environment maintenance

Checks that the 'rewilding' environment is healthy. Run it INSIDE the env:

  conda activate rewilding
  python scripts/check_env.py

It never changes anything. Each check prints PASS / FAIL / WARN with a hint;
the exit code is the number of FAILs (0 = healthy). It also saves a snapshot
of every package version to compost/logs/ and reports what changed since the
last snapshot, so silent version drift is visible.

Checks:
  1. channels    environment.yml uses conda-forge + nodefaults, never defaults
  2. sources     every installed conda package came from conda-forge
  3. python      every declared Python package imports
  4. r           every R package the code needs loads (incl. CRAN + rewildr)
  5. readers     canopy.pr_io.read_table reads CSV, Parquet and Excel
  6. declared    no package is used by the code but missing from environment.yml
  7. dry-run     the README's NYC experiment validates
  8. drift       versions changed since the last snapshot (informational)
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

ENV_NAME = os.environ.get("REWILDING_ENV", "rewilding")
LOG_DIR = os.path.join(ROOT, "compost", "logs")
EXPERIMENT = "plots/nyc/experiments/nyc_park_cooling_pedestrian.yml"

PY_IMPORTS = ["yaml", "jsonschema", "duckdb", "referencing", "numpy", "pandas",
              "scipy", "pyarrow", "openpyxl", "rasterio", "shapely", "cv2",
              "PIL", "sklearn", "joblib", "torch", "torchvision", "requests",
              "ee"]
R_PACKAGES = ["sf", "terra", "spdep", "exactextractr", "MASS", "car", "lmtest",
              "dplyr", "jsonlite", "arrow", "yaml", "landscapemetrics", "rewildr"]

results = []


def record(status, name, detail="", hint=""):
    results.append(status)
    print(f"[{status}] {name}" + (f": {detail}" if detail else ""))
    if hint and status != "PASS":
        print(f"         fix: {hint}")


def run(cmd, timeout=900):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except FileNotFoundError:
        return 127, f"not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"


def conda_exe():
    return os.environ.get("CONDA_EXE") or "conda"


# 1 ---------------------------------------------------------------------------
def check_channels():
    text = open("environment.yml", encoding="utf-8").read()
    block = re.search(r"^channels:\s*\n((?:\s+-.*\n)+)", text, re.M)
    chans = re.findall(r"-\s*([^\s#]+)", block.group(1)) if block else []
    if "defaults" in chans:
        record("FAIL", "channels", f"environment.yml lists 'defaults': {chans}",
               "remove '- defaults' from channels in environment.yml")
    elif chans[:1] != ["conda-forge"] or "nodefaults" not in chans:
        record("FAIL", "channels", f"expected [conda-forge, nodefaults], got {chans}",
               "channels must be '- conda-forge' then '- nodefaults'")
    else:
        record("PASS", "channels", "conda-forge + nodefaults")


# 2 ---------------------------------------------------------------------------
def conda_packages():
    code, out = run([conda_exe(), "list", "-n", ENV_NAME, "--json"])
    if code != 0:
        return None
    try:
        return json.loads(out[out.index("["):])
    except ValueError:
        return None


def check_sources(pkgs):
    if pkgs is None:
        record("FAIL", "sources", f"could not list the '{ENV_NAME}' environment",
               "is it built? run: bash scripts/rebuild_env.sh")
        return
    bad = [f"{p['name']} ({p.get('channel')})" for p in pkgs
           if p.get("channel") not in ("conda-forge", "pypi")]
    if bad:
        record("FAIL", "sources", f"{len(bad)} package(s) not from conda-forge: "
               + ", ".join(bad[:10]), "rebuild from scratch: bash scripts/rebuild_env.sh")
    else:
        record("PASS", "sources", f"all {len(pkgs)} packages from conda-forge/pypi")


# 3 ---------------------------------------------------------------------------
def check_python():
    failed = []
    for mod in PY_IMPORTS:
        try:
            __import__(mod)
        except Exception as e:  # noqa: BLE001 - we want every import failure
            failed.append(f"{mod} ({type(e).__name__}: {str(e)[:80]})")
    if failed:
        record("FAIL", "python", "; ".join(failed),
               "is the env active? (conda activate rewilding) else rebuild it")
    else:
        record("PASS", "python", f"{len(PY_IMPORTS)} packages import")


# 4 ---------------------------------------------------------------------------
def check_r():
    vec = ",".join(f"'{p}'" for p in R_PACKAGES)
    code, out = run(["Rscript", "-e",
                     f"m <- Filter(function(p) !requireNamespace(p, quietly=TRUE), c({vec}));"
                     " cat('MISSING:', paste(m, collapse=','), '\\n')"])
    if code == 127:
        record("FAIL", "r", "Rscript not found", "activate the env: conda activate rewilding")
        return
    m = re.search(r"MISSING:\s*(.*)", out)
    missing = [x for x in (m.group(1).strip().split(",") if m else ["?"]) if x]
    if not m:
        record("FAIL", "r", out.strip()[-300:], "R itself failed to start; rebuild the env")
    elif missing:
        hints = []
        if "landscapemetrics" in missing:
            hints.append("Rscript -e \"install.packages('landscapemetrics', repos='https://cloud.r-project.org')\"")
        if "rewildr" in missing:
            hints.append("R CMD INSTALL seeds/packages/rewildr")
        record("FAIL", "r", "cannot load: " + ", ".join(missing),
               " ; ".join(hints) or "add the r-<name> package to environment.yml")
    else:
        record("PASS", "r", f"{len(R_PACKAGES)} packages load")


# 5 ---------------------------------------------------------------------------
def check_readers():
    try:
        import pandas as pd
        from canopy.pr_io import read_table
        df = pd.DataFrame({"park": ["A", "B"], "PCI": [1.5, -0.3]})
        with tempfile.TemporaryDirectory() as d:
            for ext, write in ((".csv", lambda p: df.to_csv(p, index=False)),
                               (".parquet", lambda p: df.to_parquet(p)),
                               (".xlsx", lambda p: df.to_excel(p, index=False))):
                path = os.path.join(d, "t" + ext)
                write(path)
                got = read_table(path)
                assert list(got["park"]) == ["A", "B"], f"{ext} round-trip differs"
        record("PASS", "readers", "read_table reads .csv, .parquet, .xlsx")
    except SystemExit:
        record("FAIL", "readers", "read_table reported a failure (see JSON above)",
               "check openpyxl / pyarrow are installed")
    except Exception as e:  # noqa: BLE001
        record("FAIL", "readers", f"{type(e).__name__}: {e}",
               "check canopy/pr_io.py and that openpyxl / pyarrow are installed")


# 6 ---------------------------------------------------------------------------
def check_declared():
    code, out = run([sys.executable, os.path.join("scripts", "find_undeclared.py")])
    if code == 0:
        record("PASS", "declared", "no used-but-undeclared packages")
    else:
        lines = [l.strip() for l in out.splitlines() if "MISSING" in l]
        record("FAIL", "declared", "; ".join(lines) or out.strip()[-300:],
               "run python scripts/find_undeclared.py for details")


# 7 ---------------------------------------------------------------------------
def check_dry_run():
    code, out = run([sys.executable, "-m", "canopy.cli.experiment", EXPERIMENT, "--dry-run"])
    if code == 0 and "Validation passed" in out:
        record("PASS", "dry-run", "NYC experiment validates")
    else:
        record("FAIL", "dry-run", out.strip()[-500:],
               "read the error above; often a missing package or a schema change")


# 8 ---------------------------------------------------------------------------
def r_versions():
    code, out = run(["Rscript", "-e",
                     "ip <- installed.packages()[, c('Package','Version')];"
                     " for (i in seq_len(nrow(ip))) cat('RPKG', ip[i,1], ip[i,2], '\\n')"])
    return {f"R:{a}": b for a, b in re.findall(r"RPKG (\S+) (\S+)", out)} if code == 0 else {}


def check_drift(pkgs):
    os.makedirs(LOG_DIR, exist_ok=True)
    snap = {p["name"]: p["version"] for p in (pkgs or [])}
    snap.update(r_versions())
    previous = sorted(glob.glob(os.path.join(LOG_DIR, "env-snapshot-*.json")))
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(LOG_DIR, f"env-snapshot-{stamp}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"platform": sys.platform, "python": sys.version.split()[0],
                   "packages": snap}, fh, indent=1, sort_keys=True)
    if not previous:
        record("PASS", "drift", f"first snapshot saved ({len(snap)} packages): "
               f"{os.path.relpath(path, ROOT)}")
        return
    old = json.load(open(previous[-1], encoding="utf-8")).get("packages", {})
    changed = sorted(k for k in snap if k in old and snap[k] != old[k])
    added = sorted(set(snap) - set(old))
    removed = sorted(set(old) - set(snap))
    if not (changed or added or removed):
        record("PASS", "drift", "no version changes since last snapshot")
        return
    key = ["python", "r-base", "pandas", "numpy", "gdal", "libgdal-core",
           "rasterio", "r-sf", "r-terra", "pytorch"]
    big = [f"{k} {old[k]} -> {snap[k]}" for k in changed if k in key]
    record("WARN", "drift",
           f"{len(changed)} changed, {len(added)} added, {len(removed)} removed since "
           f"{os.path.basename(previous[-1])}" + (f"; key: {', '.join(big)}" if big else ""),
           "expected after a rebuild; if something now breaks, compare the two "
           "snapshot files in compost/logs/")


def main():
    print(f"rewildingCities environment check  ({dt.datetime.now():%Y-%m-%d %H:%M}, "
          f"{sys.platform}, Python {sys.version.split()[0]})")
    print(f"env: {os.environ.get('CONDA_DEFAULT_ENV', '?')}  (expected: {ENV_NAME})\n")
    if os.environ.get("CONDA_DEFAULT_ENV") not in (ENV_NAME, None):
        print(f"WARNING: active env is not '{ENV_NAME}'. Run: conda activate {ENV_NAME}\n")
    pkgs = conda_packages()
    check_channels()
    check_sources(pkgs)
    check_python()
    check_r()
    check_readers()
    check_declared()
    if "--skip-dry-run" not in sys.argv:
        check_dry_run()
    check_drift(pkgs)
    fails = results.count("FAIL")
    print(f"\n{len(results) - fails} passed/warned, {fails} failed.")
    print("HEALTHY" if fails == 0 else "NOT HEALTHY: fix the FAIL lines above, top to bottom.")
    return fails


if __name__ == "__main__":
    sys.exit(main())
