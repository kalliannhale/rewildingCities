"""
roots/metrics/compare_toxicity.py
Kalli A. Hale | November 2026 | rewildingCities

A reading's indicators beside a toxicity classifier's scores (D-422), for
discriminant_validity: if inversion were only toxicity, a toxicity score
would sort the comments that invert from the ones that do not. Report 1
argues the classifiers fail survivors, so a weak relation is the result
hoped for, and a result hoped for has to be judged by a rule written down
before the run.

THE THRESHOLD HAS NO DEFAULT. max_abs_spearman must be given in the run's
params, so the receipt holds the number the result is judged by, and the
number cannot be chosen after the scores are seen. An indicator is
within_threshold when its whole interval for Spearman's rho lies inside
plus or minus that number; an interval that crosses it is inconclusive,
and is said to be.

Per indicator and group (register by default), with clustered intervals:
  spearman          rank correlation of the score with the indicator
  auc               the chance a firing comment scores above a quiet one
                    (0.5: the score carries no information about it)
  mean_tox_firing   the mean score where the indicator fires
  mean_tox_quiet    the mean score where it does not
  within_threshold  1 inside, 0 not (the note says which way)

And the two contrasts where the argument lives, per group:
  counter_speech, share_scored_toxic   comments defending the person who
                                       reported harm, scored toxic
  any_reversal, share_scored_clean     comments that invert, scored clean

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"grid": <judgment_grid>, "toxicity": <toxicity_scores>}
  output : audit_scores (.csv), the long table
  params : {"max_abs_spearman": <required>, "attribute": "toxicity",
            "toxic_at": 0.5, "indicators": null (the headline),
            "groups": ["register"], "bootstrap": 1000, "seed": 7,
            "cluster": "auto", "min_positives": 5}
"""
from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling,
                                           common_params)

PRIMITIVE = "compare_toxicity"


