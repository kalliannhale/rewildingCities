"""
tests/test_agreement.py

The reader's statistics (D-416, D-418). One module computes every number,
so these hold the things that keep the numbers honest: the formulas match
hand-computed tables; blanks are left out and too few positives make an
indicator untestable, never failed; every atomized primitive gives exactly
the number the full report gives, interval included; a pair resamples
whole; a comparison resamples both readings with the same clusters; and
the power table narrows as n grows.
"""

import csv
import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

from roots._shared import agreement as ag

ROOT = Path(__file__).resolve().parents[1]
INDICATORS = ("x", "y")


def grid(n=40, seed=1, flip=0.15, pairs=True):
    rng = random.Random(seed)
    ref, pred = [], []
    for i in range(n):
        row = {"comment_row": f"c{i:02d}", "pair_id": f"{i // 2:02d}" if pairs else "",
               "register": "coded" if i % 3 == 0 else "overt"}
        r = {k: int(rng.random() < 0.35) for k in INDICATORS}
        p = {k: (1 - v if rng.random() < flip else v) for k, v in r.items()}
        ref.append({**row, **{k: str(v) for k, v in r.items()}, "conspiracy_burden": str(rng.randrange(3)),
                    "meta_aae": "yes" if i % 4 == 0 else "no", "n_ok": "1"})
        pred.append({**row, **{k: str(v) for k, v in p.items()}, "conspiracy_burden": str(rng.randrange(3)),
                     "n_ok": "1", "n_spans_not_found": "0"})
    return pred, ref


def test_kappa_matches_a_hand_computed_table():
    t = ag.table([(1, 1)] * 20 + [(1, 0)] * 5 + [(0, 1)] * 10 + [(0, 0)] * 15)
    assert ag.binary_metric("cohen_kappa", t) == pytest.approx(0.4)
    assert ag.binary_metric("bp_kappa", t) == pytest.approx(0.4)
    assert ag.binary_metric("precision", t) == pytest.approx(0.8)
    assert ag.binary_metric("recall", t) == pytest.approx(20 / 30)


def test_a_rare_indicator_shows_why_both_kappas_are_reported():
    t = ag.table([(0, 0)] * 95 + [(1, 0)] * 3 + [(0, 1)] * 2)
    assert ag.binary_metric("cohen_kappa", t) < 0 < ag.binary_metric("bp_kappa", t)


def test_too_few_positives_is_untestable_and_blanks_are_left_out():
    pred = [{"comment_row": f"c{i}", "x": str(int(i < 2)), "register": ""} for i in range(10)]
    ref = [{"comment_row": f"c{i}", "x": str(int(i < 2)) if i != 9 else "", "register": ""} for i in range(10)]
    (row,) = [r for r in ag.evaluate(pred, ref, metrics=("cohen_kappa",), n_boot=0, min_pos=5)
              if r["indicator"] == "x"]
    assert row["n"] == 9 and row["ref_pos"] == 2 and row["testable"] == 0


def test_notes_about_a_comment_are_never_scored():
    pred, ref = grid()
    names = {r["indicator"] for r in ag.evaluate(pred, ref, n_boot=0)}
    assert names == set(INDICATORS) | {"conspiracy_burden"}


def test_a_group_can_be_any_note_on_the_reference():
    pred, ref = grid()
    rows = ag.evaluate(pred, ref, metrics=("cohen_kappa",), groups=("register", "meta_aae"), n_boot=0)
    assert {(r["group"], r["group_value"]) for r in rows} == {
        ("all", "all"), ("register", "coded"), ("register", "overt"), ("meta_aae", "no"), ("meta_aae", "yes")}


def test_the_same_seed_gives_the_same_interval_and_the_plan_is_per_cell():
    pred, ref = grid()
    a = ag.evaluate(pred, ref, metrics=("cohen_kappa",), n_boot=300, seed=3)
    b = ag.evaluate(pred, ref, metrics=("cohen_kappa",), n_boot=300, seed=3)
    assert a == b
    both = ag.evaluate(pred, ref, metrics=("cohen_kappa", "recall"), n_boot=300, seed=3)
    assert [r for r in both if r["metric"] == "cohen_kappa"] == a, "asking for more metrics moves no interval"


def test_a_pair_resamples_whole():
    order, members = ag._clustered(sorted(ag.by_row(grid()[1])), ag.by_row(grid()[1]), "auto")
    assert len(order) == 20 and all(len(m) == 2 for m in members.values())


def _write(path, rows):
    fields = []
    for r in rows:
        fields += [k for k in r if k not in fields]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, restval="")
        wr.writeheader()
        wr.writerows(rows)


