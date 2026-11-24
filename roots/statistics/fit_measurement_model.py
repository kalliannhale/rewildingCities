"""
roots/statistics/fit_measurement_model.py
Kalli A. Hale | November 2026 | rewildingCities

A judgment grid (or a simulated one) -> posterior draws of the measurement
model (group 5, D-426 to D-429): theta for every comment section, the
structure factors and power reversal above them, and pi, the chance each
comment contributes at least one move of the pattern, with the reader's
error rates carried through.

THE LADDER (D-426). The plan of record's structure is higher_order; the
comparison is bifactor; the pre-committed fallback is the general factor
alone. When a fit does not converge (any R-hat above 1.01, or any
divergence, sprint 05), the general factor is fit in its place and the
output says so; when that fails too, the receipt says the next rung is the
descriptive profiles, which never need a fit.

THE ENGINE (D-427). PyMC 6, NUTS (nuts_sampler "pymc", named, so an
installed nutpie never changes the sampler), 4 chains. The true response z
is marginalized out. Cross-loadings have small-variance priors, the
Bayesian form of ESEM, not target rotation. The priors are the defaults
below, recorded in every receipt; Report 1 section 5.4 has not been read
against them (carried forward).

THE ERROR RATES (D-429).
  a reading     se and sp per cell come from an evaluation receipt
                (evaluate_llm_reader's long table) as Beta priors, for one
                declared register (overt or coded). A cell whose rates are
                untestable leaves the fit and is listed. Fixed numbers are
                refused: a real fit's rates are measured, never typed in.
  a simulation  the run declares them ("rates"), as numbers or, with
                rates_prior_n, as Beta priors around them.

WHAT IS FIT. Only the axis-by-structure cells, nothing else in the grid:
no balance, pattern or outcome ever enters the likelihood (sprint 05). A
comment with an unreadable answer is left out and counted. The section,
weight and event flag come from the masked comments (joined on
comment_row, within one masking) or, for a simulated grid, from the grid.
Weights are not in the likelihood; they weight pi when a section's share
is summed (profile_sections).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"grid": <judgment_grid | simulated_grid>,
            "comments": <masked_comments> (a reading's section and weight),
            "scores": <agreement_scores> (a reading's error rates)}
  output : posterior_draws (.npz): every array chains x draws first; pi
           and the pointwise log likelihood per comment; the run's facts as
           meta. Comment-level, so aggregate-only.
  params : {"structure": "higher_order" | "bifactor" | "general",
            "register": "overt" | "coded" (a reading: required),
            "rates_scope": "cell" | "axis", "min_positives": 5,
            "rates": {"se": .., "sp": ..} (a simulation: required),
            "rates_prior_n": null, "event": null, "min_fires": 3,
            "fallback": "general" | "none", "priors": {..},
            "draws": 2000, "tune": 2000, "chains": 4,
            "target_accept": 0.95, "seed": 7}

THE CHAINS (D-432). 2000 tuning steps, 2000 draws, target_accept 0.95, for
every fit, fixed before any real result: the first recovery read missed
R-hat by 0.0003 at 1000 and 1000, and converged cleanly at these.
"""
import csv
import math

import numpy as np

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import measurement as ms

PRIMITIVE = "fit_measurement_model"
PRIORS = {"target_sd": 1.0, "cross_sd": 0.1, "d_sd": 2.5, "g_alpha": 2.0, "g_beta": 2.0,
          "rho_alpha": 2.0, "rho_beta": 2.0, "gamma_sd": 1.0}
SAVED = ("theta_section", "rho", "d", "a", "lam_target", "lam_cross", "g", "gamma", "gamma_on", "se", "sp")
RHAT_MAX = 1.01


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def event_vectors(rows, event):
    """rows -> (after, on the event's day, rows kept, n undated left out). ~"""
    col = f"after_{event}"
    if rows and col not in rows[0]:
        raise ValueError(f"the rows carry no {col}: carry it through mask_comments, or declare no event")
    keep, after, on, undated = [], [], [], 0
    for r in rows:
        v = str(r.get(col, "")).strip()
        if v == "" and "era" in r and str(r.get("era", "")).strip() == "":
            undated += 1
            continue
        keep.append(r)
        after.append(1.0 if v in ("1", "1.0") else 0.0)
        on.append(1.0 if v == "" else 0.0)
    return np.array(after), np.array(on), keep, undated


