"""
roots/_shared/measurement.py
Kalli A. Hale | November 2026 | rewildingCities

The measurement model's arithmetic, written once (group 5, D-427, D-428).
The five model primitives (simulate_responses, fit_measurement_model,
compare_models, score_recovery, profile_sections) read and write through
here, so nothing that could drift between them is written twice:

  the items        the axis-by-structure cells of a judgment grid, named
                   as derive_judgments names them (<axis>__<structure>)
  what is fit      a cell enters the model only where it fires at least
                   min_fires times; a structure gets a factor only where
                   at least three of its cells enter (CB-D09, CB-D41). The
                   rest are reported as left out, with the reason
  the error rates  se and sp per cell from an evaluation receipt, as Beta
                   priors from the counts behind its recall (D-429)
  the predictor    one numpy formula for the three structures (higher
                   order, bifactor, general). simulate_responses draws
                   from it, and the fit recomputes likelihoods and pi from
                   the posterior with it; a test holds it equal to the
                   PyMC model's own likelihood
  pi               P(z = 1 | y, se, sp) per cell, combined to the chance a
                   comment contributes at least one move (CB-D35)
  diagnostics      rank-normalized split R-hat (Vehtari et al. 2021) and
                   PSIS-LOO (Vehtari, Gelman and Gabry 2017), written out
                   here so no library version can change them, the way
                   audits.py writes out Spearman and the AUC
  intervals        every posterior interval is the central 95%, said in
                   every row; a library's default width is never used
  shares           a section's share is a share of comments that do or do
                   not contribute, so each draw flips each comment's coin
                   (z from pi, seeded by the section's name): the interval
                   carries every comment's own outcome, not only the
                   uncertainty in its probability (D-432)

The model (full_plan.md), with the true response z marginalized out so
NUTS never samples a discrete variable:

  P(y = 1) = se * p + (1 - sp) * (1 - p),   p = logistic(eta)

  higher_order  eta = thetaS @ Lambda.T - d
                thetaS = g * thetaG + sqrt(1 - g^2) * zS
  bifactor      eta = a * thetaG + zS @ Lambda.T - d
  general       eta = a * thetaG - d
  every one     thetaG = sqrt(rho) * u[section] + gamma * after
                         + gamma_on * on_event_day + sqrt(1 - rho) * zG

theta_section = sqrt(rho) * u is a section's intensity. Lambda's target
loadings (a cell on its own structure) are positive; every cross-loading
has a small-variance prior: the Bayesian form of ESEM, named as such.
"""
import math
import zlib

import numpy as np

AXES = ("credibility", "concern", "punishment", "power")
STRUCTURES = ("higher_order", "bifactor", "general")
MIN_CELLS_PER_FACTOR = 3
INTERVAL = (2.5, 97.5)
INTERVAL_NOTE = "central 95% interval"
TINY = 1e-9


# -- the items -----------------------------------------------------------------
def is_cell(col):
    parts = col.split("__")
    return len(parts) == 2 and parts[0] in AXES and bool(parts[1])


def structure_of(cell):
    return cell.split("__")[1]


def cell_columns(header):
    """the grid's axis-by-structure columns, in the grid's order. ~"""
    return [c for c in header if is_cell(c)]


def blank(v):
    return v is None or str(v).strip() == ""


def join_comments(grid, comments):
    """grid rows with the section_id, weight, era and event flags of their
    masked comments, joined on comment_row. A row key is stable only within
    one masking, so a grid row its comments do not hold is refused. ~"""
    by = {r["comment_row"]: r for r in comments}
    missing = [r["comment_row"] for r in grid if r["comment_row"] not in by]
    if missing:
        raise ValueError(f"{len(missing)} grid row(s) are not in the masked comments (e.g. {missing[0]}): "
                         f"a grid joins only the masking it was read from")
    out = []
    for r in grid:
        c = by[r["comment_row"]]
        extra = {k: v for k, v in c.items()
                 if k in ("section_id", "weight", "era", "window_index", "window_start") or k.startswith("after_")}
        out.append({**r, **extra})
    return out


def observed(rows, cells):
    """rows -> (the rows every cell of which can be read, as an int matrix,
    and how many rows were left out because an answer was unreadable). ~"""
    keep, y = [], []
    for r in rows:
        if any(blank(r.get(c)) for c in cells):
            continue
        keep.append(r)
        y.append([int(float(r[c]) >= 0.5) for c in cells])
    return keep, np.array(y, dtype=np.int8).reshape(len(keep), len(cells)), len(rows) - len(keep)


