"""
roots/statistics/bootstrap_interval.py
Kalli A. Hale | November 2026 | rewildingCities

A metric's 95% interval, resampling whole clusters (a unit-test pair, or a
comment), so the two members of a pair never land in different resamples.
The draws come from the seed and each cell's own name, so this primitive and
evaluate_llm_reader give the same interval for the same metric (D-416).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table, with lo and hi
  params : {"metric": "cohen_kappa", "bootstrap": 1000, "seed": 7,
            "cluster": "auto", "groups": ["register"], "min_positives": 5}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, get_param, require_metric,
                                           WarningsCollector, primitive_error_handling,
                                           common_params, read_pair, finish)

if __name__ == "__main__":
    w = WarningsCollector("bootstrap_interval")
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        metric = require_metric(get_param(args["params"], "metric", "cohen_kappa"))
        c = common_params(args["params"])
        pred, ref = read_pair(args)
        rows = ag.evaluate(pred, ref, metrics=(metric,), groups=c["groups"], n_boot=c["n_boot"],
                           seed=c["seed"], min_pos=c["min_pos"], cluster=c["cluster"],
                           columns=args["params"].get("columns"))
        finish(args, rows, w, (metric,))