def prepare(rows, structure, min_fires, event, rate_cells_left):
    """rows -> the data the model is fit to, and every cell left out. ~"""
    cells = ms.cell_columns(rows[0])
    rows, y, n_unreadable = ms.observed(rows, cells)
    if not rows:
        raise ValueError("no comment has every cell readable")
    after = on = None
    undated = 0
    if event:
        after, on, keep, undated = event_vectors(rows, event)
        if undated:
            idx = {id(r) for r in keep}
            mask = np.array([id(r) in idx for r in rows])
            rows, y = keep, y[mask]
    usable = [c for c in cells if c not in rate_cells_left]
    y = y[:, [cells.index(c) for c in usable]]
    kept, factors, left = ms.select(usable, y, min_fires, structure)
    left.update(rate_cells_left)
    y = y[:, [usable.index(c) for c in kept]]
    sections = sorted({str(r.get("section_id", "")) for r in rows})
    if "" in sections:
        raise ValueError("a row has no section_id: theta is a section's, so every row needs one")
    sec_idx = np.array([sections.index(str(r["section_id"])) for r in rows])
    weight = np.array([float(r["weight"]) if not ms.blank(r.get("weight")) else 1.0 for r in rows])
    return {"y": y, "cells": kept, "factors": factors, "left": left, "sections": sections, "sec_idx": sec_idx,
            "weight": weight, "after": after, "on": on, "comment_row": [r["comment_row"] for r in rows],
            "n_unreadable": n_unreadable, "n_undated": undated}


def model_of(data, structure, priors, rates):
    """the PyMC model. Its likelihood is the numpy one in measurement.py,
    written in pytensor; a test holds the two equal. ~"""
    import pymc as pm
    import pytensor.tensor as pt
    y, cells, factors = data["y"], data["cells"], data["factors"]
    n, c, s = y.shape[0], len(cells), len(factors)
    coords = {"cell": cells, "section": data["sections"]}
    if s:
        coords["factor"] = factors
    with pm.Model(coords=coords) as model:
        rho = pm.Beta("rho", alpha=priors["rho_alpha"], beta=priors["rho_beta"])
        u = pm.Normal("u", 0.0, 1.0, dims="section")
        theta_section = pm.Deterministic("theta_section", pt.sqrt(rho) * u, dims="section")
        z_g = pm.Normal("zG", 0.0, 1.0, shape=n)
        theta_g = theta_section[data["sec_idx"]] + pt.sqrt(1 - rho) * z_g
        if data["after"] is not None:
            gamma = pm.Normal("gamma", 0.0, priors["gamma_sd"])
            gamma_on = pm.Normal("gamma_on", 0.0, priors["gamma_sd"])
            theta_g = theta_g + gamma * data["after"] + gamma_on * data["on"]
        d = pm.Normal("d", 0.0, priors["d_sd"], dims="cell")
        if structure != "general":
            target = ms.target_matrix(cells, factors)
            lam_t = pm.HalfNormal("lam_target", sigma=priors["target_sd"], dims="cell")
            lam_x = pm.Normal("lam_cross", 0.0, priors["cross_sd"], shape=(c, s))
            lam = target * lam_t[:, None] + (1 - target) * lam_x
            z_s = pm.Normal("zS", 0.0, 1.0, shape=(n, s))
        if structure == "higher_order":
            g = pm.Beta("g", alpha=priors["g_alpha"], beta=priors["g_beta"], dims="factor")
            theta_s = theta_g[:, None] * g[None, :] + pt.sqrt(1 - g ** 2)[None, :] * z_s
            eta = pt.dot(theta_s, lam.T) - d[None, :]
        else:
            a = pm.HalfNormal("a", sigma=priors["target_sd"], dims="cell")
            eta = theta_g[:, None] * a[None, :] - d[None, :]
            if structure == "bifactor":
                eta = eta + pt.dot(z_s, lam.T)
        if rates["kind"] == "fixed":
            se, sp = rates["se"], rates["sp"]
        else:
            se = pm.Beta("se", alpha=rates["a_se"], beta=rates["b_se"], dims="cell")
            sp = pm.Beta("sp", alpha=rates["a_sp"], beta=rates["b_sp"], dims="cell")
        p = pt.sigmoid(eta)
        q = pt.clip(se * p + (1 - sp) * (1 - p), ms.TINY, 1 - ms.TINY)
        pm.Bernoulli("y", p=q, observed=y.astype("int64"))
    return model


def posterior(idata, name):
    try:
        return np.asarray(idata.posterior[name].values)
    except KeyError:
        return None