def select(cells, y, min_fires, structure, min_cells=MIN_CELLS_PER_FACTOR):
    """which cells and factors are fit. returns (cells kept, factors, left
    out as {cell: reason}). a cell fires too rarely, or belongs to a
    structure with fewer than min_cells cells left: both are said. ~"""
    fires = y.sum(axis=0) if len(y) else np.zeros(len(cells), dtype=int)
    left = {c: f"fires {int(n)} time(s), under min_fires {min_fires}" for c, n in zip(cells, fires) if n < min_fires}
    kept = [c for c in cells if c not in left]
    if structure == "general":
        return kept, [], left
    by = {}
    for c in kept:
        by.setdefault(structure_of(c), []).append(c)
    factors = [s for s, cs in by.items() if len(cs) >= min_cells]
    for s, cs in by.items():
        if s not in factors:
            for c in cs:
                left[c] = f"its structure {s} has {len(cs)} cell(s) fit, under {min_cells}: reported as a profile"
    return [c for c in kept if structure_of(c) in factors], factors, left


def target_matrix(cells, factors):
    """C x S: 1 where a cell sits on its own structure's factor. ~"""
    t = np.zeros((len(cells), len(factors)))
    for i, c in enumerate(cells):
        if structure_of(c) in factors:
            t[i, factors.index(structure_of(c))] = 1.0
    return t


# -- error rates ---------------------------------------------------------------
def rates_from_scores(rows, cells, register, scope="cell", min_pos=5):
    """an evaluation receipt's long table -> ({cell: (a_se, b_se, a_sp, b_sp)},
    {cell: reason left out}). The counts are read back from the recall row:
    TP = recall * ref_pos, FN = ref_pos - TP, FP = pred_pos - TP, TN = n -
    ref_pos - FP. scope "axis" pools the 2x2 tables of an axis's cells. ~"""
    tables = {}
    for r in rows:
        if r.get("metric") != "recall" or r.get("group") != "register" or r.get("group_value") != register:
            continue
        if blank(r.get("value")) or blank(r.get("ref_pos")) or blank(r.get("n")):
            continue
        ref_pos, pred_pos, n = int(float(r["ref_pos"])), int(float(r["pred_pos"])), int(float(r["n"]))
        tp = int(round(float(r["value"]) * ref_pos))
        fn, fp = ref_pos - tp, pred_pos - tp
        tn = n - ref_pos - fp
        if min(tp, fn, fp, tn) < 0:
            continue
        tables[r["indicator"]] = (tp, fn, fp, tn)
    out, left = {}, {}
    for c in cells:
        if scope == "axis":
            axis = c.split("__")[0]
            ts = [t for k, t in tables.items() if is_cell(k) and k.split("__")[0] == axis]
            if not ts:
                left[c] = f"no {register} rates for any {axis} cell in the receipt"
                continue
            tp, fn, fp, tn = (sum(t[i] for t in ts) for i in range(4))
        else:
            if c not in tables:
                left[c] = f"no {register} rates for this cell in the receipt"
                continue
            tp, fn, fp, tn = tables[c]
        if tp + fn < min_pos:
            left[c] = f"{tp + fn} {register} reference positive(s), under min_positives {min_pos}: untestable"
            continue
        out[c] = (tp + 1, fn + 1, tn + 1, fp + 1)
    return out, left


# -- the predictor -------------------------------------------------------------
def theta_general(params, sec_idx, after, on):
    """params for one draw -> thetaG for every comment. ~"""
    rho = params["rho"]
    t = math.sqrt(rho) * params["u"][sec_idx] + math.sqrt(1 - rho) * params["zG"]
    if after is not None:
        t = t + params.get("gamma", 0.0) * after + params.get("gamma_on", 0.0) * on
    return t


def lambda_matrix(params, target):
    """the C x S loading matrix: targets from lam_target, the rest cross. ~"""
    return target * params["lam_target"][:, None] + (1 - target) * params["lam_cross"]


