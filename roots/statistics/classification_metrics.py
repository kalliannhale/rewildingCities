"""
roots/statistics/classification_metrics.py
Kalli A. Hale | November 2026 | rewildingCities

Precision, recall, F1 and percent agreement of a reader against a
reference, with the positives on each side. Recall is the one that matters
most for a hermeneutical tool: a distortion the reader misses is invisible.
Point estimates only (D-416).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "min_positives": 5, "columns": null}
"""
from roots._shared.stats_primitive import run_metrics

if __name__ == "__main__":
    run_metrics("classification_metrics", ("precision", "recall", "f1", "percent_agreement"), intervals=False)
