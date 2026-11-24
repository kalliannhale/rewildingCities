"""
roots/_shared/audits.py
Kalli A. Hale | November 2026 | rewildingCities

What the reader's audits share, computed one way (D-419). Each audit checks
the reader against something outside itself: Kalli's coding
(list_disagreements, error_correlates), the record (check_criterion),
another instrument (compare_toxicity), its own raw words
(score_parse_audit) and what it remembers (score_knowledge_read). Whatever
two of them could compute differently lives here, once:

  the cells        every comment and indicator two grids both hold, with
                   its outcome (both, pred_only, ref_only, neither). The
                   comments are the ones agreement.evaluate counts
                   (keys_for), so a listed disagreement always matches the
                   table its kappa came from.
  the headline     the indicators an audit pools over by default: the
                   comment flags, the DARVO moves, the patterns and the
                   outcomes. The axis-by-structure cells are too sparse to
                   pool on about 50 comments, and are asked for by name.
  ratios           a rate summed over clusters (a unit-test pair, or a
                   comment), with its interval from agreement.plan, so the
                   resamples are the ones every other primitive draws.
  ranks            Spearman's rho and the AUC, written out here so no
                   library version can change them.
  the blind rule   a blind reference is used only when its sheet matches a
                   seal (D-417), the rule evaluate_llm_reader applies.
  how a judgment   one line per judgment, for a person reading an audit:
  reads            who, which way, on what, by which move, and the words.
"""
import re

from roots._shared import agreement as ag

OUTCOMES = {(1, 1): "both", (1, 0): "pred_only", (0, 1): "ref_only", (0, 0): "neither"}
ERRORS = ("pred_only", "ref_only")
HEADLINE = ("case_reference", "counter_speech", "any_reversal", "record__discredited", "darvo_deny",
            "darvo_attack", "darvo_reverse", "pattern_excusing", "pattern_criminalizing",
            "pattern_upholding", "outcome_criminalization_of_trauma", "outcome_impunity",
            "counter_reporter", "counter_reported")
SEP = " \u00b7 "
TRUE = ("1", "true", "True", "yes")


# -- the cells -----------------------------------------------------------------
def shared_indicators(pred_rows, ref_rows, asked=None):
    """the indicators both grids hold: the asked ones, or every one. returns
    (columns, asked names neither grid holds). counts are never cells. ~"""
    every = [c for c in ag.indicators(ref_rows, pred_rows) if c not in ag.COUNTS]
    if not asked:
        return every, []
    return [c for c in asked if c in every], [c for c in asked if c not in every]


def headline(pred_rows, ref_rows):
    every, _ = shared_indicators(pred_rows, ref_rows)
    return [c for c in HEADLINE if c in every]


def cells(pred_rows, ref_rows, columns):
    """every (comment, indicator) both grids hold with no blank cell. ~"""
    pred, ref = ag.by_row(pred_rows), ag.by_row(ref_rows)
    out = []
    for col in columns:
        for k in ag.keys_for([pred, ref], col, "all", "all"):
            p, r = ag.as_bit(pred[k][col]), ag.as_bit(ref[k][col])
            out.append({"comment_row": k, "indicator": col, "outcome": OUTCOMES[(p, r)], "pred": p, "ref": r})
    return out


# -- ratios and resamples ------------------------------------------------------
def cluster_of(ref_rows, cluster="auto"):
    """comment_row -> its cluster: the same choice agreement makes. ~"""
    return ag.cluster_key(ag.by_row(ref_rows), cluster)


def ratio(units, cluster_fn, n_boot, seed, cell):
    """units are (key, numerator, denominator, weight). the weighted ratio of
    sums, its interval over resampled clusters, and the cluster count. ~"""
    sums, order = {}, []
    for key, num, den, w in units:
        c = cluster_fn(key)
        if c not in sums:
            sums[c] = [0.0, 0.0]
            order.append(c)
        sums[c][0] += w * num
        sums[c][1] += w * den

    def value(cs):
        n = sum(sums[c][0] for c in cs)
        d = sum(sums[c][1] for c in cs)
        return n / d if d else None
    point = value(order)
    draws = ag.plan(order, n_boot, seed, cell)
    lo, hi = ag.percentile_interval(value([order[i] for i in d]) for d in draws) if draws else (None, None)
    return point, lo, hi, len(order)


