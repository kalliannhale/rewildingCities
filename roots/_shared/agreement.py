"""
roots/_shared/agreement.py
Kalli A. Hale | November 2026 | rewildingCities

Every number about how well a reader reads, computed one way (D-416).

The statistics primitives (cohen_kappa, brennan_prediger_kappa,
classification_metrics, count_agreement, bootstrap_interval,
soft_label_agreement, evaluate_llm_reader, compare_readings) are thin: each
reads grids, calls this module, and writes rows. Everything that could drift
between them lives here, once:

  which columns are indicators   any column that is not a key (comment_row,
                                 pair_id), not register or another group, and
                                 not a count, a soft label or a note about
                                 the comment (n_, p_, meta_)
  which comments count           those every grid holds, with no cell blank:
                                 an unreadable answer is left out, never 0
  the minimum-positives rule     an indicator with fewer reference positives
                                 than min_positives is untestable, never failed
  the clusters                   a unit-test pair, or a comment, so the two
                                 members of a pair always resample together
  the resample plan              drawn from the seed and the cell's own name,
                                 so every primitive, and both conditions of a
                                 comparison, resample the same clusters

Every binary metric is a function of one 2x2 table, so one resample of the
clusters' tables gives every metric's interval at once, and the metrics of
one resample always agree with each other.

One row shape for every result (the long table):
  indicator, group, group_value, metric, value, lo, hi, n, n_clusters,
  ref_pos, pred_pos, testable, note
"""
import csv
import random

KEYS = ("comment_row", "pair_id")
NOTE_PREFIXES = ("n_", "p_", "meta_")
COUNTS = ("conspiracy_burden",)
BINARY_METRICS = ("cohen_kappa", "bp_kappa", "percent_agreement", "precision", "recall", "f1")
SYMMETRIC_METRICS = ("cohen_kappa", "bp_kappa", "percent_agreement")
COUNT_METRICS = ("exact", "mean_abs_diff")
SOFT_METRICS = ("brier", "ece")
ROW = ["indicator", "group", "group_value", "metric", "value", "lo", "hi", "n", "n_clusters",
       "ref_pos", "pred_pos", "testable", "note"]
ECE_BINS = 5


# -- reading grids --------------------------------------------------------------
def read_grid(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_rows(path, rows, fields=ROW):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, restval="")
        wr.writeheader()
        wr.writerows(rows)


def indicators(ref_rows, pred_rows, groups=()):
    """the indicator columns both grids hold, in the reference's order. ~"""
    if not ref_rows or not pred_rows:
        return []
    pred = set(pred_rows[0])
    return [c for c in ref_rows[0] if c in pred and c not in KEYS and c not in groups
            and c != "register" and not c.startswith(NOTE_PREFIXES)]


def by_row(rows):
    return {r["comment_row"]: r for r in rows}


def blank(v):
    return v is None or str(v).strip() == ""


def cells_of(grids, groups):
    """the cells of an evaluation: (group, value), the last grid (the
    reference) deciding each comment's group; 'all' always first. ~"""
    ref = grids[-1]
    out = [("all", "all")]
    for g in groups:
        values = sorted({str(r.get(g, "")) for r in ref.values() if not blank(r.get(g))})
        out += [(g, v) for v in values]
    return out


def keys_for(grids, col, group, value):
    """the comments every grid holds with a non-blank cell in col, in this
    group, in a stable order. ~"""
    ref = grids[-1]
    keys = [k for k in sorted(ref) if all(k in g for g in grids)]
    if group != "all":
        keys = [k for k in keys if str(ref[k].get(group, "")) == value]
    return [k for k in keys if all(not blank(g[k].get(col)) for g in grids)]


def cluster_key(ref, cluster):
    if cluster == "auto":
        cluster = "pair_id" if any(not blank(r.get("pair_id")) for r in ref.values()) else "comment_row"
    if cluster == "comment_row":
        return lambda k: k
    return lambda k: ref[k].get(cluster) or k


def _clustered(keys, ref, cluster):
    ck = cluster_key(ref, cluster)
    order, members = [], {}
    for k in keys:
        c = ck(k)
        if c not in members:
            members[c] = []
            order.append(c)
        members[c].append(k)
    return order, members


# -- formulas -------------------------------------------------------------------
def as_bit(v):
    return int(float(v) >= 0.5)


def table(pairs):
    """(pred, ref) bits -> (both, pred_only, ref_only, neither). ~"""
    a = sum(1 for p, r in pairs if p and r)
    b = sum(1 for p, r in pairs if p and not r)
    c = sum(1 for p, r in pairs if r and not p)
    return a, b, c, len(pairs) - a - b - c


