"""
roots/statistics/kappa_power.py
Kalli A. Hale | November 2026 | rewildingCities

How many reference comments a kappa interval of a given width needs, by
simulation, before any are coded (Bean et al. 2025, recommendation 6).

No positive rate is assumed. Codebook v2.0 has none yet, and the pilot's
come from v1.0, a different codebook, so the table spans a range of rates
and true kappas; the row to read is chosen once a live run gives the real
rate. Comments are simulated as independent, which suits a reference set of
real comments; unit-test pairs would need wider intervals still (D-418).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {} (nothing is read; the table is simulated)
  output : power_table (.csv): prevalence, true_kappa, target_width,
           n_needed, expected_positives, sims
  params : {"prevalences": [0.02, 0.05, 0.1, 0.2, 0.3],
            "kappas": [0.4, 0.6, 0.8], "widths": [0.2, 0.3, 0.4],
            "n_grid": [25, 50, 75, 100, 150, 200, 300, 400, 600, 800],
            "sims": 400, "seed": 7}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, get_param, WarningsCollector,
                                           primitive_success, primitive_error_handling)

DEFAULTS = {"prevalences": [0.02, 0.05, 0.1, 0.2, 0.3], "kappas": [0.4, 0.6, 0.8],
            "widths": [0.2, 0.3, 0.4], "n_grid": [25, 50, 75, 100, 150, 200, 300, 400, 600, 800]}

if __name__ == "__main__":
    w = WarningsCollector("kappa_power")
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        got = {k: [float(x) if k != "n_grid" else int(x) for x in get_param(p, k, v)] for k, v in DEFAULTS.items()}
        rows = ag.power_table(got["prevalences"], got["kappas"], got["widths"], sorted(got["n_grid"]),
                              sims=int(get_param(p, "sims", 400)), seed=int(get_param(p, "seed", 7)))
        ag.write_rows(args["output"], rows, ag.POWER_ROW)
        at50 = [r for r in rows if r["n_needed"] != "" and str(r["n_needed"]).startswith(">")]
        primitive_success({"output_path": args["output"], "semantic_type": "power_table",
                           "data_category": "tabular", "n_rows": len(rows),
                           "n_beyond_grid": len(at50)}, warnings=w)
