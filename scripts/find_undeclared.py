#!/usr/bin/env python3
"""
scripts/find_undeclared.py
rewildingCities | environment maintenance

Finds packages the code USES that environment.yml does not DECLARE.

  python scripts/find_undeclared.py          # report, exit 1 if anything is missing
  python scripts/find_undeclared.py --all    # also list what is declared

Run it whenever code adds a new import. Anything it reports must either be
added to environment.yml, or added to the ALLOWED lists below WITH A REASON.
Standard library only, so it runs before the environment exists.
"""
import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".data",
             "build", "dist"}

# Import name -> conda-forge package name, where they differ.
PY_TO_CONDA = {
    "cv2": "opencv", "PIL": "pillow", "sklearn": "scikit-learn",
    "yaml": "pyyaml", "ee": "earthengine-api", "torch": "pytorch",
    "skimage": "scikit-image", "osgeo": "gdal",
    "dateutil": "python-dateutil", "bs4": "beautifulsoup4",
}

# Used by the code but deliberately NOT in environment.yml. Keep a reason.
ALLOWED_PY = {
    "fastapi": "optional: canopy/api web service only",
    "arcgis": "optional: canopy/visuals.py only",
    "pillow_heif": "optional: iPhone HEIC photos, imported lazily on purpose",
    "geopandas": "optional: demo/render_choropleth.py only",
    "matplotlib": "optional: demo/render_choropleth.py only",
    "boto3": "optional: garden/experiments/in-the-cloud (packages its own deps)",
    "pytest": "dev only: tests/",
}
ALLOWED_R = {
    "landscapemetrics": "installed from CRAN by the setup steps (C-29: no "
                        "Apple Silicon build on conda-forge); code treats it as optional",
}

BASE_R = {"base", "stats", "utils", "methods", "grDevices", "graphics",
          "tools", "parallel", "grid", "datasets", "compiler", "splines",
          "tcltk", "stats4"}
R_PAT = re.compile(r"(?:library|require|requireNamespace)\(\s*[\"']?"
                   r"([A-Za-z][A-Za-z0-9.]*)|\b([A-Za-z][A-Za-z0-9.]*)::")


def declared_packages():
    names = set()
    with open(os.path.join(ROOT, "environment.yml"), encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r"^\s*-\s*([A-Za-z0-9_.\-]+)", line)
            if m:
                names.add(re.split(r"[=<>]", m.group(1))[0].lower())
    return names


def walk(exts):
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in fns:
            if fn.endswith(exts):
                yield os.path.join(dp, fn)


def local_module_names():
    """Every .py file and package folder in the repo counts as local."""
    names = {d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d))}
    for p in walk((".py",)):
        names.add(os.path.splitext(os.path.basename(p))[0])
        names.add(os.path.basename(os.path.dirname(p)))
    return names


def scan():
    std = set(sys.stdlib_module_names)
    local = local_module_names()
    py, rr = {}, {}
    for p in walk((".py",)):
        try:
            tree = ast.parse(open(p, encoding="utf-8").read())
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module]
            for m in mods:
                top = m.split(".")[0]
                if top not in std and top not in local:
                    py.setdefault(top, set()).add(os.path.relpath(p, ROOT))
    for p in walk((".R", ".r")):
        for line in open(p, encoding="utf-8", errors="ignore"):
            code = line.split("#")[0]
            for a, b in R_PAT.findall(code):
                name = a or b
                if name not in BASE_R and name != "rewildr":
                    rr.setdefault(name, set()).add(os.path.relpath(p, ROOT))
    return py, rr


def main(argv=None):
    show_all = "--all" in (argv or sys.argv[1:])
    declared = declared_packages()
    py, rr = scan()
    missing = []

    def report(title, found, to_conda, allowed):
        print(f"\n=== {title} ===")
        for name in sorted(found, key=str.lower):
            conda = to_conda(name)
            files = sorted(found[name])
            if conda in declared:
                if show_all:
                    print(f"  declared  {name:18} ({len(files)} files)")
            elif name in allowed:
                print(f"  allowed   {name:18} {allowed[name]}")
            else:
                print(f"  MISSING   {name:18} -> add '{conda}' to environment.yml"
                      f"  (used in {files[0]}{' +' + str(len(files)-1) if len(files) > 1 else ''})")
                missing.append(conda)

    report("Python", py, lambda n: PY_TO_CONDA.get(n, n.lower()), ALLOWED_PY)
    report("R", rr, lambda n: "r-" + n.lower(), ALLOWED_R)
    print()
    if missing:
        print(f"FAIL: {len(missing)} package(s) used but not declared: {', '.join(missing)}")
        print("Fix: add each to environment.yml, or to ALLOWED_* in this script with a reason.")
        return 1
    print("PASS: every package the code uses is declared (or allowed with a reason).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
