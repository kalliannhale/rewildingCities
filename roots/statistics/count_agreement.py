"""
roots/statistics/count_agreement.py
Kalli A. Hale | November 2026 | rewildingCities

Agreement on a count (the conspiracy burden: how many parties a comment's
account needs to be lying or wrong): how often the two counts are exactly
equal, and how far apart they are on average. A kappa would treat 2 against
3 as badly as 0 against 5. Point estimates only (D-416).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"]}
"""
from roots._shared.stats_primitive import run_metrics

if __name__ == "__main__":
    run_metrics("count_agreement", ("exact", "mean_abs_diff"), intervals=False)
