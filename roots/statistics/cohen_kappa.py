"""
roots/statistics/cohen_kappa.py
Kalli A. Hale | November 2026 | rewildingCities

Cohen's kappa between a reader's grid and a reference, one row per
indicator and group: agreement corrected for the agreement two readers would
reach by chance at their own rates. Point estimates only; bootstrap_interval
gives the interval, from the same resample plan evaluate_llm_reader uses
(D-416). Formulas: roots/_shared/agreement.py.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "min_positives": 5, "columns": null}
"""
from roots._shared.stats_primitive import run_metrics

if __name__ == "__main__":
    run_metrics("cohen_kappa", ("cohen_kappa",), intervals=False)
