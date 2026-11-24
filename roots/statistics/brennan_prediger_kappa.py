"""
roots/statistics/brennan_prediger_kappa.py
Kalli A. Hale | November 2026 | rewildingCities

Brennan-Prediger kappa (2 x agreement - 1) between a reader's grid and a
reference. Cohen's kappa collapses when an indicator is rare, because chance
agreement on "no" is then near total; this one assumes chance is a coin, so
reading the two side by side shows how much of a low Cohen's kappa is
rarity rather than disagreement. Point estimates only (D-416).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "min_positives": 5, "columns": null}
"""
from roots._shared.stats_primitive import run_metrics

if __name__ == "__main__":
    run_metrics("brennan_prediger_kappa", ("bp_kappa",), intervals=False)