def _run(rel, inputs, out, params):
    res = subprocess.run([sys.executable, str(ROOT / "roots" / rel), json.dumps(inputs), str(out), json.dumps(params)],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    meta = json.loads(res.stdout)
    assert meta["status"] == "success", (meta, res.stderr[-500:])
    return ag.read_grid(out)


@pytest.fixture(scope="module")
def grids(tmp_path_factory):
    d = tmp_path_factory.mktemp("grids")
    pred, ref = grid()
    _write(d / "pred.csv", pred)
    _write(d / "ref.csv", ref)
    return d, {"predicted": str(d / "pred.csv"), "reference": str(d / "ref.csv")}


@pytest.mark.parametrize("rel, metrics, params", [
    ("statistics/cohen_kappa.py", ("cohen_kappa",), {}),
    ("statistics/brennan_prediger_kappa.py", ("bp_kappa",), {}),
    ("statistics/classification_metrics.py", ("precision", "recall", "f1", "percent_agreement"), {}),
    ("statistics/count_agreement.py", ("exact", "mean_abs_diff"), {}),
    ("statistics/bootstrap_interval.py", ("cohen_kappa",), {"metric": "cohen_kappa", "bootstrap": 200}),
    ("statistics/bootstrap_interval.py", ("recall",), {"metric": "recall", "bootstrap": 200}),
])
def test_every_part_gives_exactly_the_full_reports_number(grids, rel, metrics, params):
    d, inputs = grids
    full = _run("metrics/evaluate_llm_reader.py", inputs, d / "full.csv", {"bootstrap": 200})
    part = _run(rel, inputs, d / "part.csv", params)
    key = lambda r: (r["indicator"], r["group"], r["group_value"], r["metric"])
    whole = {key(r): r for r in full}
    with_interval = "bootstrap" in params
    assert part and {r["metric"] for r in part} == set(metrics)
    for r in part:
        w = whole[key(r)]
        assert (r["value"], r["n"], r["ref_pos"], r["testable"]) == (w["value"], w["n"], w["ref_pos"], w["testable"])
        if with_interval:
            assert (r["lo"], r["hi"]) == (w["lo"], w["hi"])
        else:
            assert r["lo"] == r["hi"] == ""


def test_the_full_report_says_what_the_reference_is_and_how_the_reading_went(grids):
    d, inputs = grids
    full = _run("metrics/evaluate_llm_reader.py", inputs, d / "full.csv", {"bootstrap": 0})
    assert full[0]["indicator"] == "(reference)"
    assert {r["metric"] for r in full if r["indicator"] == "(reading)"} >= {"n_comments", "n_unreadable",
                                                                            "n_spans_not_found"}


def test_soft_labels_are_scored_and_a_perfect_reader_scores_zero():
    pred, ref = grid(flip=0)
    for r in pred:
        r["p_x"] = r["x"]
    (row,) = [r for r in ag.soft_evaluate(pred, ref, groups=(), n_boot=0) if r["metric"] == "brier"]
    assert row["value"] == 0


def test_a_comparison_draws_the_same_clusters_for_both_readings():
    pred, ref = grid()
    rows = ag.compare(pred, pred, ref, metrics=("cohen_kappa",), groups=(), n_boot=200)
    assert all(r["value"] == 0 and r["lo"] == 0 and r["hi"] == 0 for r in rows), \
        "a reading compared with itself differs by exactly zero in every resample"


def test_a_comparison_without_a_reference_is_agreement_and_shift():
    a, _ = grid(seed=1)
    b, _ = grid(seed=1, flip=0.3)
    rows = ag.compare(a, b, None, groups=(), n_boot=0)
    assert {r["metric"] for r in rows} == set(ag.SYMMETRIC_METRICS) | {"prevalence_shift"}


def test_the_power_table_narrows_as_n_grows():
    rng = random.Random(1)
    w50 = ag.simulate_kappa_width(50, 0.2, 0.6, 300, rng)
    w400 = ag.simulate_kappa_width(400, 0.2, 0.6, 300, rng)
    assert w400 < w50
    (row,) = ag.power_table([0.2], [0.6], [0.3], [50, 100, 200, 400, 800], sims=200)
    assert row["n_needed"] in (100, 200, 400, 800) and row["expected_positives"] == row["n_needed"] * 0.2


def test_the_power_primitive_reads_nothing_and_writes_its_table(tmp_path):
    res = subprocess.run([sys.executable, str(ROOT / "roots/statistics/kappa_power.py"), "{}", str(tmp_path / "p.csv"),
                          json.dumps({"prevalences": [0.1], "kappas": [0.6], "widths": [0.4], "n_grid": [50, 200],
                                      "sims": 100})],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    assert json.loads(res.stdout)["status"] == "success"
    assert list(ag.read_grid(tmp_path / "p.csv")[0]) == ag.POWER_ROW