def derived(idata, data, structure, rates):
    """pi and each comment's log likelihood for every draw, from the numpy
    predictor. ~"""
    arr = {k: posterior(idata, k) for k in ("rho", "u", "zG", "d", "a", "lam_target", "lam_cross", "zS", "g",
                                             "gamma", "gamma_on", "se", "sp")}
    chains, draws = arr["rho"].shape[:2]
    target = ms.target_matrix(data["cells"], data["factors"])
    n = data["y"].shape[0]
    pi = np.empty((chains, draws, n), dtype=np.float32)
    ll = np.empty((chains, draws, n), dtype=np.float32)
    for ci in range(chains):
        for di in range(draws):
            prm = {k: (v[ci, di] if v is not None else None) for k, v in arr.items()}
            prm["rho"] = float(prm["rho"])
            for k in ("gamma", "gamma_on"):
                if prm[k] is not None:
                    prm[k] = float(prm[k])
            p = ms.logistic(ms.eta_of(structure, prm, target, data["sec_idx"], data["after"], data["on"]))
            se = rates["se"] if rates["kind"] == "fixed" else prm["se"]
            sp = rates["sp"] if rates["kind"] == "fixed" else prm["sp"]
            pi[ci, di] = ms.pi_rows(data["y"], p, se, sp)
            ll[ci, di] = ms.loglik_rows(data["y"], p, se, sp)
    return pi, ll


def fit_once(data, structure, priors, rates, settings):
    import pymc as pm
    model = model_of(data, structure, priors, rates)
    with model:
        idata = pm.sample(draws=settings["draws"], tune=settings["tune"], chains=settings["chains"],
                          target_accept=settings["target_accept"], random_seed=settings["seed"],
                          nuts_sampler="pymc", progressbar=False)
    saved = {k: posterior(idata, k) for k in SAVED}
    saved = {k: v for k, v in saved.items() if v is not None}
    worst, where = ms.max_rhat(saved)
    try:
        divergences = int(np.asarray(idata.sample_stats["diverging"].values).sum())
    except (KeyError, AttributeError):
        divergences = None
    converged = worst <= RHAT_MAX and divergences == 0
    return idata, saved, {"structure": structure, "rhat_max": round(worst, 4), "rhat_where": where,
                          "divergences": divergences, "converged": bool(converged)}


def rates_for(kind, cells, p, inputs, w):
    """-> (rates as the model takes them, cells left out for want of rates,
    a line saying where the rates came from). ~"""
    if kind == "simulated":
        decl = get_param(p, "rates")
        if not isinstance(decl, dict) or "se" not in decl or "sp" not in decl:
            raise ValueError("a simulated grid's fit declares its rates: {\"se\": .., \"sp\": ..}")

        def vec(v):
            return np.array([float(v[c]) if isinstance(v, dict) else float(v) for c in cells])
        se, sp = vec(decl["se"]), vec(decl["sp"])
        n = get_param(p, "rates_prior_n")
        if n is None:
            return {"kind": "fixed", "se": se, "sp": sp}, {}, "declared, fixed"
        n = float(n)
        return ({"kind": "beta", "a_se": se * n + 1, "b_se": (1 - se) * n + 1, "a_sp": sp * n + 1,
                 "b_sp": (1 - sp) * n + 1}, {}, f"declared, Beta priors with {n:g} pseudo-observations")
    if get_param(p, "rates") is not None:
        raise ValueError("a reading's error rates come from an evaluation receipt (scores), never typed in")
    register = get_param(p, "register")
    if register not in ("overt", "coded"):
        raise ValueError("declare the register whose error rates the fit carries: overt or coded (D-429)")
    path = get_input(inputs, "scores", required=False)
    if not path:
        raise ValueError("a reading's fit needs the evaluation receipt (scores) its error rates come from")
    found, left = ms.rates_from_scores(read_csv(path), cells, register, get_param(p, "rates_scope", "cell"),
                                       int(get_param(p, "min_positives", 5)))
    return found, left, f"{register} rates from {path}, scope {get_param(p, 'rates_scope', 'cell')}"


def beta_arrays(found, cells):
    return {"kind": "beta", "a_se": np.array([found[c][0] for c in cells], dtype=float),
            "b_se": np.array([found[c][1] for c in cells], dtype=float),
            "a_sp": np.array([found[c][2] for c in cells], dtype=float),
            "b_sp": np.array([found[c][3] for c in cells], dtype=float)}


