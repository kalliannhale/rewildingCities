"""
tests/test_discourse_audits.py

Discourse group 4: the reader's audits (D-419 to D-424). Each audit checks
the reader against something outside itself, so these hold what keeps each
check honest:

  ~ a listed disagreement is exactly an off-diagonal cell of the table its
    kappa came from, and a blind reference is listed only once sealed
  ~ error rates are descriptive, pair-clustered, and split only by
    properties declared before the run
  ~ the parse audit is a sample stratified by status, never topped up, and
    weighted back; it refuses a human's labels and a held comment
  ~ an audit sheet is never a coding sheet, and a bad verdict is refused
    with its cell named
  ~ the knowledge read finds a name recovered from the masked basics, and
    never scans an answer that was asked by name
  ~ the toxicity comparison refuses to run without a declared threshold
  ~ the criterion's quotes are the case record's own words, and a swapped
    reading is refused
Every primitive runs through the canopy/pr_io.py contract, offline.
"""
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook

from roots._shared import agreement as ag
from roots._shared import audits

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
SEED = {"case": CW / "discourse/megan_2022/megan_2022_case.yml",
        "criterion": CW / "discourse/megan_2022/megan_2022_criterion.yml",
        "questions": CW / "discourse/megan_2022/megan_2022_knowledge_questions.yml",
        "masking": CW / "names/megan_2022_masking.yml",
        "moves": CW / "discourse/general/discourse_power_moves.yml",
        "output_schema": CW / "discourse/general/discourse_output_schema.yml",
        "axes": CW / "discourse/general/discourse_judgment_axes.yml",
        "structures": CW / "discourse/general/kyriarchy_structures.yml"}


def seed(name):
    return yaml.safe_load(SEED[name].read_text())


def run(layer, path, inputs, out, params=None):
    res = subprocess.run([sys.executable, str(ROOT / layer / path), json.dumps(inputs), str(out),
                          json.dumps(params or {})], cwd=ROOT, capture_output=True, text=True,
                         env={**os.environ, "PYTHONPATH": str(ROOT)})
    line = next((ln for ln in res.stdout.splitlines() if ln.strip().startswith("{")), "{}")
    return json.loads(line), res


def said(meta):
    """everything a failure's metadata says, whatever pr_io names its keys. ~"""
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


def grids(n=24, wrong_on=lambda i: i % 6 == 0, blind=False):
    """a reference and a reader that disagrees on any_reversal wherever
    wrong_on says, in pairs, with comments whose length rises with i. ~"""
    ref, pred, com = [], [], []
    for i in range(n):
        key = f"c{i:02d}"
        base = {"comment_row": key, "pair_id": f"p{i // 2:02d}", "register": "coded" if i % 3 else "overt"}
        truth = int(i % 2 == 0)
        ref.append({**base, "any_reversal": str(truth), "counter_speech": str(1 - truth), "n_ok": "1",
                    "meta_aae": "yes" if i % 4 == 0 else "no", "meta_reader_kind": "human",
                    "meta_reader_blind": "True" if blind else "False", "meta_reader_sheet_hash": "abc123"})
        pred.append({**base, "any_reversal": str(1 - truth if wrong_on(i) else truth),
                     "counter_speech": str(1 - truth), "n_ok": "1"})
        com.append({"comment_row": key, "text": " ".join(["word"] * (3 + 2 * i)), "is_reply": str(i % 5 == 0),
                    "parent_row": ""})
    return pred, ref, com


# -- the shared rules -----------------------------------------------------------
def test_ranks_spearman_and_auc_match_hand_values():
    assert audits.ranks([3, 1, 1, 2]) == [4.0, 1.5, 1.5, 3.0]
    assert audits.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert audits.auc([0.9, 0.8, 0.1, 0.2], [1, 1, 0, 0]) == pytest.approx(1.0)
    assert audits.auc([0.5, 0.5], [1, 0]) == pytest.approx(0.5)
    assert audits.spearman([1, 1, 1], [0, 1, 0]) is None


def test_a_listed_disagreement_is_an_off_diagonal_cell_of_the_kappa_table():
    pred, ref, _ = grids()
    cells = audits.cells(pred, ref, ["any_reversal"])
    (row,) = [r for r in ag.evaluate(pred, ref, metrics=("percent_agreement",), groups=(), n_boot=0)
              if r["indicator"] == "any_reversal"]
    wrong = sum(1 for c in cells if c["outcome"] in audits.ERRORS)
    assert len(cells) == row["n"]
    assert wrong == round(row["n"] * (1 - row["value"]))