def resampled(order, members, stat, n_boot, seed, cell):
    """any statistic of a set of keys, with its interval over resampled
    clusters. members maps a cluster to its keys. ~"""
    point = stat([k for c in order for k in members[c]])
    draws = ag.plan(order, n_boot, seed, cell)
    vals = (stat([k for i in d for k in members[order[i]]]) for d in draws)
    lo, hi = ag.percentile_interval(vals) if draws else (None, None)
    return point, lo, hi


def clustered(keys, cluster_fn):
    order, members = [], {}
    for k in keys:
        c = cluster_fn(k)
        if c not in members:
            members[c] = []
            order.append(c)
        members[c].append(k)
    return order, members


# -- ranks ---------------------------------------------------------------------
def ranks(xs):
    """average ranks, ties sharing their mean rank. ~"""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return None if not sxx or not syy else sxy / (sxx * syy) ** 0.5


def spearman(x, y):
    """Spearman's rho: Pearson's r on the ranks. None when either side does
    not vary. ~"""
    return pearson(ranks(x), ranks(y))


def auc(scores, labels):
    """the chance a firing comment scores above a quiet one, ties counted
    half (the Mann-Whitney form). 0.5 is no information. ~"""
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg:
        return None
    r = ranks(list(pos) + list(neg))
    return (sum(r[:len(pos)]) - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


# -- the blind rule ------------------------------------------------------------
def blind_problem(ref_rows, holds_doc):
    """None when the reference may be used; otherwise why not (D-417). ~"""
    from soil._shared import blind_holds
    first = ref_rows[0] if ref_rows else {}
    if str(first.get("meta_reader_blind", "")).strip() not in TRUE:
        return None
    if holds_doc is None:
        return "a blind reference needs the holds file, to check its seal"
    sheet = first.get("meta_reader_sheet_hash", "")
    if sheet not in blind_holds.sealed_hashes(holds_doc):
        return (f"the reference's sheet ({sheet or 'no hash'}) matches no seal: seal it with "
                f"canopy.tools.discourse_holds before it is audited, and never edit it after")
    return None


def reference_kind(ref_rows):
    first = ref_rows[0] if ref_rows else {}
    drafted = sum(1 for r in ref_rows if r.get("meta_coding_status") == "drafted")
    return first.get("meta_reader_kind", ""), drafted


# -- how a judgment reads ------------------------------------------------------
def judgment_text(j):
    """one judgment as one line a person can read. ~"""
    bits = [f"{j.get('about')} {j.get('axis')}{SEP}{j.get('direction')}"]
    if j.get("structures"):
        bits.append("on " + ", ".join(j["structures"]))
    if j.get("move"):
        bits.append(f"move {j['move']}")
    if j.get("stereotype"):
        bits.append(f"stereotype {j['stereotype']}")
    if j.get("requires_wrong"):
        bits.append("needs wrong: " + ", ".join(j["requires_wrong"]))
    bits.append(f"\u201c{j.get('evidence') or ''}\u201d")
    if j.get("flags"):
        bits.append("[" + ", ".join(j["flags"]) + "]")
    return "; ".join(bits)


def readings_by_row(doc):
    """a comment_labels doc -> {comment_row: one line per run}: each run's
    judgments, or its status when it could not be read. ~"""
    if not doc:
        return {}, {}
    runs, notes = {}, {}
    for rec in doc.get("records", []):
        if rec.get("status") == "ok":
            js = (rec.get("labels") or {}).get("judgments", [])
            text = " | ".join(judgment_text(j) for j in js) or "(no judgments)"
        else:
            text = f"({rec.get('status')})"
        runs.setdefault(rec["comment_row"], []).append((rec.get("run", 0), text))
        if rec.get("notes"):
            notes.setdefault(rec["comment_row"], []).extend(rec["notes"])
    out = {}
    for k, rs in runs.items():
        rs.sort()
        out[k] = rs[0][1] if len(rs) == 1 else " || ".join(f"run {r}: {t}" for r, t in rs)
    return out, {k: "; ".join(v) for k, v in notes.items()}


def n_words(text):
    return len(re.findall(r"\S+", str(text or "")))


def length_bin(n, edges):
    """a word count -> its bin's name, from ascending edges: (10, 30) gives
    under_10, 10_to_29, 30_plus. ~"""
    edges = sorted(int(e) for e in edges)
    if n < edges[0]:
        return f"under_{edges[0]}"
    for lo, hi in zip(edges, edges[1:]):
        if n < hi:
            return f"{lo}_to_{hi - 1}"
    return f"{edges[-1]}_plus"
