"""
roots/metrics/score_recovery.py
Kalli A. Hale | November 2026 | rewildingCities

A fit to simulated data, against the truth it was drawn from (group 5,
D-431), for simulation_recovery: before the model is fit to the corpus, it
must find a theta that was planted (sprint 05: recovered theta tracks the
true theta within its intervals).

THE PASS RULE IS DECLARED. min_coverage and min_correlation have no
default. A recovery is the result hoped for, so the run writes down how
it is judged before it runs. Two quantities are judged, the ones the
report stands on: each section's theta, and each section's share of
comments contributing to the pattern (pi summed, the estimand of
CB-D35). Every other parameter is scored and never judged.

A SECTION'S SHARE is scored from realized_share_draws (D-432): each draw
flips each comment's coin from its pi, so the interval carries every
comment's own outcome. The planted share is the share of planted comments
whose true response fired, a realized share too.

WHERE THE TRUTH IS (D-437). simulate_responses writes its truth beside its
grid (<grid stem>_truth.json), because a step has one output and the
orchestrator registers only that one. So a run names the simulated grid,
and the truth is found beside it by simulate_responses' own truth_path, the
one definition of the name; it is refused unless its sections are the
grid's sections and its cells are among the grid's columns. A truth named
directly (by hand) is read as before. Naming both is refused: two answers
to one question.

WHAT IS COMPARABLE. When the fitted structure is not the planted one, rho,
gamma, the intercepts and the loadings are different quantities in the two
models: they are written as not_comparable and never scored. theta and the
shares are still scored.

Per quantity, over its elements (sections, factors, cells):
  coverage     the share of true values inside their central 95% interval
  correlation  Pearson's r of the posterior means with the true values
  bias         the mean of (posterior mean - true value)
  rmse         the root mean squared error of the posterior means
  pass         1 when coverage and correlation both meet the declared
               numbers (judged quantities only)

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"draws": <posterior_draws>, and one of "grid": <simulated_grid> (the truth is
            found beside it) or "truth": <simulation_truth .json>}
  output : recovery_scores (.csv): quantity, metric, value, threshold, n, note
  params : {"min_coverage": <required>, "min_correlation": <required>}
"""
import csv
import json

import numpy as np

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import measurement as ms
from roots.statistics.simulate_responses import truth_path

PRIMITIVE = "score_recovery"
FIELDS = ["quantity", "metric", "value", "threshold", "n", "note"]
JUDGED = ("theta_section", "section_share")


