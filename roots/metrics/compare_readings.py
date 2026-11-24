"""
roots/metrics/compare_readings.py
Kalli A. Hale | November 2026 | rewildingCities

Two readings of the same comments under two conditions, compared indicator
by indicator, with paired intervals: every resample draws the same clusters
for both, so a difference is never made noisier than it is (D-416).

  without a reference   how well a and b agree (Cohen's and Brennan-Prediger
                        kappa, percent agreement) and how far the share
                        firing moves (prevalence_shift, b minus a): run to
                        run (E1), paraphrase (E4), names against tokens
                        (E5), the swaps (E10), two models (E8)
  with a reference      each metric's change against it (diff_<metric>,
                        b minus a): the ablations (E2, E3)

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"a": <judgment_grid>, "b": <judgment_grid>,
            "reference": <judgment_grid> (optional)}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "bootstrap": 1000, "seed": 7,
            "cluster": "auto", "min_positives": 5, "metrics": null}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_failure, primitive_error_handling, common_params, finish)

if __name__ == "__main__":
    w = WarningsCollector("compare_readings")
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        c = common_params(args["params"])
        a = ag.read_grid(get_input(args["inputs"], "a"))
        b = ag.read_grid(get_input(args["inputs"], "b"))
        rp = get_input(args["inputs"], "reference", required=False)
        ref = ag.read_grid(rp) if rp else None
        if not a or not b or (rp and not ref):
            primitive_failure("Empty input", "a grid holds no rows")
        metrics = get_param(args["params"], "metrics")
        rows = ag.compare(a, b, ref, metrics=tuple(metrics) if metrics else None, groups=c["groups"],
                          n_boot=c["n_boot"], seed=c["seed"], min_pos=c["min_pos"], cluster=c["cluster"])
        finish(args, rows, w, metrics or ("compare",))
