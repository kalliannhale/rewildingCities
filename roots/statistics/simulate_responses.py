"""
roots/statistics/simulate_responses.py
Kalli A. Hale | November 2026 | rewildingCities

A declared measurement model -> a simulated judgment grid, and the truth it
was drawn from (group 5, D-431), for simulation_recovery: the model is fit
to data whose theta is known before it is ever fit to the corpus
(full_plan.md; sprint 05).

WHY ITS OWN TYPE. A simulated grid is written as simulated_grid, never as
judgment_grid, so no evaluation, audit or profile of a real reading can
take it in by mistake. Its rows say so too (meta_simulated = 1).

THE ERROR RATES ARE DECLARED. se and sp have no default: a simulation says
what reader it imagines, and the truth file repeats it. Everything else the
model needs has a default, and every value drawn or defaulted is written
into the truth, so a recovery is scored against exactly what was drawn.

Draws come from roots/_shared/measurement.py, the same formula the fit
recomputes its likelihoods with.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {} (reads nothing)
  output : simulated_grid (.csv): comment_row, section_id, weight,
           meta_simulated, after_<event> when an event is declared, and one
           column per cell, <axis>__<structure>
  sibling: <output stem>_truth.json (simulation_truth)
  params : {"sections": <required>, "comments_per_section": <required, a
            count or a list>, "structures": <required, {structure: cells,
            1 to 4}>, "se": <required, a number or {cell: number}>,
            "sp": <required, likewise>, "structure": "higher_order" |
            "bifactor" | "general", "g": 0.7, "rho": 0.3, "d": 2.5,
            "target_loading": 1.5, "cross_sd": 0.1, "general_loading": 1.0,
            "event": null, "after_share": 0.5, "on_share": 0.0,
            "gamma": 0.0, "gamma_on": 0.0, "seed": 7}
"""
import csv
import json
from pathlib import Path

import numpy as np

try:
    from canopy.pr_io import (parse_primitive_args, get_param, WarningsCollector, primitive_success,
                              primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_param, WarningsCollector, primitive_success,
                       primitive_failure, primitive_error_handling)

from roots._shared import measurement as ms

PRIMITIVE = "simulate_responses"
REQUIRED = ("sections", "comments_per_section", "structures", "se", "sp")


def truth_path(output):
    p = Path(output)
    return p.with_name(f"{p.stem}_truth.json")


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        missing = [k for k in REQUIRED if get_param(p, k) is None]
        if missing:
            primitive_failure("Undeclared simulation", f"declare {', '.join(missing)}: a simulation states the "
                                                       f"reader and the data it imagines (se and sp have no default)")
        spec = dict(p)
        spec["seed"] = int(get_param(p, "seed", 7))
        try:
            rows, truth = ms.simulate(spec, np.random.default_rng(spec["seed"]))
        except (ValueError, KeyError) as e:
            primitive_failure("Bad simulation spec", str(e))
        truth["spec"] = spec
        fields = []
        for r in rows:
            fields += [k for k in r if k not in fields]
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=fields, restval="")
            wr.writeheader()
            wr.writerows(rows)
        tp = truth_path(args["output"])
        tp.write_text(json.dumps(truth, indent=1))
        rare = [c for c in truth["cells"] if sum(r[c] for r in rows) < 3]
        if rare:
            w.warn(f"{len(rare)} cell(s) fire fewer than 3 times; a fit leaves them out: {', '.join(rare)}")
        primitive_success({"output_path": args["output"], "semantic_type": "simulated_grid",
                           "data_category": "tabular", "truth_path": str(tp),
                           "truth_semantic_type": "simulation_truth", "n_comments": len(rows),
                           "n_sections": len(truth["sections"]), "structure": truth["structure"],
                           "cells": truth["cells"], "seed": spec["seed"],
                           "share_all": round(truth["share_all"], 3)}, warnings=w)


if __name__ == "__main__":
    main()