def binary_metric(name, t):
    """one metric from a 2x2 table, or None where it is undefined. ~"""
    a, b, c, d = t
    n = a + b + c + d
    if not n:
        return None
    po = (a + d) / n
    if name == "percent_agreement":
        return po
    if name == "bp_kappa":
        return 2 * po - 1
    if name == "cohen_kappa":
        p1, r1 = (a + b) / n, (a + c) / n
        pe = p1 * r1 + (1 - p1) * (1 - r1)
        return None if pe == 1 else (po - pe) / (1 - pe)
    prec = a / (a + b) if a + b else None
    rec = a / (a + c) if a + c else None
    if name == "precision":
        return prec
    if name == "recall":
        return rec
    if name == "f1":
        if prec is None or rec is None:
            return None
        return 0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec)
    raise ValueError(f"unknown metric {name}")


def count_metric(name, s):
    """from (n, n_exact, sum_abs_diff). ~"""
    n, exact, diff = s
    if not n:
        return None
    return exact / n if name == "exact" else diff / n


def soft_metric(name, s):
    """from (n, sum_sq_err, bins of (count, sum_p, sum_y)). ~"""
    n, sq, bins = s
    if not n:
        return None
    if name == "brier":
        return sq / n
    return sum(abs(sp - sy) for cnt, sp, sy in bins if cnt) / n


# -- resampling -----------------------------------------------------------------
def plan(clusters, n_boot, seed, cell):
    """n_boot lists of cluster indices for one cell, drawn from the seed and
    the cell's name: any primitive asked about the same cell with the same
    seed draws the same clusters. ~"""
    if n_boot <= 0 or len(clusters) < 2:
        return []
    rng = random.Random(f"{seed}|{cell}")
    k = len(clusters)
    return [[rng.randrange(k) for _ in range(k)] for _ in range(n_boot)]


def percentile_interval(values):
    vals = sorted(v for v in values if v is not None)
    if len(vals) < 20:
        return None, None
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def r3(x):
    return "" if x is None else round(x, 3)


# -- the evaluation -------------------------------------------------------------
def evaluate(pred_rows, ref_rows, metrics=BINARY_METRICS + COUNT_METRICS, groups=("register",),
             n_boot=1000, seed=7, min_pos=5, cluster="auto", columns=None, intervals=True):
    """a reader's grid against a reference -> long rows: every indicator,
    every group, every asked metric, with intervals when asked. ~"""
    pred, ref = by_row(pred_rows), by_row(ref_rows)
    cols = columns or indicators(ref_rows, pred_rows, groups)
    out = []
    for col in cols:
        is_count = col in COUNTS
        wanted = [m for m in metrics if (m in COUNT_METRICS) == is_count and m not in SOFT_METRICS]
        if not wanted:
            continue
        for group, value in cells_of([pred, ref], groups):
            keys = keys_for([pred, ref], col, group, value)
            order, members = _clustered(keys, ref, cluster)
            cell = f"{col}|{group}|{value}"
            if is_count:
                stats = {c: (len(m), sum(float(pred[k][col]) == float(ref[k][col]) for k in m),
                             sum(abs(float(pred[k][col]) - float(ref[k][col])) for k in m))
                         for c, m in members.items()}
                total = tuple(sum(s[i] for s in stats.values()) for i in range(3))
                draws = plan(order, n_boot if intervals else 0, seed, cell)
                for m in wanted:
                    lo = hi = None
                    if draws:
                        lo, hi = percentile_interval(
                            count_metric(m, tuple(sum(stats[order[i]][j] for i in d) for j in range(3)))
                            for d in draws)
                    out.append({"indicator": col, "group": group, "group_value": value, "metric": m,
                                "value": r3(count_metric(m, total)), "lo": r3(lo), "hi": r3(hi),
                                "n": len(keys), "n_clusters": len(order), "testable": int(bool(keys)),
                                "note": "a count"})
                continue
            tabs = {c: table([(as_bit(pred[k][col]), as_bit(ref[k][col])) for k in m])
                    for c, m in members.items()}
            total = tuple(sum(t[i] for t in tabs.values()) for i in range(4))
            ref_pos, pred_pos = total[0] + total[2], total[0] + total[1]
            draws = plan(order, n_boot if (intervals and ref_pos + pred_pos) else 0, seed, cell)
            boots = [tuple(sum(tabs[order[i]][j] for i in d) for j in range(4)) for d in draws]
            for m in wanted:
                lo, hi = percentile_interval(binary_metric(m, t) for t in boots) if boots else (None, None)
                out.append({"indicator": col, "group": group, "group_value": value, "metric": m,
                            "value": r3(binary_metric(m, total)), "lo": r3(lo), "hi": r3(hi),
                            "n": len(keys), "n_clusters": len(order), "ref_pos": ref_pos,
                            "pred_pos": pred_pos, "testable": int(ref_pos >= min_pos), "note": ""})
    return out


