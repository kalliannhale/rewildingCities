"""
tests/test_discourse_model.py

Discourse group 5: the model (D-426 to D-431). These hold what keeps the
model honest before it ever meets the corpus:

  ~ the diagnostics and the leave-one-out are the textbook ones: PSIS-LOO
    matches exact leave-one-out where it is known, R-hat flags chains
    that disagree
  ~ only cells are fit: no balance, pattern or outcome enters the
    likelihood (sprint 05), and the three-cell rule picks the factors
  ~ pi reads the labels through the error rates, and the error rates are
    read back from an evaluation receipt, never typed in for a reading
  ~ a simulation declares its reader; a recovery and a comparison are
    judged by numbers declared before the run
  ~ profiles are weighted, small sections are counts only, the balances
    point the way theta does, and the event's own day is in no contrast
  ~ a share's interval carries each comment's own outcome (D-432): with
    pi known exactly, it covers the realized share about 95% of the time
  ~ a quantity that means something else in another structure is never
    scored, and a correlation over values that do not vary is blank
  ~ the numpy likelihood is the PyMC model's own (run where PyMC is
    installed)
Every primitive runs through the canopy/pr_io.py contract, offline.
"""
import csv
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from roots._shared import measurement as ms
from soil.transform.derive_judgments import derive, derive_directions, direction_names

ROOT = Path(__file__).resolve().parents[1]
STRUCTS = ["gender", "race", "carceral", "fame"]


