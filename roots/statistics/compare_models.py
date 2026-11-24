"""
roots/statistics/compare_models.py
Kalli A. Hale | November 2026 | rewildingCities

Two fits of the same comments -> which predicts them better, by PSIS-LOO
(group 5, D-428), for model_comparison: the higher-order model against the
bifactor (the plan of record's comparison), or either against the general
factor alone.

THE MARGIN IS DECLARED. "If bifactor-ESEM fits clearly better" needs a
number for clearly, and a result hoped for is judged by a number written
down first: clear_margin_se has no default. b is clearly better when its
elpd beats a's by more than that many standard errors of the difference;
a clearly better, the same the other way; otherwise neither, and the
simpler or the planned structure stands by the plan, not by the data.

LOO HERE IS WRITTEN OUT (measurement.psis_loo), checked in the tests
against exact leave-one-out on a model where it is known. The unit left
out is a comment. Each comment has its own latent factors, so its Pareto k
can run high; every comment above the threshold is counted, never hidden,
and a comparison with many is said to be unreliable.

Comparisons need identical outcomes: the same comments, in the same order,
and the same cells. Anything else is refused.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"a": <posterior_draws>, "b": <posterior_draws>}
  output : model_comparison (.csv): model, metric, value, se, n, note
  params : {"clear_margin_se": <required>}
"""
import csv

import numpy as np

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import measurement as ms

PRIMITIVE = "compare_models"
FIELDS = ["model", "metric", "value", "se", "n", "note"]


def same_outcomes(a, b):
    """None when two fits predict the same thing; otherwise why not. ~"""
    if list(a["comment_row"]) != list(b["comment_row"]):
        return "the two fits hold different comments, or the same ones in another order"
    if list(a["cells"]) != list(b["cells"]):
        return "the two fits model different cells"
    return None


def compare(a_arr, a_meta, b_arr, b_meta, margin):
    """-> rows of the comparison, and the verdict. ~"""
    la, lb = ms.psis_loo(ms.flat(a_arr["loglik"])), ms.psis_loo(ms.flat(b_arr["loglik"]))
    n = len(la["elpd_i"])
    rows = []
    for name, meta, res in (("a", a_meta, la), ("b", b_meta, lb)):
        label = f"{name}: {meta.get('fitted_structure')}"
        high = int((res["k"] > res["k_threshold"]).sum())
        rows += [{"model": label, "metric": "elpd_loo", "value": ms.r3(res["elpd_loo"]), "se": ms.r3(res["se"]),
                  "n": n, "note": "log score, higher predicts better"},
                 {"model": label, "metric": "p_loo", "value": ms.r3(res["p_loo"]), "n": n,
                  "note": "the effective number of parameters"},
                 {"model": label, "metric": "n_high_pareto_k", "value": high, "n": n,
                  "note": f"comments with Pareto k above {ms.r3(res['k_threshold'])}: their LOO is unreliable"}]
    diff_i = lb["elpd_i"] - la["elpd_i"]
    diff, se = float(diff_i.sum()), float(np.sqrt(n * diff_i.var()))
    rows.append({"model": "b minus a", "metric": "elpd_diff", "value": ms.r3(diff), "se": ms.r3(se), "n": n,
                 "note": "positive: b predicts the comments better"})
    if se == 0:
        verdict = "neither"
    elif diff > margin * se:
        verdict = "b"
    elif -diff > margin * se:
        verdict = "a"
    else:
        verdict = "neither"
    words = {"a": "a is clearly better", "b": "b is clearly better",
             "neither": "neither is clearly better: the planned structure stands"}[verdict]
    rows.append({"model": "verdict", "metric": "clearly_better", "value": verdict, "n": n,
                 "note": f"{words} (margin {margin:g} standard errors of the difference, declared before the run)"})
    unreliable = sum(int((r["k"] > r["k_threshold"]).sum()) for r in (la, lb))
    return rows, verdict, diff, se, unreliable


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        margin = get_param(p, "clear_margin_se")
        if margin is None:
            primitive_failure("No declared margin", "clear_margin_se has no default: write it in the run's params "
                                                    "before the run, so 'clearly better' is a number chosen first")
        a_arr, a_meta = ms.load_draws(get_input(args["inputs"], "a"))
        b_arr, b_meta = ms.load_draws(get_input(args["inputs"], "b"))
        problem = same_outcomes(a_arr, b_arr)
        if problem:
            primitive_failure("Not comparable", problem)
        for name, meta in (("a", a_meta), ("b", b_meta)):
            if not meta.get("converged"):
                w.critical(f"fit {name} ({meta.get('fitted_structure')}) did not converge; its LOO means little")
        rows, verdict, diff, se, unreliable = compare(a_arr, a_meta, b_arr, b_meta, float(margin))
        if unreliable:
            w.warn(f"{unreliable} comment-level LOO value(s) have a high Pareto k across the two fits")
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
            wr.writeheader()
            wr.writerows(rows)
        primitive_success({"output_path": args["output"], "semantic_type": "model_comparison",
                           "data_category": "tabular", "verdict": verdict, "elpd_diff": ms.r3(diff),
                           "se_diff": ms.r3(se), "clear_margin_se": float(margin),
                           "a": a_meta.get("fitted_structure"), "b": b_meta.get("fitted_structure"),
                           "n_high_pareto_k": unreliable}, warnings=w)


if __name__ == "__main__":
    main()
