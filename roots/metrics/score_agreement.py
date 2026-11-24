"""
roots/metrics/score_agreement.py
Kalli A. Hale | November 2026 | rewildingCities

Two judgment grids over the same comments -> how well they agree, one row
per indicator, overall and by register.

The predicted grid is a reader's; the reference is the unit tests' known
answers, Kalli's blind coding, or another run of the reader. Agreement is
reported every way the pre-registered rule needs it: precision, recall and
F1 against the reference; Cohen's kappa and Brennan-Prediger kappa; the
number of positives on each side; and a bootstrap interval for Cohen's
kappa, resampling whole clusters (a unit-test pair, or a comment) so the two
members of a pair never land in different resamples.

An indicator with fewer reference positives than min_positives is marked
untestable, never failed (the minimum-positives rule). A comment with an
empty indicator on either side (an unreadable answer) is left out of that
indicator, never counted as a zero.

The conspiracy burden is a count, so it gets exact agreement and mean
absolute difference instead of a kappa.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid .csv>, "reference": <judgment_grid .csv>}
  output : agreement_scores (.csv)
  params : {"columns": null (every shared indicator), "bootstrap": 1000,
            "seed": 7, "cluster": "auto", "min_positives": 5}
"""
import csv
import random

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

PRIMITIVE = "score_agreement"
# n_ columns are counts about the reading (runs, readable runs, span flags),
# never indicators, so none is ever scored
META = {"comment_row", "pair_id", "register"}
COUNTS = {"conspiracy_burden"}
OUT = ["indicator", "register", "n", "ref_pos", "pred_pos", "precision", "recall", "f1",
       "cohen_kappa", "bp_kappa", "kappa_lo", "kappa_hi", "exact", "mean_abs_diff", "testable"]


def kappas(pairs):
    """(cohen, brennan-prediger) for a list of (pred, ref) 0/1 pairs. ~"""
    n = len(pairs)
    if not n:
        return None, None
    po = sum(p == r for p, r in pairs) / n
    p1 = sum(p for p, _ in pairs) / n
    r1 = sum(r for _, r in pairs) / n
    pe = p1 * r1 + (1 - p1) * (1 - r1)
    cohen = None if pe == 1 else (po - pe) / (1 - pe)
    return cohen, 2 * po - 1


def prf(pairs):
    tp = sum(1 for p, r in pairs if p and r)
    fp = sum(1 for p, r in pairs if p and not r)
    fn = sum(1 for p, r in pairs if not p and r)
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if prec == 0 or rec == 0 else None)
    return prec, rec, f1


def bootstrap(clustered, n_boot, seed):
    """a 95% interval for Cohen's kappa, resampling clusters. each cluster is
    reduced to its four cell counts first, so a resample is a sum, not a
    pass over every comment. ~"""
    if n_boot <= 0 or len(clustered) < 2:
        return None, None
    cells = []
    for prs in clustered.values():
        both = sum(1 for p, r in prs if p and r)
        p_only = sum(1 for p, r in prs if p and not r)
        r_only = sum(1 for p, r in prs if r and not p)
        cells.append((both, p_only, r_only, len(prs) - both - p_only - r_only))
    rng = random.Random(seed)
    k = len(cells)
    vals = []
    for _ in range(n_boot):
        a = b = c = d = 0
        for _ in range(k):
            x = cells[rng.randrange(k)]
            a += x[0]; b += x[1]; c += x[2]; d += x[3]
        n = a + b + c + d
        po, p1, r1 = (a + d) / n, (a + b) / n, (a + c) / n
        pe = p1 * r1 + (1 - p1) * (1 - r1)
        if pe < 1:
            vals.append((po - pe) / (1 - pe))
    if len(vals) < 20:
        return None, None
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def r3(x):
    return "" if x is None else round(x, 3)


def score(pred_rows, ref_rows, columns=None, n_boot=1000, seed=7, cluster="auto", min_pos=5):
    pred = {r["comment_row"]: r for r in pred_rows}
    ref = {r["comment_row"]: r for r in ref_rows}
    shared = [k for k in ref if k in pred]
    if cluster == "auto":
        cluster = "pair_id" if any(ref[k].get("pair_id") for k in shared) else "comment_row"
    cols = columns or [c for c in ref_rows[0] if c in pred_rows[0] and c not in META
                       and not c.startswith("p_") and not c.startswith("n_")]
    registers = ["all"] + sorted({ref[k].get("register") for k in shared if ref[k].get("register")})
    out = []
    for c in cols:
        for reg in registers:
            keys = [k for k in shared if reg == "all" or ref[k].get("register") == reg]
            keys = [k for k in keys if str(pred[k].get(c, "")).strip() != "" and str(ref[k].get(c, "")).strip() != ""]
            if c in COUNTS:
                diffs = [abs(float(pred[k][c]) - float(ref[k][c])) for k in keys]
                out.append({"indicator": c, "register": reg, "n": len(keys),
                            "exact": r3(sum(d == 0 for d in diffs) / len(diffs)) if diffs else "",
                            "mean_abs_diff": r3(sum(diffs) / len(diffs)) if diffs else "",
                            "testable": int(bool(diffs))})
                continue
            pairs = [(int(float(pred[k][c])), int(float(ref[k][c]))) for k in keys]
            clustered = {}
            for k, pr in zip(keys, pairs):
                clustered.setdefault(ref[k].get(cluster) or k, []).append(pr)
            cohen, bp = kappas(pairs)
            prec, rec, f1 = prf(pairs)
            ref_pos = sum(r for _, r in pairs)
            pred_pos = sum(p for p, _ in pairs)
            lo, hi = bootstrap(clustered, n_boot, seed) if ref_pos + pred_pos else (None, None)
            out.append({"indicator": c, "register": reg, "n": len(pairs), "ref_pos": ref_pos,
                        "pred_pos": pred_pos, "precision": r3(prec), "recall": r3(rec),
                        "f1": r3(f1), "cohen_kappa": r3(cohen), "bp_kappa": r3(bp),
                        "kappa_lo": r3(lo), "kappa_hi": r3(hi), "testable": int(ref_pos >= min_pos)})
    return out


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        pred = read(get_input(args["inputs"], "predicted"))
        ref = read(get_input(args["inputs"], "reference"))
        if not pred or not ref:
            primitive_failure("Empty input", "a grid holds no rows")
        rows = score(pred, ref, get_param(p, "columns"), int(get_param(p, "bootstrap", 1000)),
                     int(get_param(p, "seed", 7)), get_param(p, "cluster", "auto"),
                     int(get_param(p, "min_positives", 5)))
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=OUT, restval="")
            wr.writeheader()
            wr.writerows(rows)
        overlap = len({r["comment_row"] for r in pred} & {r["comment_row"] for r in ref})
        primitive_success({"output_path": args["output"], "semantic_type": "agreement_scores",
                           "data_category": "tabular", "n_comments": overlap,
                           "n_indicators": len({r['indicator'] for r in rows}),
                           "n_testable": sum(1 for r in rows if r["register"] == "all" and r["testable"])},
                          warnings=w)


if __name__ == "__main__":
    main()