def run(layer, path, inputs, out, params=None):
    res = subprocess.run([sys.executable, str(ROOT / layer / path), json.dumps(inputs), str(out),
                          json.dumps(params or {})], cwd=ROOT, capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": str(ROOT)})
    line = next((ln for ln in res.stdout.splitlines() if ln.strip().startswith("{")), "{}")
    return json.loads(line), res


def said(meta):
    return json.dumps({k: v for k, v in meta.items() if k != "status"})


def write_csv(path, rows):
    fields = []
    for r in rows:
        fields += [k for k in r if k not in fields]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(rows)
    return str(path)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def J(about, axis, direction, structures=()):
    return {"about": about, "axis": axis, "direction": direction, "structures": list(structures), "move": None,
            "stereotype": None, "requires_wrong": [], "evidence": "a span", "flags": []}


def labels_doc(per_row):
    """{comment_row: [judgments]} -> a comment_labels doc, one ok run each. ~"""
    return {"reporter": "PERSON_A", "reader": {"kind": "model"},
            "records": [{"comment_row": k, "run": 0, "status": "ok",
                         "labels": {"case_reference": 1, "counter_speech": 0, "not_discourse": 0, "judgments": js}}
                        for k, js in per_row.items()]}


def a_reading(tmp_path, per_row, comments):
    """labels -> (labels path, grid path, comments path), through the real rules. ~"""
    doc = labels_doc(per_row)
    rows, _ = derive(doc, STRUCTS)
    lp = tmp_path / "labels.json"
    lp.write_text(json.dumps(doc))
    return str(lp), write_csv(tmp_path / "grid.csv", rows), write_csv(tmp_path / "comments.csv", comments)


# -- diagnostics ---------------------------------------------------------------
def test_psis_loo_matches_exact_leave_one_out_where_it_is_known():
    rng = np.random.default_rng(3)
    n, tau, draws = 40, 2.0, 4000
    y = rng.normal(0.5, 1.0, n)

    def post(ys):
        v = 1 / (1 / tau ** 2 + len(ys))
        return v * ys.sum(), v
    m, v = post(y)
    mu = rng.normal(m, math.sqrt(v), draws)
    ll = -0.5 * np.log(2 * np.pi) - 0.5 * (y[None, :] - mu[:, None]) ** 2
    exact = 0.0
    for i in range(n):
        mi, vi = post(np.delete(y, i))
        exact += -0.5 * np.log(2 * np.pi * (1 + vi)) - 0.5 * (y[i] - mi) ** 2 / (1 + vi)
    res = ms.psis_loo(ll)
    assert abs(res["elpd_loo"] - exact) < 0.1
    assert 0.5 < res["p_loo"] < 1.5
    assert (res["k"] < res["k_threshold"]).all()


def test_rhat_flags_chains_that_disagree():
    rng = np.random.default_rng(5)
    same = rng.normal(size=(4, 1000))
    assert ms.rhat(same) < 1.01
    apart = same + np.array([0.0, 0.0, 0.0, 1.0])[:, None]
    assert ms.rhat(apart) > 1.01
    worst, where = ms.max_rhat({"ok": same[:, :, None], "bad": apart[:, :, None]})
    assert where == "bad" and worst > 1.01


# -- what is fit ---------------------------------------------------------------
def test_only_cells_are_fit_never_a_balance_pattern_or_outcome(tmp_path):
    _, grid, _ = a_reading(tmp_path, {"r0001": [J("PERSON_A", "credibility", "discredited", ["gender"])]},
                           [{"comment_row": "r0001", "section_id": "v1"}])
    header = read_csv(grid)[0]
    cells = ms.cell_columns(header)
    assert cells and all(c.split("__")[0] in ms.AXES for c in cells)
    assert not [c for c in cells if c.startswith(("pattern_", "outcome_", "darvo_", "record__", "n_", "p_", "meta_"))]
    assert not [c for c in header if c.startswith("balance")]
    assert len(cells) == 4 * (len(STRUCTS) + 1)


def test_a_structure_gets_a_factor_only_with_three_cells_that_fire():
    cells = [f"{a}__gender" for a in ms.AXES] + ["credibility__race", "concern__race"]
    y = np.ones((10, len(cells)), dtype=int)
    y[:, 3] = 0
    kept, factors, left = ms.select(cells, y, 3, "higher_order")
    assert factors == ["gender"]
    assert "power__gender" in left and "fires 0" in left["power__gender"]
    assert "credibility__race" in left and "reported as a profile" in left["credibility__race"]
    assert kept == ["credibility__gender", "concern__gender", "punishment__gender"]
    kept, factors, _ = ms.select(cells, y, 3, "general")
    assert factors == [] and len(kept) == 5


# -- pi and the error rates ----------------------------------------------------
def test_pi_reads_the_labels_through_the_error_rates():
    y = np.array([[1, 0], [0, 0]])
    p = np.full((2, 2), 0.2)
    perfect = ms.pi_rows(y, p, np.ones(2), np.ones(2))
    assert perfect[0] == pytest.approx(1.0) and perfect[1] == pytest.approx(0.0, abs=1e-6)
    deaf = ms.pi_rows(y, p, np.full(2, 0.5), np.full(2, 0.99))
    assert 0 < deaf[1] < deaf[0] < 1
    assert deaf[1] > perfect[1]


def test_rates_are_read_back_from_the_receipt_and_untestable_cells_leave():
    rows = [{"indicator": "credibility__gender", "group": "register", "group_value": "coded", "metric": "recall",
             "value": "0.6", "ref_pos": "10", "pred_pos": "8", "n": "60"},
            {"indicator": "concern__gender", "group": "register", "group_value": "coded", "metric": "recall",
             "value": "0.5", "ref_pos": "2", "pred_pos": "1", "n": "60"},
            {"indicator": "credibility__gender", "group": "register", "group_value": "overt", "metric": "recall",
             "value": "0.9", "ref_pos": "10", "pred_pos": "9", "n": "60"}]
    found, left = ms.rates_from_scores(rows, ["credibility__gender", "concern__gender", "power__gender"], "coded")
    assert found["credibility__gender"] == (6 + 1, 4 + 1, 48 + 1, 2 + 1)
    assert "untestable" in left["concern__gender"] and "no coded rates" in left["power__gender"]
    pooled, _ = ms.rates_from_scores(rows, ["concern__gender"], "coded", scope="axis", min_pos=1)
    assert pooled["concern__gender"] == (1 + 1, 1 + 1, 58 + 1, 0 + 1)


def test_a_readings_fit_refuses_typed_in_rates_and_an_undeclared_register(tmp_path):
    _, grid, comments = a_reading(tmp_path, {"r0001": []}, [{"comment_row": "r0001", "section_id": "v1"}])
    meta, _ = run("roots", "statistics/fit_measurement_model.py", {"grid": grid, "comments": comments},
                  tmp_path / "d.npz", {"rates": {"se": 0.9, "sp": 0.99}})
    assert meta["status"] != "success" and "receipt" in said(meta)
    meta, _ = run("roots", "statistics/fit_measurement_model.py", {"grid": grid, "comments": comments},
                  tmp_path / "d.npz", {})
    assert meta["status"] != "success" and "register" in said(meta)


def test_a_fit_refuses_a_grid_its_comments_do_not_hold(tmp_path):
    _, grid, _ = a_reading(tmp_path, {"r0001": [], "r0002": []}, [{"comment_row": "r0001", "section_id": "v1"}])
    other = write_csv(tmp_path / "other.csv", [{"comment_row": "r0001", "section_id": "v1"}])
    meta, _ = run("roots", "statistics/fit_measurement_model.py", {"grid": grid, "comments": other},
                  tmp_path / "d.npz", {"register": "overt"})
    assert meta["status"] != "success" and "masking" in said(meta)


# -- simulation and recovery ---------------------------------------------------
def test_a_simulation_declares_its_reader_and_writes_its_truth(tmp_path):
    meta, _ = run("roots", "statistics/simulate_responses.py", {}, tmp_path / "sim.csv",
                  {"sections": 4, "comments_per_section": 20, "structures": {"gender": 4}})
    assert meta["status"] != "success" and "se" in said(meta)
    spec = {"sections": 4, "comments_per_section": 20, "structures": {"gender": 4, "race": 3},
            "se": 0.8, "sp": 0.97, "event": "verdict", "on_share": 0.1, "gamma": 0.5, "seed": 11}
    meta, res = run("roots", "statistics/simulate_responses.py", {}, tmp_path / "sim.csv", spec)
    assert meta["status"] == "success", res.stderr
    rows = read_csv(tmp_path / "sim.csv")
    truth = json.loads(Path(meta["truth_path"]).read_text())
    assert len(rows) == 80 and rows[0]["meta_simulated"] == "1"
    assert truth["cells"] == ms.cell_columns(rows[0]) and len(truth["theta_section"]) == 4
    assert {r["after_verdict"] for r in rows} <= {"0", "1", ""}
    again, _ = run("roots", "statistics/simulate_responses.py", {}, tmp_path / "sim2.csv", spec)
    assert read_csv(tmp_path / "sim2.csv") == rows


def planted(tmp_path, noise):
    """a truth and draws scattered around it, as a fit that worked would leave. ~"""
    rng = np.random.default_rng(2)
    sections = ["sec001", "sec002", "sec003", "sec004", "sec005"]
    theta = rng.normal(0, 0.6, 5)
    share = rng.uniform(0.1, 0.6, 5)
    truth = {"structure": "general", "sections": sections, "theta_section": theta.tolist(),
             "section_share": share.tolist(), "cells": ["credibility__gender"], "factors": [], "d": [2.0]}
    section_of = np.repeat(sections, 20)
    pi = np.stack([np.repeat(share, 20) + rng.normal(0, noise, 100) for _ in range(400)]).clip(0, 1)
    arrays = {"theta_section": (theta[None, :] + rng.normal(0, noise, (400, 5)))[None],
              "pi": pi[None].astype(np.float32), "loglik": np.zeros((1, 400, 100), dtype=np.float32),
              "d": (2.0 + rng.normal(0, noise, (400, 1)))[None], "comment_row": np.array([f"s{i}" for i in range(100)]),
              "section_of": section_of, "weight": np.ones(100), "sections": np.array(sections),
              "cells": np.array(["credibility__gender"]), "factors": np.array([], dtype=str)}
    tp = tmp_path / "truth.json"
    tp.write_text(json.dumps(truth))
    dp = tmp_path / "draws.npz"
    ms.save_draws(dp, arrays, {"kind": "simulated", "fitted_structure": "general", "converged": True,
                               "n_comments": 100})
    return str(dp), str(tp)


def test_a_recovery_is_judged_by_declared_numbers(tmp_path):
    dp, tp = planted(tmp_path, 0.05)
    meta, _ = run("roots", "metrics/score_recovery.py", {"draws": dp, "truth": tp}, tmp_path / "r.csv",
                  {"min_coverage": 0.8})
    assert meta["status"] != "success" and "min_correlation" in said(meta)
    meta, res = run("roots", "metrics/score_recovery.py", {"draws": dp, "truth": tp}, tmp_path / "r.csv",
                    {"min_coverage": 0.8, "min_correlation": 0.9})
    assert meta["status"] == "success", res.stderr
    assert meta["passed"] == {"theta_section": 1, "section_share": 1}
    rows = {(r["quantity"], r["metric"]): r for r in read_csv(tmp_path / "r.csv")}
    assert float(rows[("theta_section", "coverage")]["value"]) == 1.0
    assert rows[("d", "coverage")]["threshold"] == ""


def test_a_share_interval_carries_each_comments_own_outcome():
    rng = np.random.default_rng(9)
    hits_mean = hits_real = 0
    sections = 200
    for j in range(sections):
        p = rng.uniform(0.05, 0.6, 30)
        realized = float((rng.random(30) < p).mean())
        pi = np.tile(p, (400, 1))
        members = np.arange(30)
        lo, hi = ms.interval(ms.weighted_share_draws(pi, np.ones(30), members))
        hits_mean += lo <= realized <= hi
        lo, hi = ms.interval(ms.realized_share_draws(pi, np.ones(30), members, 7, f"s{j}"))
        hits_real += lo <= realized <= hi
    assert hits_mean / sections < 0.2
    assert 0.88 <= hits_real / sections <= 1.0
    a = ms.realized_share_draws(pi, np.ones(30), members, 7, "same")
    assert np.array_equal(a, ms.realized_share_draws(pi, np.ones(30), members, 7, "same"))


def test_what_means_something_else_is_never_scored(tmp_path):
    dp, tp = planted(tmp_path, 0.05)
    truth = json.loads(Path(tp).read_text())
    truth["structure"] = "higher_order"
    truth["g"], truth["factors"] = [0.7, 0.7, 0.7], ["gender", "race", "carceral"]
    Path(tp).write_text(json.dumps(truth))
    meta, res = run("roots", "metrics/score_recovery.py", {"draws": dp, "truth": tp}, tmp_path / "r.csv",
                    {"min_coverage": 0.8, "min_correlation": 0.9})
    assert meta["status"] == "success", res.stderr
    rows = {(r["quantity"], r["metric"]): r for r in read_csv(tmp_path / "r.csv")}
    assert ("d", "not_comparable") in rows and ("d", "coverage") not in rows
    assert ("theta_section", "coverage") in rows
    assert ms.r3(None) == "" and np.ptp(np.array(truth["g"])) < 1e-9


# -- comparison ----------------------------------------------------------------
def test_a_comparison_needs_a_margin_and_the_same_comments(tmp_path):
    rng = np.random.default_rng(4)

    def fit(path, shift, rows):
        ll = rng.normal(-1.0 - shift, 0.05, (2, 300, len(rows)))
        ms.save_draws(path, {"loglik": ll, "comment_row": np.array(rows), "cells": np.array(["credibility__gender"])},
                      {"fitted_structure": "x", "converged": True})
        return str(path)
    rows = [f"r{i}" for i in range(60)]
    a, b = fit(tmp_path / "a.npz", 0.3, rows), fit(tmp_path / "b.npz", 0.0, rows)
    meta, _ = run("roots", "statistics/compare_models.py", {"a": a, "b": b}, tmp_path / "c.csv")
    assert meta["status"] != "success" and "clear_margin_se" in said(meta)
    meta, res = run("roots", "statistics/compare_models.py", {"a": a, "b": b}, tmp_path / "c.csv",
                    {"clear_margin_se": 2})
    assert meta["status"] == "success", res.stderr
    assert meta["verdict"] == "b"
    other = fit(tmp_path / "o.npz", 0.0, rows[::-1])
    meta, _ = run("roots", "statistics/compare_models.py", {"a": a, "b": other}, tmp_path / "c.csv",
                  {"clear_margin_se": 2})
    assert meta["status"] != "success" and "order" in said(meta)


# -- profiles ------------------------------------------------------------------
def section_reading(tmp_path):
    """two sections of twelve; the second's inversions carry weight 3. ~"""
    per_row, comments = {}, []
    for i in range(24):
        k = f"r{i + 1:04d}"
        sec = "v1" if i < 12 else "v2"
        inverts = i % 3 == 0
        per_row[k] = [J("PERSON_A", "credibility", "discredited", ["gender", "race"])] if inverts else \
            [J("PERSON_A", "concern", "present")]
        comments.append({"comment_row": k, "section_id": sec, "weight": 3.0 if (sec == "v2" and inverts) else 1.0,
                         "window_index": i % 2, "era": "since_verdict" if i % 4 else "before_verdict",
                         "after_verdict": "" if i == 5 else (0 if i % 4 == 0 else 1)})
    return a_reading(tmp_path, per_row, comments)


def test_section_shares_are_weighted_and_small_sections_are_counts_only(tmp_path):
    labels, grid, comments = section_reading(tmp_path)
    meta, res = run("roots", "metrics/profile_sections.py", {"grid": grid, "comments": comments},
                    tmp_path / "p.csv", {"bootstrap": 200})
    assert meta["status"] == "success", res.stderr
    rows = {(r["section_id"], r["quantity"]): r for r in read_csv(tmp_path / "p.csv")}
    assert float(rows[("v1", "share__any_reversal")]["value"]) == pytest.approx(4 / 12, abs=1e-3)
    assert float(rows[("v2", "share__any_reversal")]["value"]) == pytest.approx(12 / 20, abs=1e-3)
    assert float(rows[("v1", "joint__gender__race")]["value"]) == pytest.approx(4 / 12, abs=1e-3)
    meta, _ = run("roots", "metrics/profile_sections.py", {"grid": grid, "comments": comments},
                  tmp_path / "p.csv", {"bootstrap": 0, "min_comments": 13})
    rows = read_csv(tmp_path / "p.csv")
    assert {r["quantity"] for r in rows if r["section_id"] == "v1"} == {"n_comments"}
    meta, _ = run("roots", "metrics/profile_sections.py", {"grid": grid, "comments": comments},
                  tmp_path / "p.csv", {"min_comments": 2})
    assert meta["status"] != "success" and "below 5" in said(meta)


def test_the_balances_point_the_way_theta_does(tmp_path):
    labels, grid, comments = section_reading(tmp_path)
    meta, res = run("roots", "metrics/profile_sections.py", {"grid": grid, "comments": comments, "labels": labels},
                    tmp_path / "p.csv", {"bootstrap": 0})
    assert meta["status"] == "success", res.stderr
    rows = {(r["section_id"], r["quantity"]): r for r in read_csv(tmp_path / "p.csv")}
    assert float(rows[("v1", "balance__credibility")]["value"]) == pytest.approx(4 / 12, abs=1e-3)
    assert float(rows[("v1", "balance__concern")]["value"]) == pytest.approx(-8 / 12, abs=1e-3)
    assert ("v1", "theta") not in rows
    d, _ = derive_directions(labels_doc({"r1": [J("PERSON_B", "power", "victim")]}))
    assert d["r1"]["reported__power__victim"] == 1 and sum(d["r1"].values()) == 1
    assert len(direction_names()) == 2 * (2 + 2 + 2 + 4) + 2


def test_a_simulated_grid_is_never_profiled(tmp_path):
    run("roots", "statistics/simulate_responses.py", {}, tmp_path / "sim.csv",
        {"sections": 2, "comments_per_section": 10, "structures": {"gender": 3}, "se": 0.8, "sp": 0.97})
    sim = str(tmp_path / "sim.csv")
    meta, _ = run("roots", "metrics/profile_sections.py", {"grid": sim, "comments": sim}, tmp_path / "p.csv")
    assert meta["status"] != "success" and "simulat" in said(meta)


def test_before_and_after_leave_the_event_day_out(tmp_path):
    labels, grid, comments = section_reading(tmp_path)
    meta, res = run("roots", "metrics/profile_time.py", {"grid": grid, "comments": comments}, tmp_path / "t.csv",
                    {"bootstrap": 0, "min_comments": 5})
    assert meta["status"] == "success", res.stderr
    rows = read_csv(tmp_path / "t.csv")
    (c,) = [r for r in rows if r["quantity"] == "after_minus_before__any_reversal"]
    assert "1 comment(s) on the day left out" in c["note"] and int(c["n"]) == 23
    assert {r["bucket"] for r in rows if r["by"] == "window_index" and r["quantity"] == "n_comments"} == {"0", "1"}


# -- the fit itself, where PyMC is installed -----------------------------------
def test_the_numpy_likelihood_is_the_pymc_models_own(tmp_path):
    pm = pytest.importorskip("pymc")
    sys.path.insert(0, str(ROOT / "roots" / "statistics"))
    import fit_measurement_model as fm
    rows, truth = ms.simulate({"sections": 4, "comments_per_section": 15, "structures": {"gender": 4, "race": 4},
                               "se": 0.85, "sp": 0.97, "d": 1.0, "event": "verdict", "on_share": 0.1, "gamma": 0.4},
                              np.random.default_rng(1))
    data = fm.prepare(rows, "higher_order", 1, "verdict", {})
    rates = {"kind": "fixed", "se": np.full(len(data["cells"]), 0.85), "sp": np.full(len(data["cells"]), 0.97)}
    model = fm.model_of(data, "higher_order", fm.PRIORS, rates)
    with model:
        idata = pm.sample(draws=30, tune=30, chains=2, random_seed=3, nuts_sampler="pymc", progressbar=False)
        out = pm.compute_log_likelihood(idata, model=model)
    group = out if out is not None and "log_likelihood" in getattr(out, "children", {}) else idata
    theirs = np.asarray(group["log_likelihood"]["y"].values).sum(axis=-1)
    _, ours = fm.derived(idata, data, "higher_order", rates)
    assert theirs.shape == ours.shape
    assert np.allclose(theirs, ours, atol=1e-3)


def test_a_small_simulation_is_fit_through_the_contract(tmp_path):
    pytest.importorskip("pymc")
    spec = {"sections": 6, "comments_per_section": 25, "structures": {"gender": 4}, "se": 0.85, "sp": 0.97,
            "d": 1.0, "structure": "general", "seed": 5}
    meta, res = run("roots", "statistics/simulate_responses.py", {}, tmp_path / "sim.csv", spec)
    assert meta["status"] == "success", res.stderr
    meta, res = run("roots", "statistics/fit_measurement_model.py", {"grid": str(tmp_path / "sim.csv")},
                    tmp_path / "d.npz", {"structure": "general", "rates": {"se": 0.85, "sp": 0.97},
                                         "draws": 200, "tune": 300, "chains": 4, "min_fires": 1})
    assert meta["status"] == "success", res.stdout + res.stderr
    arrays, saved = ms.load_draws(tmp_path / "d.npz")
    assert arrays["pi"].shape == (4, 200, 150) and float(arrays["pi"].min()) >= 0 and float(arrays["pi"].max()) <= 1
    assert saved["fitted_structure"] == "general" and saved["kind"] == "simulated"
    meta, res = run("roots", "metrics/score_recovery.py", {"draws": str(tmp_path / "d.npz"),
                                                           "truth": str(tmp_path / "sim_truth.json")},
                    tmp_path / "r.csv", {"min_coverage": 0.5, "min_correlation": 0.0})
    assert meta["status"] == "success", res.stderr