def subset_rates(rates, all_cells, cells):
    idx = [all_cells.index(c) for c in cells]
    return {k: (v[idx] if isinstance(v, np.ndarray) else v) for k, v in rates.items()}


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        structure = get_param(p, "structure", "higher_order")
        if structure not in ms.STRUCTURES:
            primitive_failure("Unknown structure", f"structure must be one of {', '.join(ms.STRUCTURES)}")
        grid = read_csv(get_input(args["inputs"], "grid"))
        if not grid:
            primitive_failure("Empty input", "the grid holds no rows")
        kind = "simulated" if "meta_simulated" in grid[0] else "reading"
        if kind == "reading":
            path = get_input(args["inputs"], "comments", required=False)
            if not path:
                primitive_failure("No sections", "a reading's fit needs its masked comments, for each row's "
                                                 "section, weight and event flags")
            try:
                grid = ms.join_comments(grid, read_csv(path))
            except ValueError as e:
                primitive_failure("Join refused", str(e))
            if "weight" not in grid[0]:
                w.warn("the masked comments carry no weight: shares downstream will be unweighted")
        all_cells = ms.cell_columns(grid[0])
        try:
            raw, rate_left, rates_line = rates_for(kind, all_cells, p, args["inputs"], w)
        except ValueError as e:
            primitive_failure("Error rates refused", str(e))
        rates_all = beta_arrays(raw, [c for c in all_cells if c in raw]) if kind == "reading" else raw
        rate_cells = [c for c in all_cells if c in raw] if kind == "reading" else all_cells
        priors = {**PRIORS, **(get_param(p, "priors", {}) or {})}
        settings = {"draws": int(get_param(p, "draws", 2000)), "tune": int(get_param(p, "tune", 2000)),
                    "chains": int(get_param(p, "chains", 4)), "target_accept": float(get_param(p, "target_accept", 0.95)),
                    "seed": int(get_param(p, "seed", 7))}
        if settings["chains"] < 4:
            w.warn(f"{settings['chains']} chain(s): the plan of record samples 4, and R-hat is weaker with fewer")
        event = get_param(p, "event")
        attempts = []
        asked = structure
        fallback = get_param(p, "fallback", "general")
        while True:
            try:
                data = prepare(grid, structure, int(get_param(p, "min_fires", 3)), event, rate_left)
            except ValueError as e:
                primitive_failure("Nothing to fit", str(e))
            if not data["cells"]:
                primitive_failure("Nothing to fit", f"no cell is left to fit: {data['left']}")
            if structure != "general" and not data["factors"]:
                primitive_failure("No structure factor", "no structure has three cells that fire; fit the general "
                                                         "factor alone (structure: general), the plan's fallback")
            rates = subset_rates(rates_all, rate_cells, data["cells"])
            idata, saved, diag = fit_once(data, structure, priors, rates, settings)
            attempts.append(diag)
            if diag["converged"] or structure == "general" or fallback != "general":
                break
            w.warn(f"{structure} did not converge (R-hat {diag['rhat_max']} at {diag['rhat_where']}, "
                   f"{diag['divergences']} divergence(s)); fitting the general factor alone (D-426)")
            structure = "general"
        if not attempts[-1]["converged"]:
            w.critical("the fit did not converge; the ladder's next rung is the descriptive profiles "
                       "(profile_sections without draws)")
        pi, ll = derived(idata, data, structure, rates)
        arrays = {**saved, "pi": pi, "loglik": ll,
                  "comment_row": np.array(data["comment_row"]),
                  "section_of": np.array([data["sections"][i] for i in data["sec_idx"]]),
                  "weight": data["weight"], "sections": np.array(data["sections"]),
                  "cells": np.array(data["cells"]), "factors": np.array(data["factors"], dtype=str)}
        if rates["kind"] == "fixed":
            arrays["se_fixed"], arrays["sp_fixed"] = rates["se"], rates["sp"]
        try:
            import pymc
            version = pymc.__version__
        except ImportError:
            version = ""
        meta = {"asked_structure": asked, "fitted_structure": structure, "fallback_used": structure != asked,
                "attempts": attempts, "converged": attempts[-1]["converged"], "kind": kind,
                "cells": data["cells"], "factors": data["factors"], "left_out": data["left"],
                "n_comments": int(data["y"].shape[0]), "n_unreadable_left_out": data["n_unreadable"],
                "n_undated_left_out": data["n_undated"], "n_sections": len(data["sections"]),
                "event": event, "rates": rates_line, "priors": priors, "settings": settings,
                "pymc": version, "interval": ms.INTERVAL_NOTE}
        ms.save_draws(args["output"], arrays, meta)
        if data["left"]:
            w.info(f"{len(data['left'])} cell(s) left out of the fit, each with its reason in left_out")
        primitive_success({"output_path": args["output"], "semantic_type": "posterior_draws",
                           "data_category": "tabular", **{k: v for k, v in meta.items() if k != "priors"},
                           "priors": priors}, warnings=w)


if __name__ == "__main__":
    main()