def eta_of(structure, params, target, sec_idx, after, on):
    """one draw's linear predictor, N x C. ~"""
    tg = theta_general(params, sec_idx, after, on)
    d = params["d"][None, :]
    if structure == "general":
        return tg[:, None] * params["a"][None, :] - d
    lam = lambda_matrix(params, target)
    if structure == "bifactor":
        return tg[:, None] * params["a"][None, :] + params["zS"] @ lam.T - d
    g = params["g"]
    ts = tg[:, None] * g[None, :] + np.sqrt(1 - g ** 2)[None, :] * params["zS"]
    return ts @ lam.T - d


def logistic(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40, 40)))


def observed_prob(p, se, sp):
    """P(y = 1): the reader's label, given the true chance p. ~"""
    return np.clip(se * p + (1 - sp) * (1 - p), TINY, 1 - TINY)


def loglik_rows(y, p, se, sp):
    """each comment's log likelihood, summed over its cells. ~"""
    q = observed_prob(p, se, sp)
    return (y * np.log(q) + (1 - y) * np.log(1 - q)).sum(axis=1)


def pi_rows(y, p, se, sp):
    """the chance each comment contributes at least one move: one minus
    the chance that no cell's true response is 1, given what was read. ~"""
    p = np.clip(p, TINY, 1 - TINY)
    on = se * p / np.clip(se * p + (1 - sp) * (1 - p), TINY, None)
    off = (1 - se) * p / np.clip((1 - se) * p + sp * (1 - p), TINY, None)
    post = np.where(y == 1, on, off)
    return 1 - np.prod(1 - post, axis=1)


# -- diagnostics ---------------------------------------------------------------
def _rhat_basic(x):
    m, n = x.shape
    if n < 2 or m < 2:
        return float("nan")
    means = x.mean(axis=1)
    b = n * means.var(ddof=1)
    w = x.var(axis=1, ddof=1).mean()
    if w == 0:
        return 1.0 if b == 0 else float("inf")
    return math.sqrt(((n - 1) / n * w + b / n) / w)


def _rank_normal(x):
    from scipy.special import ndtri
    flat = x.ravel()
    order = flat.argsort(kind="mergesort")
    ranks = np.empty(len(flat))
    ranks[order] = np.arange(1, len(flat) + 1)
    sorted_vals = flat[order]
    i = 0
    while i < len(flat):
        j = i
        while j + 1 < len(flat) and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = (i + j + 2) / 2
        i = j + 1
    return ndtri((ranks - 0.375) / (len(flat) + 0.25)).reshape(x.shape)


def rhat(chains):
    """rank-normalized split R-hat of one scalar, chains x draws: the larger
    of the bulk and the folded (tail) value. ~"""
    x = np.asarray(chains, dtype=float)
    if x.ndim != 2:
        raise ValueError("rhat needs chains x draws")
    half = x.shape[1] // 2
    if half < 2:
        return float("nan")
    split = np.concatenate([x[:, :half], x[:, -half:]], axis=0)
    bulk = _rhat_basic(_rank_normal(split))
    folded = _rhat_basic(_rank_normal(np.abs(split - np.median(split))))
    return max(bulk, folded)


def max_rhat(arrays):
    """{name: chains x draws x ...} -> (the largest R-hat, the parameter it
    belongs to). ~"""
    worst, where = 0.0, ""
    for name, a in arrays.items():
        a = np.asarray(a, dtype=float)
        flat = a.reshape(a.shape[0], a.shape[1], -1)
        for k in range(flat.shape[2]):
            r = rhat(flat[:, :, k])
            if not math.isnan(r) and r > worst:
                worst, where = r, f"{name}[{k}]" if flat.shape[2] > 1 else name
    return worst, where


def _logsumexp(a, axis=None):
    m = np.max(a, axis=axis, keepdims=True)
    out = m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True))
    return np.squeeze(out, axis=axis) if axis is not None else float(out.ravel()[0])


def _gpdfit(x):
    """a generalized Pareto fit to sorted positive exceedances (Zhang and
    Stephens 2009, with the weak prior on k of Vehtari et al.). ~"""
    n = len(x)
    m_est = 30 + int(n ** 0.5)
    b = 1 - np.sqrt(m_est / (np.arange(1, m_est + 1) - 0.5))
    b /= 3 * x[int(n / 4 + 0.5) - 1]
    b += 1 / x[-1]
    k = np.log1p(-b[:, None] * x).mean(axis=1)
    len_scale = n * (np.log(-(b / k)) - k - 1)
    weights = 1 / np.exp(len_scale - len_scale[:, None]).sum(axis=1)
    real = weights >= 10 * np.finfo(float).eps
    weights, b = weights[real], b[real]
    weights /= weights.sum()
    b_post = np.sum(b * weights)
    k_post = np.log1p(-b_post * x).mean()
    sigma = -k_post / b_post
    k_post = (n * k_post + 10 * 0.5) / (n + 10)
    return k_post, sigma


