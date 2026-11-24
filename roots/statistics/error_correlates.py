"""
roots/statistics/error_correlates.py
Kalli A. Hale | November 2026 | rewildingCities

Where the reader's errors fall: the error rate, split by each property of
the comments declared before the run (D-419). This answers failure_modes
(E13) and, on the blind reference set, dialect_fairness (E7).

DESCRIPTIVE ON PURPOSE. With about 50 reference comments, a regression of
errors on five properties would fit noise and print a coefficient for it.
So nothing is fit: each property's values get their own rates, each with a
clustered interval and its n, and a value with fewer clusters than
min_clusters is shown and marked untestable, never read as a difference.

  error_rate            disagreeing cells over every cell
  false_positive_rate   pred_only over the cells the reference left quiet
  false_negative_rate   ref_only over the cells the reference fired

The cells are the ones agreement.evaluate counts (roots/_shared/audits.py),
pooled over the headline indicators unless others are named, and, with
by_indicator, also given per indicator. A cluster is a unit-test pair or a
comment, as everywhere else, so the two members of a pair resample
together and a comment's many cells never count as many comments.

A property is read from the reference grid first (register, and any meta_
column, such as meta_aae, the coder's dialect mark), then from the masked
comments (is_reply, section_id, era, ...). length is the comment's length
in words, binned by length_bins.

Dialect on constructed comments says nothing about E7: the warning says so.
A blind reference is used only once its sheet is sealed (D-417).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>,
            "comments": <masked_comments> (needed for length and is_reply),
            "holds": <blind_holds .yml> (needed for a blind reference)}
  output : audit_scores (.csv), the long table
  params : {"properties": ["register", "meta_aae", "is_reply", "length"],
            "indicators": null (the headline), "by_indicator": false,
            "length_bins": [10, 30], "bootstrap": 1000, "seed": 7,
            "cluster": "auto", "min_clusters": 10}
"""
import csv

from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling,
                                           read_pair)

PRIMITIVE = "error_correlates"
DEFAULT_PROPERTIES = ("register", "meta_aae", "is_reply", "length")
METRICS = ("error_rate", "false_positive_rate", "false_negative_rate")
NOTE = "descriptive: no model is fit (D-419)"


def property_of(prop, key, ref, comments, edges):
    if prop == "length":
        c = comments.get(key)
        return audits.length_bin(audits.n_words(c["text"]), edges) if c and "text" in c else ""
    if prop in ref.get(key, {}):
        return str(ref[key].get(prop, "")).strip()
    return str(comments.get(key, {}).get(prop, "")).strip()


def rates(cells, ref_rows, comments, properties, edges, n_boot, seed, cluster, min_clusters, label):
    """one indicator's (or the pool's) rates for every property value. ~"""
    ref = ag.by_row(ref_rows)
    cfn = audits.cluster_of(ref_rows, cluster)
    per = {}
    for c in cells:
        p = per.setdefault(c["comment_row"], [0, 0, 0, 0, 0, 0, 0])
        err = int(c["outcome"] in audits.ERRORS)
        p[0] += err
        p[1] += 1
        p[2] += int(c["outcome"] == "pred_only")
        p[3] += int(not c["ref"])
        p[4] += int(c["outcome"] == "ref_only")
        p[5] += int(c["ref"])
        p[6] += int(c["pred"])
    out = []
    groups = [("all", "all")]
    for prop in properties:
        vals = sorted({property_of(prop, k, ref, comments, edges) for k in per} - {""})
        groups += [(prop, v) for v in vals]
    for prop, value in groups:
        keys = [k for k in sorted(per) if prop == "all" or property_of(prop, k, ref, comments, edges) == value]
        if not keys:
            continue
        for m, (ni, di) in zip(METRICS, ((0, 1), (2, 3), (4, 5))):
            units = [(k, per[k][ni], per[k][di], 1.0) for k in keys]
            v, lo, hi, n_cl = audits.ratio(units, cfn, n_boot, seed, f"err|{label}|{prop}|{value}|{m}")
            den = sum(per[k][di] for k in keys)
            out.append({"indicator": label, "group": prop, "group_value": value, "metric": m,
                        "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi), "n": den, "n_clusters": n_cl,
                        "ref_pos": sum(per[k][5] for k in keys), "pred_pos": sum(per[k][6] for k in keys),
                        "testable": int(n_cl >= min_clusters and den > 0), "note": NOTE})
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        pred, ref = read_pair(args)
        holds_path = get_input(args["inputs"], "holds", required=False)
        from soil._shared import blind_holds
        problem = audits.blind_problem(ref, blind_holds.load(holds_path) if holds_path else None)
        if problem:
            primitive_failure("Blind reference not sealed", problem)
        asked = get_param(p, "indicators")
        columns, unknown = audits.shared_indicators(pred, ref, asked)
        if not asked:
            columns = audits.headline(pred, ref)
        if unknown:
            w.warn(f"not in both grids, so not pooled: {', '.join(unknown)}")
        if not columns:
            primitive_failure("No indicators", "the two grids share none of the indicators asked for")
        properties = list(get_param(p, "properties", list(DEFAULT_PROPERTIES)))
        edges = get_param(p, "length_bins", [10, 30])
        comments = {}
        cpath = get_input(args["inputs"], "comments", required=False)
        if cpath:
            with open(cpath, newline="", encoding="utf-8") as fh:
                comments = {r["comment_row"]: r for r in csv.DictReader(fh)}
        elif any(x in properties for x in ("length", "is_reply")):
            w.warn("no comments were given, so length and is_reply cannot be split")
        kind, drafted = audits.reference_kind(ref)
        if "meta_aae" in properties and (kind in ("constructed", "mixed") or drafted):
            w.warn("the reference is constructed or drafted: a dialect split here says nothing about E7, "
                   "which runs on the blind reference set")
        n_boot, seed = int(get_param(p, "bootstrap", 1000)), int(get_param(p, "seed", 7))
        cluster, min_cl = get_param(p, "cluster", "auto"), int(get_param(p, "min_clusters", 10))
        all_cells = audits.cells(pred, ref, columns)
        rows = rates(all_cells, ref, comments, properties, edges, n_boot, seed, cluster, min_cl, "(pooled)")
        if get_param(p, "by_indicator", False):
            for col in columns:
                rows += rates([c for c in all_cells if c["indicator"] == col], ref, comments, properties,
                              edges, n_boot, seed, cluster, min_cl, col)
        rows.insert(0, {"indicator": "(pooled)", "group": "all", "group_value": "all", "metric": "indicators",
                        "value": len(columns), "n": len(all_cells), "note": ", ".join(columns)})
        ag.write_rows(args["output"], rows)
        primitive_success({"output_path": args["output"], "semantic_type": "audit_scores",
                           "data_category": "tabular", "n_rows": len(rows), "n_cells": len(all_cells),
                           "indicators": columns, "properties": properties}, warnings=w)


if __name__ == "__main__":
    main()