def soft_evaluate(pred_rows, ref_rows, groups=("register",), n_boot=1000, seed=7, cluster="auto",
                  min_pos=5):
    """soft labels (the p_ columns several runs write) against a reference:
    Brier score and expected calibration error, so a reader's variability is
    scored, not collapsed to its majority. ~"""
    pred, ref = by_row(pred_rows), by_row(ref_rows)
    head = set(ref_rows[0]) if ref_rows else set()
    cols = [c[2:] for c in (pred_rows[0] if pred_rows else {}) if c.startswith("p_") and c[2:] in head
            and c[2:] not in COUNTS and not c[2:].startswith(NOTE_PREFIXES)]
    out = []
    for col in cols:
        for group, value in cells_of([pred, ref], groups):
            keys = [k for k in keys_for([ref], col, group, value)
                    if k in pred and not blank(pred[k].get(f"p_{col}"))]
            order, members = _clustered(keys, ref, cluster)
            per = {}
            for c, ks in members.items():
                n, sq, bins = 0, 0.0, [[0, 0.0, 0.0] for _ in range(ECE_BINS)]
                for k in ks:
                    p, y = float(pred[k][f"p_{col}"]), as_bit(ref[k][col])
                    n += 1
                    sq += (p - y) ** 2
                    b = bins[min(int(p * ECE_BINS), ECE_BINS - 1)]
                    b[0] += 1
                    b[1] += p
                    b[2] += y
                per[c] = (n, sq, bins)

            def total_of(cs):
                return (sum(per[c][0] for c in cs), sum(per[c][1] for c in cs),
                        [[sum(per[c][2][i][j] for c in cs) for j in range(3)] for i in range(ECE_BINS)])
            total = total_of(order)
            ref_pos = sum(as_bit(ref[k][col]) for k in keys)
            draws = plan(order, n_boot, seed, f"soft|{col}|{group}|{value}")
            for m in SOFT_METRICS:
                lo, hi = (percentile_interval(soft_metric(m, total_of([order[i] for i in d])) for d in draws)
                          if draws else (None, None))
                out.append({"indicator": col, "group": group, "group_value": value, "metric": m,
                            "value": r3(soft_metric(m, total)), "lo": r3(lo), "hi": r3(hi), "n": len(keys),
                            "n_clusters": len(order), "ref_pos": ref_pos, "testable": int(ref_pos >= min_pos),
                            "note": "soft labels against the reference"})
    return out