def _gpinv(p, k, sigma):
    if abs(k) < np.finfo(float).eps:
        return -sigma * np.log1p(-p)
    return sigma * np.expm1(-k * np.log1p(-p)) / k


def psis_weights(log_ratios):
    """one observation's log importance ratios -> (smoothed, normalized log
    weights, Pareto k). ~"""
    lw = np.array(log_ratios, dtype=float)
    s = len(lw)
    lw -= lw.max()
    m = int(math.ceil(min(0.2 * s, 3 * math.sqrt(s))))
    order = np.argsort(lw)
    cutoff = max(lw[order[-m - 1]], math.log(np.finfo(float).tiny))
    tail = np.where(lw > cutoff)[0]
    k = float("inf")
    if len(tail) > 4:
        t_order = tail[np.argsort(lw[tail])]
        exceed = np.exp(lw[t_order]) - math.exp(cutoff)
        k, sigma = _gpdfit(exceed)
        if np.isfinite(k) and sigma > 0:
            probs = (np.arange(1, len(t_order) + 1) - 0.5) / len(t_order)
            lw[t_order] = np.log(_gpinv(probs, k, sigma) + math.exp(cutoff))
            lw[lw > 0] = 0.0
    lw -= _logsumexp(lw)
    return lw, float(k)


def psis_loo(loglik):
    """draws x observations -> {elpd_loo, se, p_loo, k (per observation),
    elpd_i, k_threshold}. ~"""
    ll = np.asarray(loglik, dtype=float)
    s, n = ll.shape
    elpd_i, ks = np.empty(n), np.empty(n)
    for i in range(n):
        lw, k = psis_weights(-ll[:, i])
        elpd_i[i] = _logsumexp(lw + ll[:, i])
        ks[i] = k
    lppd_i = np.array([_logsumexp(ll[:, i]) for i in range(n)]) - math.log(s)
    return {"elpd_loo": float(elpd_i.sum()), "se": float(math.sqrt(n * elpd_i.var())),
            "p_loo": float(lppd_i.sum() - elpd_i.sum()), "elpd_i": elpd_i, "k": ks,
            "k_threshold": min(1 - 1 / math.log10(s), 0.7) if s > 10 else 0.7}


# -- summaries -----------------------------------------------------------------
def interval(draws, axis=0):
    lo, hi = np.percentile(np.asarray(draws, dtype=float), INTERVAL, axis=axis)
    return lo, hi


def weighted_share_draws(pi, weights, members):
    """draws x N pi and the weights -> draws of the weighted mean of pi:
    the expected share, without any comment's own outcome. Its interval
    is too narrow for a share of comments (D-432); realized_share_draws is
    the one a share is reported with. ~"""
    w = np.asarray(weights, dtype=float)[members]
    return (pi[:, members] * w[None, :]).sum(axis=1) / w.sum()


def realized_share_draws(pi, weights, members, seed, cell):
    """draws x N pi and the weights -> draws of the weighted share of the
    comments that contribute: in every draw each comment's z is drawn from
    its pi, from a generator seeded by the seed and the cell's name, so the
    same section always draws the same coins (D-432). ~"""
    w = np.asarray(weights, dtype=float)[members]
    rng = np.random.default_rng(zlib.crc32(f"{seed}|{cell}".encode()))
    p = pi[:, members]
    z = rng.random(p.shape) < p
    return (z * w[None, :]).sum(axis=1) / w.sum()


def r3(x):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 3)