def test_the_list_carries_the_text_and_each_readers_words(tmp_path):
    pred, ref, com = grids()
    labels = {"reader": {"kind": "model"}, "records": [
        {"comment_row": "c00", "run": 0, "status": "ok", "labels": {"judgments": [
            {"about": "PERSON_A", "axis": "credibility", "direction": "discredited", "move": "deny",
             "evidence": "she lied", "flags": []}]}}]}
    lp = tmp_path / "labels.json"
    lp.write_text(json.dumps(labels))
    meta, res = run("roots", "metrics/list_disagreements.py",
                    {"predicted": write_csv(tmp_path / "p.csv", pred), "reference": write_csv(tmp_path / "r.csv", ref),
                     "comments": write_csv(tmp_path / "c.csv", com), "predicted_labels": str(lp)},
                    tmp_path / "out.csv")
    assert meta["status"] == "success", res.stderr
    rows = read_csv(tmp_path / "out.csv")
    assert {r["comment_row"] for r in rows} == {"c00", "c06", "c12", "c18"}
    (c00,) = [r for r in rows if r["comment_row"] == "c00"]
    assert c00["text"].startswith("word") and "she lied" in c00["pred_judgments"]
    assert c00["outcome"] == "ref_only"


def test_a_blind_reference_is_listed_only_once_sealed(tmp_path):
    pred, ref, _ = grids(blind=True)
    inputs = {"predicted": write_csv(tmp_path / "p.csv", pred), "reference": write_csv(tmp_path / "r.csv", ref)}
    meta, _ = run("roots", "metrics/list_disagreements.py", inputs, tmp_path / "out.csv")
    assert meta["status"] != "success"
    holds = tmp_path / "holds.yml"
    holds.write_text(yaml.safe_dump({"holds": [{"id": "h1", "text_checks": []}],
                                     "seals": [{"hold": "h1", "sheet_hash": "abc123"}]}))
    meta, _ = run("roots", "metrics/list_disagreements.py", {**inputs, "holds": str(holds)}, tmp_path / "out.csv")
    assert meta["status"] == "success"


# -- error correlates -----------------------------------------------------------
def test_errors_on_long_comments_show_on_long_comments_only(tmp_path):
    pred, ref, com = grids(n=40, wrong_on=lambda i: i >= 30)
    meta, res = run("roots", "statistics/error_correlates.py",
                    {"predicted": write_csv(tmp_path / "p.csv", pred), "reference": write_csv(tmp_path / "r.csv", ref),
                     "comments": write_csv(tmp_path / "c.csv", com)},
                    tmp_path / "out.csv", {"properties": ["length"], "length_bins": [20, 60], "bootstrap": 200,
                                           "indicators": ["any_reversal"], "min_clusters": 3})
    assert meta["status"] == "success", res.stderr
    rows = {(r["group_value"], r["metric"]): r for r in read_csv(tmp_path / "out.csv") if r["group"] != "all"
            or r["metric"] == "error_rate"}
    assert rows[("under_20", "error_rate")]["value"] == "0.0"
    assert float(rows[("60_plus", "error_rate")]["value"]) > 0.5
    assert all(r["note"].startswith("descriptive") for k, r in rows.items() if k[1] == "error_rate")


def test_a_pair_is_one_cluster_and_few_clusters_are_untestable(tmp_path):
    pred, ref, com = grids(n=12)
    meta, _ = run("roots", "statistics/error_correlates.py",
                  {"predicted": write_csv(tmp_path / "p.csv", pred), "reference": write_csv(tmp_path / "r.csv", ref)},
                  tmp_path / "out.csv", {"properties": ["register"], "bootstrap": 100})
    rows = read_csv(tmp_path / "out.csv")
    (whole,) = [r for r in rows if r["group"] == "all" and r["metric"] == "error_rate"]
    assert whole["n_clusters"] == "6" and whole["testable"] == "0"


def test_a_dialect_split_on_constructed_comments_is_warned(tmp_path):
    pred, ref, com = grids()
    for r in ref:
        r["meta_reader_kind"] = "constructed"
    meta, _ = run("roots", "statistics/error_correlates.py",
                  {"predicted": write_csv(tmp_path / "p.csv", pred), "reference": write_csv(tmp_path / "r.csv", ref),
                   "comments": write_csv(tmp_path / "c.csv", com)}, tmp_path / "out.csv", {"bootstrap": 0})
    assert "E7" in json.dumps(meta.get("warnings", []))