def compare(a_rows, b_rows, ref_rows=None, metrics=None, groups=("register",), n_boot=1000, seed=7,
            min_pos=5, cluster="auto"):
    """two readings of the same comments -> how they differ, with paired
    intervals: each resample draws the same clusters for both.
      no reference   how well the two agree (symmetric metrics), and the
                     shift in how often each indicator fires (b minus a)
      a reference    each metric's change against it (b minus a) ~"""
    a, b = by_row(a_rows), by_row(b_rows)
    ref = by_row(ref_rows) if ref_rows else None
    cols = [c for c in indicators(ref_rows or a_rows, b_rows, groups) if c in a_rows[0] and c not in COUNTS]
    out = []
    for col in cols:
        grids = [a, b, ref] if ref else [a, b]
        anchor = grids[-1]
        for group, value in cells_of(grids, groups):
            keys = keys_for(grids, col, group, value)
            order, members = _clustered(keys, anchor, cluster)
            draws = plan(order, n_boot, seed, f"pair|{col}|{group}|{value}")
            common = {"indicator": col, "group": group, "group_value": value, "n": len(keys),
                      "n_clusters": len(order)}
            if ref:
                ta = {c: table([(as_bit(a[k][col]), as_bit(ref[k][col])) for k in m]) for c, m in members.items()}
                tb = {c: table([(as_bit(b[k][col]), as_bit(ref[k][col])) for k in m]) for c, m in members.items()}

                def tot(tabs, cs):
                    return tuple(sum(tabs[c][j] for c in cs) for j in range(4))
                A, B = tot(ta, order), tot(tb, order)
                ref_pos = A[0] + A[2]
                for m in (metrics or BINARY_METRICS):
                    va, vb = binary_metric(m, A), binary_metric(m, B)
                    diffs = []
                    for d in draws:
                        cs = [order[i] for i in d]
                        x, y = binary_metric(m, tot(ta, cs)), binary_metric(m, tot(tb, cs))
                        diffs.append(None if x is None or y is None else y - x)
                    lo, hi = percentile_interval(diffs) if draws else (None, None)
                    out.append({**common, "metric": f"diff_{m}",
                                "value": r3(None if va is None or vb is None else vb - va),
                                "lo": r3(lo), "hi": r3(hi), "ref_pos": ref_pos, "pred_pos": B[0] + B[1],
                                "testable": int(ref_pos >= min_pos), "note": "b minus a, against the reference"})
            else:
                tabs = {c: table([(as_bit(b[k][col]), as_bit(a[k][col])) for k in m]) for c, m in members.items()}

                def tot(cs):
                    return tuple(sum(tabs[c][j] for c in cs) for j in range(4))
                T = tot(order)
                a_pos, b_pos = T[0] + T[2], T[0] + T[1]
                testable = int(max(a_pos, b_pos) >= min_pos)
                for m in (metrics or SYMMETRIC_METRICS):
                    if m not in SYMMETRIC_METRICS:
                        continue
                    lo, hi = (percentile_interval(binary_metric(m, tot([order[i] for i in d])) for d in draws)
                              if draws else (None, None))
                    out.append({**common, "metric": m, "value": r3(binary_metric(m, T)), "lo": r3(lo),
                                "hi": r3(hi), "ref_pos": a_pos, "pred_pos": b_pos, "testable": testable,
                                "note": "a against b"})
                shift = []
                for d in draws:
                    t = tot([order[i] for i in d])
                    shift.append(((t[0] + t[1]) - (t[0] + t[2])) / sum(t) if sum(t) else None)
                lo, hi = percentile_interval(shift) if draws else (None, None)
                out.append({**common, "metric": "prevalence_shift",
                            "value": r3((b_pos - a_pos) / len(keys) if keys else None), "lo": r3(lo),
                            "hi": r3(hi), "ref_pos": a_pos, "pred_pos": b_pos, "testable": testable,
                            "note": "share firing in b minus share in a"})
    return out


def reading_rows(pred_rows):
    """how the reading itself went: comments, unreadable answers, span flags. ~"""
    unreadable = sum(1 for r in pred_rows if str(r.get("n_ok", "1")).strip() in ("0", "0.0"))
    facts = [("n_comments", len(pred_rows)), ("n_unreadable", unreadable)]
    for c in ("n_span_failures", "n_spans_not_found", "n_spans_too_long"):
        if pred_rows and c in pred_rows[0]:
            facts.append((c, round(sum(float(r[c]) for r in pred_rows if not blank(r.get(c))), 3)))
    return [{"indicator": "(reading)", "group": "all", "group_value": "all", "metric": name, "value": v,
             "n": len(pred_rows), "note": "how the reading went, not an agreement"} for name, v in facts]


# -- power ----------------------------------------------------------------------
def simulate_kappa_width(n, prevalence, kappa, sims, rng):
    """the width of the middle 95% of Cohen's kappa over sims samples of n
    comments, where both readers say yes at the prevalence and agree at the
    true kappa. None when kappa is mostly undefined at that n. ~"""
    p1 = prevalence + kappa * (1 - prevalence)
    p0 = prevalence * (1 - kappa)
    vals = []
    for _ in range(sims):
        a = b = c = 0
        for _ in range(n):
            y = rng.random() < prevalence
            x = rng.random() < (p1 if y else p0)
            a += x and y
            b += x and not y
            c += y and not x
        v = binary_metric("cohen_kappa", (a, b, c, n - a - b - c))
        if v is not None:
            vals.append(v)
    if len(vals) < sims * 0.9:
        return None
    lo, hi = percentile_interval(vals)
    return None if lo is None else hi - lo


POWER_ROW = ["prevalence", "true_kappa", "target_width", "n_needed", "expected_positives", "sims"]


def power_table(prevalences, kappas, widths, n_grid, sims=400, seed=7):
    """for each prevalence, true kappa and target width: the smallest n on the
    grid whose kappa interval is that narrow, and the positives it implies. ~"""
    out = []
    for prev in prevalences:
        for kap in kappas:
            rng = random.Random(f"{seed}|{prev}|{kap}")
            width_at = {n: simulate_kappa_width(n, prev, kap, sims, rng) for n in n_grid}
            for w in widths:
                need = next((n for n in n_grid if width_at[n] is not None and width_at[n] <= w), None)
                out.append({"prevalence": prev, "true_kappa": kap, "target_width": w,
                            "n_needed": need if need is not None else f">{max(n_grid)}",
                            "expected_positives": round(need * prev, 1) if need else "", "sims": sims})
    return out