# -- simulation ----------------------------------------------------------------
def simulate(spec, rng):
    """a declared model -> (grid rows, truth). Everything the run did not
    declare is written into the truth, so a recovery is scored against
    exactly what was drawn. ~"""
    structure = spec.get("structure", "higher_order")
    if structure not in STRUCTURES:
        raise ValueError(f"structure must be one of {', '.join(STRUCTURES)}")
    n_sec = int(spec["sections"])
    per = spec["comments_per_section"]
    per = [int(per)] * n_sec if not isinstance(per, list) else [int(x) for x in per]
    if len(per) != n_sec:
        raise ValueError("comments_per_section lists one count per section")
    structs = spec["structures"]
    cells = []
    for s, k in structs.items():
        if int(k) > len(AXES):
            raise ValueError(f"{s}: a structure has at most {len(AXES)} cells, one per axis")
        cells += [f"{a}__{s}" for a in AXES[:int(k)]]
    factors = list(structs) if structure != "general" else []
    target = target_matrix(cells, factors)
    c, s_n, n = len(cells), len(factors), sum(per)
    sec_idx = np.repeat(np.arange(n_sec), per)

    def per_name(v, names, default):
        if v is None:
            v = default
        if isinstance(v, dict):
            return np.array([float(v[x]) for x in names])
        return np.full(len(names), float(v))
    rho = float(spec.get("rho", 0.3))
    params = {"rho": rho, "u": rng.normal(size=n_sec), "zG": rng.normal(size=n),
              "d": per_name(spec.get("d"), cells, 2.5)}
    event = spec.get("event")
    after = on = None
    if event:
        share = float(spec.get("after_share", 0.5))
        on_share = float(spec.get("on_share", 0.0))
        draw = rng.random(n)
        on = (draw < on_share).astype(float)
        after = ((draw >= on_share) & (draw < on_share + share * (1 - on_share))).astype(float)
        params["gamma"] = float(spec.get("gamma", 0.0))
        params["gamma_on"] = float(spec.get("gamma_on", 0.0))
    if structure in ("bifactor", "general"):
        params["a"] = per_name(spec.get("general_loading"), cells, 1.0)
    if structure != "general":
        params["lam_target"] = per_name(spec.get("target_loading"), cells, 1.5)
        params["lam_cross"] = rng.normal(0, float(spec.get("cross_sd", 0.1)), size=(c, s_n))
        params["zS"] = rng.normal(size=(n, s_n))
        if structure == "higher_order":
            params["g"] = per_name(spec.get("g"), factors, 0.7)
    se = per_name(spec["se"], cells, None)
    sp = per_name(spec["sp"], cells, None)
    p = logistic(eta_of(structure, params, target, sec_idx, after, on))
    z = (rng.random(p.shape) < p).astype(int)
    y = np.where(z == 1, rng.random(p.shape) < se, rng.random(p.shape) < 1 - sp).astype(int)
    rows = []
    for i in range(n):
        row = {"comment_row": f"s{i + 1:05d}", "section_id": f"sec{sec_idx[i] + 1:03d}", "weight": 1.0,
               "meta_simulated": 1}
        if event:
            row[f"after_{event}"] = "" if on[i] else int(after[i])
        row.update({cl: int(y[i, k]) for k, cl in enumerate(cells)})
        rows.append(row)
    any_z = z.max(axis=1)
    sections = [f"sec{j + 1:03d}" for j in range(n_sec)]
    truth = {"structure": structure, "cells": cells, "factors": factors, "sections": sections,
             "theta_section": (math.sqrt(rho) * params["u"]).tolist(), "rho": rho,
             "d": params["d"].tolist(), "se": se.tolist(), "sp": sp.tolist(),
             "section_share": [float(any_z[sec_idx == j].mean()) for j in range(n_sec)],
             "share_all": float(any_z.mean()), "event": event,
             "gamma": params.get("gamma"), "gamma_on": params.get("gamma_on"),
             "n_comments": n, "seed": spec.get("seed")}
    if structure != "general":
        truth["lam_target"] = params["lam_target"].tolist()
        truth["lam_cross"] = params["lam_cross"].tolist()
    if structure == "higher_order":
        truth["g"] = params["g"].tolist()
    if structure in ("bifactor", "general"):
        truth["a"] = params["a"].tolist()
    return rows, truth


# -- the draws file ------------------------------------------------------------
def save_draws(path, arrays, meta):
    """posterior_draws: one .npz, every array with its chain and draw axes
    first, and the run's facts as one json string. ~"""
    import json
    np.savez_compressed(path, meta=np.array(json.dumps(meta)), **arrays)


def load_draws(path):
    import json
    with np.load(path, allow_pickle=False) as f:
        arrays = {k: f[k] for k in f.files if k != "meta"}
        meta = json.loads(str(f["meta"]))
    return arrays, meta


def flat(a):
    """chains x draws x ... -> (chains * draws) x ... ~"""
    a = np.asarray(a)
    return a.reshape((a.shape[0] * a.shape[1],) + a.shape[2:])