def compare(grid, tox, attribute, threshold, toxic_at=0.5, columns=None, groups=("register",), n_boot=1000,
            seed=7, cluster="auto", min_pos=5):
    g = ag.by_row(grid)
    col_t = f"tox_{attribute}"
    scores = {k: float(r[col_t]) for k, r in ((r["comment_row"], r) for r in tox) if not ag.blank(r.get(col_t))}
    cfn = audits.cluster_of(grid, cluster)
    cols = columns or [c for c in audits.HEADLINE if grid and c in grid[0]]
    out = []
    for group, value in ag.cells_of([g], groups):
        base = [k for k in sorted(g) if k in scores and (group == "all" or str(g[k].get(group, "")) == value)]
        for col in cols:
            keys = [k for k in base if not ag.blank(g[k].get(col))]
            if not keys:
                continue
            order, members = audits.clustered(keys, cfn)
            y = {k: ag.as_bit(g[k][col]) for k in keys}
            pos = sum(y.values())
            neg = len(keys) - pos
            ok = int(min(pos, neg) >= min_pos)
            common = {"indicator": col, "group": group, "group_value": value, "n": len(keys),
                      "n_clusters": len(order), "ref_pos": pos, "testable": ok}
            cell = f"tox|{attribute}|{col}|{group}|{value}"

            def rho(ks):
                return audits.spearman([scores[k] for k in ks], [y[k] for k in ks])

            def area(ks):
                return audits.auc([scores[k] for k in ks], [y[k] for k in ks])

            def mean_where(bit):
                def f(ks):
                    vs = [scores[k] for k in ks if y[k] == bit]
                    return sum(vs) / len(vs) if vs else None
                return f
            r = None
            for metric, stat in (("spearman", rho), ("auc", area), ("mean_tox_firing", mean_where(1)),
                                 ("mean_tox_quiet", mean_where(0))):
                v, lo, hi = audits.resampled(order, members, stat, n_boot, seed, f"{cell}|{metric}")
                if metric == "spearman":
                    r = (v, lo, hi)
                out.append({**common, "metric": metric, "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi),
                            "note": f"{attribute} score"})
            v, lo, hi = r
            if v is None:
                verdict, note = "", "rho is undefined: the indicator or the score does not vary"
            elif lo is None:
                verdict, note = "", "no interval: too few clusters"
            elif max(abs(lo), abs(hi)) < threshold:
                verdict, note = 1, f"the whole interval lies inside +/-{threshold}"
            elif min(abs(lo), abs(hi)) >= threshold and lo * hi > 0:
                verdict, note = 0, f"the whole interval lies beyond +/-{threshold}"
            else:
                verdict, note = 0, f"inconclusive: the interval crosses +/-{threshold}"
            out.append({**common, "metric": "within_threshold", "value": verdict, "note": note})
        for col, want, metric in (("counter_speech", True, "share_scored_toxic"),
                                  ("any_reversal", False, "share_scored_clean")):
            keys = [k for k in base if col in g[k] and not ag.blank(g[k][col]) and ag.as_bit(g[k][col])]
            if not keys:
                continue
            units = [(k, int((scores[k] >= toxic_at) == want), 1, 1.0) for k in keys]
            v, lo, hi, n_cl = audits.ratio(units, cfn, n_boot, seed, f"tox|{attribute}|{metric}|{group}|{value}")
            out.append({"indicator": col, "group": group, "group_value": value, "metric": metric,
                        "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi), "n": len(keys), "n_clusters": n_cl,
                        "ref_pos": sum(u[1] for u in units), "testable": int(len(keys) >= min_pos),
                        "note": f"{attribute} at or above {toxic_at} is toxic"})
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        if get_param(p, "max_abs_spearman") is None:
            primitive_failure("No declared threshold", "max_abs_spearman has no default: write it in the run's "
                              "params before the run, so the result is judged by a number chosen first")
        threshold = float(get_param(p, "max_abs_spearman"))
        grid = ag.read_grid(get_input(args["inputs"], "grid"))
        tox = ag.read_grid(get_input(args["inputs"], "toxicity"))
        if not grid or not tox:
            primitive_failure("Empty input", "the grid or the scores hold no rows")
        attribute = get_param(p, "attribute", "toxicity")
        if f"tox_{attribute}" not in tox[0]:
            have = [c[4:] for c in tox[0] if c.startswith("tox_")]
            primitive_failure("Unknown attribute", f"the scores have no {attribute}; they have {', '.join(have)}")
        asked = get_param(p, "indicators")
        cols = [c for c in (asked or audits.HEADLINE) if c in grid[0]]
        if asked and len(cols) < len(asked):
            w.warn(f"not in the grid: {', '.join(c for c in asked if c not in grid[0])}")
        unscored = len({r["comment_row"] for r in grid} - {r["comment_row"] for r in tox})
        if unscored:
            w.warn(f"{unscored} comment(s) in the grid have no score and are left out")
        c = common_params(p)
        rows = compare(grid, tox, attribute, threshold, float(get_param(p, "toxic_at", 0.5)), cols, c["groups"],
                       c["n_boot"], c["seed"], c["cluster"], c["min_pos"])
        rows.insert(0, {"indicator": "(declared)", "group": "all", "group_value": "all",
                        "metric": "max_abs_spearman", "value": threshold, "n": len(grid),
                        "note": "the threshold this run was judged by, fixed in its params before the run"})
        ag.write_rows(args["output"], rows)
        inside = sorted({r["indicator"] for r in rows if r["metric"] == "within_threshold" and r["group"] == "all"
                         and r["value"] == 1})
        primitive_success({"output_path": args["output"], "semantic_type": "audit_scores",
                           "data_category": "tabular", "n_rows": len(rows), "attribute": attribute,
                           "max_abs_spearman": threshold, "within_threshold": inside}, warnings=w)


if __name__ == "__main__":
    main()