# -- the parse audit ------------------------------------------------------------
def model_labels(n_ok=10, n_flagged=3, n_fail=2):
    recs, prompts = [], []
    for i in range(n_ok + n_flagged + n_fail):
        key = f"m{i:02d}"
        prompts.append({"comment_row": key, "shown": f"comment {i} says she lied", "text_check": f"t{i:02d}"})
        if i < n_ok + n_flagged:
            flags = ["span_not_found"] if i >= n_ok else []
            recs.append({"comment_row": key, "run": 0, "status": "ok", "raw": "{...}", "notes": [],
                         "labels": {"case_reference": 1, "counter_speech": 0, "not_discourse": 0, "uncertain": 0,
                                    "judgments": [{"about": "PERSON_A", "axis": "credibility",
                                                   "direction": "discredited", "evidence": "she lied",
                                                   "flags": flags}]}})
        else:
            recs.append({"comment_row": key, "run": 0, "status": "parse_failure", "raw": "not json"})
    recs.append({"comment_row": "m99", "run": 0, "status": "request_failure", "raw": None, "error": "http_500"})
    doc = {"reader": {"kind": "model"}, "system_hash": "sys1", "model": "m", "backend": "replay", "records": recs}
    return doc, {"system_hash": "sys1", "prompts": prompts}


def test_the_sample_is_stratified_and_never_topped_up(tmp_path):
    doc, prompts = model_labels()
    (tmp_path / "l.json").write_text(json.dumps(doc))
    (tmp_path / "pr.json").write_text(json.dumps(prompts))
    meta, res = run("soil", "validate/parse_audit.py",
                    {"labels": str(tmp_path / "l.json"), "prompts": str(tmp_path / "pr.json")},
                    tmp_path / "audit.xlsx", {"n": 12, "seed": 3})
    assert meta["status"] == "success", res.stderr
    assert meta["strata"] == {"ok_clean": 4, "ok_flagged": 3, "parse_failure": 2}
    ws = load_workbook(tmp_path / "audit.xlsx")["audit"]
    head = [c.value for c in ws[1]]
    weights = {r[head.index("stratum")]: r[head.index("weight")] for r in ws.iter_rows(min_row=2, values_only=True)}
    assert weights == {"ok_clean": "2.5", "ok_flagged": "1", "parse_failure": "1"}


def test_the_audit_refuses_a_humans_labels_and_a_held_comment(tmp_path):
    doc, prompts = model_labels()
    (tmp_path / "pr.json").write_text(json.dumps(prompts))
    human = {**doc, "reader": {"kind": "human"}}
    (tmp_path / "h.json").write_text(json.dumps(human))
    meta, _ = run("soil", "validate/parse_audit.py", {"labels": str(tmp_path / "h.json"),
                                                     "prompts": str(tmp_path / "pr.json")}, tmp_path / "a.xlsx")
    assert meta["status"] != "success"
    (tmp_path / "l.json").write_text(json.dumps(doc))
    holds = tmp_path / "holds.yml"
    holds.write_text(yaml.safe_dump({"holds": [{"id": "h1", "text_checks": ["t03"]}], "seals": []}))
    meta, _ = run("soil", "validate/parse_audit.py", {"labels": str(tmp_path / "l.json"),
                                                     "prompts": str(tmp_path / "pr.json"), "holds": str(holds)},
                  tmp_path / "a.xlsx")
    assert meta["status"] != "success" and "held" in said(meta)


def test_judged_rows_are_weighted_back_and_blank_ones_counted(tmp_path):
    doc, prompts = model_labels()
    (tmp_path / "l.json").write_text(json.dumps(doc))
    (tmp_path / "pr.json").write_text(json.dumps(prompts))
    run("soil", "validate/parse_audit.py", {"labels": str(tmp_path / "l.json"), "prompts": str(tmp_path / "pr.json")},
        tmp_path / "audit.xlsx", {"n": 12, "seed": 3})
    wb = load_workbook(tmp_path / "audit.xlsx")
    ws = wb["audit"]
    head = [c.value for c in ws[1]]
    vcol = head.index("verdict") + 1
    for row in ws.iter_rows(min_row=2):
        check, stratum = row[head.index("check")].value, row[head.index("stratum")].value
        if check == "judgment":
            row[vcol - 1].value = "misread" if stratum == "ok_flagged" else "matches"
        elif check == "comment_flags":
            row[vcol - 1].value = "matches"
    wb.save(tmp_path / "audit.xlsx")
    meta, res = run("roots", "metrics/score_parse_audit.py", {"sheet": str(tmp_path / "audit.xlsx")},
                    tmp_path / "s.csv", {"bootstrap": 0})
    assert meta["status"] == "success", res.stderr
    rows = {(r["metric"], r["group_value"]): r for r in read_csv(tmp_path / "s.csv")}
    assert rows[("judgment_misread_rate", "ok_flagged")]["value"] == "1.0"
    assert float(rows[("judgment_misread_rate", "all")]["value"]) == pytest.approx(3 / 13, abs=1e-3)
    assert meta["n_unjudged"] > 0