def truth_problems(grid_path, truth):
    """why a truth found beside a grid is not that grid's truth, or []. ~"""
    with open(grid_path, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        columns = set(rd.fieldnames or [])
        sections = {r.get("section_id", "") for r in rd}
    problems = []
    if sections != {str(x) for x in truth.get("sections", [])}:
        problems.append("its sections are not the grid's sections")
    missing = [c for c in truth.get("cells", []) if c not in columns]
    if missing:
        problems.append(f"{len(missing)} of its cells are not columns of the grid")
    return problems


def find_truth(inputs):
    """the truth's path and how it was found, from a grid or named. ~"""
    grid = get_input(inputs, "grid", required=False)
    named = get_input(inputs, "truth", required=False)
    if grid and named:
        primitive_failure("Two truths", "name the simulated grid or its truth, not both")
    if not grid and not named:
        primitive_failure("No truth", "name the simulated grid (its truth is found beside it) or the truth")
    if named:
        return named, None
    tp = truth_path(grid)
    if not tp.exists():
        primitive_failure("No truth beside the grid", f"{tp.name} is not beside {grid}; was it written by simulate_responses?")
    return str(tp), grid


def matched(draws, truth, names_draw, names_truth):
    """align draws (S x k) with true values by name. ~"""
    idx = [(list(names_draw).index(n), i) for i, n in enumerate(names_truth) if n in list(names_draw)]
    return draws[:, [a for a, _ in idx]], np.array([truth[b] for _, b in idx], dtype=float)


def score(name, draws, true):
    """-> (coverage, correlation, bias, rmse, n). ~"""
    if draws.size == 0 or len(true) == 0:
        return None
    lo, hi = ms.interval(draws, axis=0)
    mean = draws.mean(axis=0)
    cover = float(np.mean((true >= lo) & (true <= hi)))
    varies = len(true) > 2 and np.ptp(true) > 1e-9 and np.ptp(mean) > 1e-12
    corr = float(np.corrcoef(mean, true)[0, 1]) if varies else None
    bias = float(np.mean(mean - true))
    rmse = float(np.sqrt(np.mean((mean - true) ** 2)))
    return cover, corr, bias, rmse, len(true)


def recovery(arrays, meta, truth, min_cov, min_corr, seed=7):
    rows, verdicts = [], {}
    same = meta.get("fitted_structure") == truth.get("structure")
    sections = list(arrays["sections"])
    quantities = [("theta_section", ms.flat(arrays["theta_section"]), sections, truth["theta_section"],
                   truth["sections"])]
    members = [np.where(arrays["section_of"] == s)[0] for s in sections]
    pi = ms.flat(arrays["pi"]).astype(float)
    share = np.stack([ms.realized_share_draws(pi, arrays["weight"], m, seed, f"recovery|{s}")
                      for s, m in zip(sections, members)], axis=1)
    quantities.append(("section_share", share, sections, truth["section_share"], truth["sections"]))
    for key, names in (("g", "factors"), ("lam_target", "cells"), ("d", "cells"), ("a", "cells")):
        if key in arrays and key in truth:
            quantities.append((key, ms.flat(arrays[key]).reshape(-1, len(arrays[names])), list(arrays[names]),
                               truth[key], truth[names]))
    for key in ("gamma", "gamma_on", "rho"):
        if key in arrays and truth.get(key) is not None:
            quantities.append((key, ms.flat(arrays[key]).reshape(-1, 1), [key], [truth[key]], [key]))
    for name, draws, nd, tv, nt in quantities:
        if not same and name not in JUDGED:
            rows.append({"quantity": name, "metric": "not_comparable", "value": "", "n": len(nt),
                         "note": f"planted {truth.get('structure')}, fitted {meta.get('fitted_structure')}: "
                                 f"a different quantity in each model"})
            continue
        d, t = matched(draws, tv, nd, nt)
        s = score(name, d, t)
        if s is None:
            continue
        cover, corr, bias, rmse, n = s
        judged = name in JUDGED
        rows += [{"quantity": name, "metric": "coverage", "value": ms.r3(cover),
                  "threshold": min_cov if judged else "", "n": n, "note": ms.INTERVAL_NOTE},
                 {"quantity": name, "metric": "correlation", "value": ms.r3(corr),
                  "threshold": min_corr if judged else "", "n": n, "note": "posterior means against true values"},
                 {"quantity": name, "metric": "bias", "value": ms.r3(bias), "n": n,
                  "note": "mean of posterior mean minus true"},
                 {"quantity": name, "metric": "rmse", "value": ms.r3(rmse), "n": n, "note": ""}]
        if judged:
            ok = int(cover >= min_cov and corr is not None and corr >= min_corr)
            verdicts[name] = ok
            rows.append({"quantity": name, "metric": "pass", "value": ok, "n": n,
                         "note": "coverage and correlation both meet the declared numbers"})
    missing = sorted(set(truth.get("factors", [])) - set(arrays["factors"]))
    if missing:
        rows.append({"quantity": "factors", "metric": "not_fit", "value": len(missing), "n": len(truth["factors"]),
                     "note": "planted but left out of the fit: " + ", ".join(missing)})
    rows.insert(0, {"quantity": "(fit)", "metric": "fitted_structure", "value": meta.get("fitted_structure"),
                    "n": meta.get("n_comments"), "note": f"planted: {truth.get('structure')}; converged: "
                                                         f"{meta.get('converged')}"})
    return rows, verdicts


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        missing = [k for k in ("min_coverage", "min_correlation") if get_param(p, k) is None]
        if missing:
            primitive_failure("No declared rule", f"{', '.join(missing)} have no default: a recovery is judged by "
                                                  f"numbers written in the run's params before it runs")
        arrays, meta = ms.load_draws(get_input(args["inputs"], "draws"))
        tpath, grid = find_truth(args["inputs"])
        with open(tpath, encoding="utf-8") as fh:
            truth = json.load(fh)
        if grid:
            problems = truth_problems(grid, truth)
            if problems:
                primitive_failure("Not this grid's truth", f"{tpath}: " + "; ".join(problems))
        if meta.get("kind") != "simulated":
            primitive_failure("Not a simulation", "recovery is scored only for a fit to a simulated grid")
        if meta.get("fitted_structure") != truth.get("structure"):
            w.warn(f"planted {truth.get('structure')}, fitted {meta.get('fitted_structure')}: only theta and the "
                   f"shares are scored; every other quantity is written as not_comparable")
        if not meta.get("converged"):
            w.critical("the fit did not converge; the recovery describes a sampler that had not settled")
        rows, verdicts = recovery(arrays, meta, truth, float(p["min_coverage"]), float(p["min_correlation"]))
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
            wr.writeheader()
            wr.writerows(rows)
        primitive_success({"output_path": args["output"], "semantic_type": "recovery_scores",
                           "data_category": "tabular", "passed": verdicts,
                           "min_coverage": float(p["min_coverage"]), "min_correlation": float(p["min_correlation"]),
                           "fitted_structure": meta.get("fitted_structure"), "truth_path": tpath}, warnings=w)


if __name__ == "__main__":
    main()
