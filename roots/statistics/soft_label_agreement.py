"""
roots/statistics/soft_label_agreement.py
Kalli A. Hale | November 2026 | rewildingCities

A reader read each comment several times (runs > 1), so each indicator is a
share of runs (the grid's p_ columns), not a yes or no. This scores the
shares themselves against the reference: the Brier score (mean squared gap)
and the expected calibration error (whether "fires in 70% of runs" means
right about 70% of the time). Variability is scored, never collapsed to the
majority (E1, reader_stability). Intervals resample whole clusters (D-416).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid with p_ columns>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "bootstrap": 1000, "seed": 7, "min_positives": 5}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, WarningsCollector, primitive_failure,
                                           primitive_error_handling, common_params, read_pair, finish)

if __name__ == "__main__":
    w = WarningsCollector("soft_label_agreement")
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        c = common_params(args["params"])
        pred, ref = read_pair(args)
        if not any(k.startswith("p_") for k in pred[0]):
            primitive_failure("No soft labels", "the predicted grid has no p_ columns: read with runs > 1")
        rows = ag.soft_evaluate(pred, ref, groups=c["groups"], n_boot=c["n_boot"], seed=c["seed"],
                                cluster=c["cluster"], min_pos=c["min_pos"])
        finish(args, rows, w, ag.SOFT_METRICS)