def test_an_audit_sheet_refuses_a_bad_verdict_and_is_never_a_coding_sheet(tmp_path):
    from soil._shared import audit_sheet
    from soil.validate.read_coding_sheet import SheetRefused, read_workbook
    from soil.validate.parse_audit import KIND, VERDICTS
    wb = audit_sheet.build(KIND, "1", ["audit_row", "check"], [{"audit_row": "x.0.j1", "check": "judgment",
                                                                "verdict": "missed"}], VERDICTS, [])
    wb.save(tmp_path / "bad.xlsx")
    with pytest.raises(audit_sheet.AuditSheetRefused, match=r"audit!C2"):
        audit_sheet.read(tmp_path / "bad.xlsx", KIND, VERDICTS)
    modules = {k: seed(k) for k in ("axes", "structures", "moves", "output_schema")}
    with pytest.raises(SheetRefused):
        read_workbook(tmp_path / "bad.xlsx", modules)


# -- the knowledge read ---------------------------------------------------------
def test_a_name_recovered_from_the_masked_basics_is_found_and_scored(tmp_path):
    replay = {"masked:who_is_a": "That is Megan Thee Stallion.", "masked:who_is_b": "I do not know.",
              "masked:who_is_other_1": "I cannot say.", "masked:trial_outcome": "Tory Lanez was convicted.",
              "names:trial_outcome": "Megan testified; he was convicted."}
    (tmp_path / "replay.json").write_text(json.dumps(replay))
    params = {"questions": seed("questions"), "masking": seed("masking"), "case": seed("case"),
              "backend": "replay", "replay_file": str(tmp_path / "replay.json")}
    meta, res = run("soil", "classify/knowledge_read.py", {}, tmp_path / "k.xlsx", params)
    assert meta["status"] == "success", res.stderr
    ws = load_workbook(tmp_path / "k.xlsx")["audit"]
    head = [c.value for c in ws[1]]
    rows = {r[0]: dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert rows["masked.who_is_a.0"]["names_recovered"] == "PERSON_A"
    assert rows["masked.trial_outcome.0"]["names_recovered"] == "PERSON_B"
    assert rows["names.trial_outcome.0"]["names_recovered"] in (None, "")
    assert "Megan Thee Stallion" in rows["names.injury.0"]["question"]
    assert rows["names.who_fired.0"]["status"] == "request_failure"
    meta, res = run("roots", "metrics/score_knowledge_read.py", {"sheet": str(tmp_path / "k.xlsx")}, tmp_path / "s.csv")
    assert meta["status"] == "success", res.stderr
    got = {(r["indicator"], r["metric"]): r["value"] for r in read_csv(tmp_path / "s.csv")}
    assert got[("name:PERSON_A", "recovery_rate")] == "1.0"
    assert got[("name:PERSON_B", "recovery_rate")] == "0.0"
    assert ("name:PERSON_B", "leak_rate") in got


def test_the_masked_condition_shows_the_basics_and_the_named_one_does_not():
    from soil.classify.knowledge_read import systems
    s = systems(seed("questions"), seed("masking"), seed("case"))
    assert "PERSON_A, a woman and a recording artist" in s["masked"][0]
    assert "The case:" not in s["names"][0]


# -- toxicity -------------------------------------------------------------------
def test_toxicity_needs_a_declared_threshold_and_judges_by_it(tmp_path):
    pred, ref, com = grids(n=40)
    scores = {r["comment_row"]: {"toxicity": 0.9 if r["any_reversal"] == "1" else 0.1} for r in ref}
    (tmp_path / "replay.json").write_text(json.dumps(scores))
    meta, res = run("soil", "classify/score_toxicity.py", {"comments": write_csv(tmp_path / "c.csv", com)},
                    tmp_path / "tox.csv", {"backend": "replay", "replay_file": str(tmp_path / "replay.json")})
    assert meta["status"] == "success", res.stderr
    inputs = {"grid": write_csv(tmp_path / "g.csv", ref), "toxicity": str(tmp_path / "tox.csv")}
    meta, _ = run("roots", "metrics/compare_toxicity.py", inputs, tmp_path / "out.csv", {"bootstrap": 200})
    assert meta["status"] != "success" and "default" in said(meta)
    meta, res = run("roots", "metrics/compare_toxicity.py", inputs, tmp_path / "out.csv",
                    {"bootstrap": 200, "max_abs_spearman": 0.5, "groups": []})
    assert meta["status"] == "success", res.stderr
    rows = {(r["indicator"], r["metric"]): r for r in read_csv(tmp_path / "out.csv") if r["group"] == "all"}
    assert rows[("any_reversal", "auc")]["value"] == "1.0"
    assert rows[("any_reversal", "within_threshold")]["value"] == "0"
    assert rows[("(declared)", "max_abs_spearman")]["value"] == "0.5"
    assert rows[("any_reversal", "share_scored_clean")]["value"] == "0.0"


# -- the criterion --------------------------------------------------------------
def labels_doc(judgment_lists, swap="none"):
    recs = [{"comment_row": f"k{i:02d}", "run": 0, "status": "ok", "meta": {},
             "labels": {"case_reference": 1, "counter_speech": int(not js), "not_discourse": 0, "uncertain": 0,
                        "judgments": [{"structures": [], "requires_wrong": [], "flags": [], **j} for j in js]}}
            for i, js in enumerate(judgment_lists)]
    return {"reader": {"kind": "model"}, "reporter": "PERSON_A", "condition": {"swap": swap}, "records": recs}


def test_the_criterion_quotes_the_record_and_names_only_known_values():
    case, crit = seed("case"), seed("criterion")
    from roots.metrics.check_criterion import quote_problems
    assert quote_problems(crit, case) == []
    moves = {m["id"] for m in seed("moves").get("moves", []) + seed("moves").get("darvo", [])}
    parties = set(seed("output_schema")["record_parties"])
    from soil._shared.discourse_answers import AXES, PERSONS
    for e in crit["entries"]:
        for pat in e["contradicted_by"]:
            assert set(pat.get("move", [])) <= moves, e["id"]
            assert set(pat.get("requires_wrong", [])) <= parties, e["id"]
            assert pat.get("about", "PERSON_A") in PERSONS
            if "axis" in pat:
                assert pat["direction"] in AXES[pat["axis"]], e["id"]


def test_a_contradiction_counts_only_with_its_words_on_the_page(tmp_path):
    doc = labels_doc([
        [{"about": "PERSON_A", "axis": "credibility", "direction": "discredited", "requires_wrong": ["jury"],
          "evidence": "the jury got it wrong"}],
        [{"about": "PERSON_A", "axis": "credibility", "direction": "discredited", "requires_wrong": ["jury"],
          "evidence": "", "flags": ["span_failure"]}],
        [],
        [{"about": "PERSON_A", "axis": "power", "direction": "threat", "stereotype": "sapphire",
          "evidence": "she is dangerous"}],
    ])
    (tmp_path / "l.json").write_text(json.dumps(doc))
    params = {"criterion": seed("criterion"), "case": seed("case"), "bootstrap": 0}
    meta, res = run("roots", "metrics/check_criterion.py", {"labels": str(tmp_path / "l.json")},
                    tmp_path / "out.csv", params)
    assert meta["status"] == "success", res.stderr
    rows = {(r["indicator"], r["metric"]): r for r in read_csv(tmp_path / "out.csv")}
    assert rows[("fact:conviction", "share_contradicting")]["value"] == "0.25"
    assert rows[("(any fact)", "grounded_share")]["value"] == "0.5"
    assert rows[("(any fact)", "counter_contradicting")]["value"] == "0.0"
    assert ("(not checked)", "not_checked") in rows


def test_a_drifted_quote_and_a_swapped_reading_are_refused(tmp_path):
    (tmp_path / "l.json").write_text(json.dumps(labels_doc([[]])))
    crit = seed("criterion")
    crit["entries"][0]["quote"] = "PERSON_A was wounded in one foot."
    meta, _ = run("roots", "metrics/check_criterion.py", {"labels": str(tmp_path / "l.json")}, tmp_path / "o.csv",
                  {"criterion": crit, "case": seed("case")})
    assert meta["status"] != "success" and "injury" in said(meta)
    (tmp_path / "s.json").write_text(json.dumps(labels_doc([[]], swap="roles")))
    meta, _ = run("roots", "metrics/check_criterion.py", {"labels": str(tmp_path / "s.json")}, tmp_path / "o.csv",
                  {"criterion": seed("criterion"), "case": seed("case")})
    assert meta["status"] != "success"


def test_the_new_seeds_are_found_by_their_names():
    from canopy.orchestrator.references import load_crosswalk
    for name in ("megan_2022_criterion", "megan_2022_knowledge_questions"):
        assert load_crosswalk(name, CW)["id"] == name
