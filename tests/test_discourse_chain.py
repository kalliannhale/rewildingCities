"""
tests/test_discourse_chain.py

Codebook v2.0. The whole chain, offline: the unit-test experiment run end to
end with a replay reader that gives the known answers must agree perfectly
on every testable indicator, and a reader that fails some answers must leave
them out rather than count them. The condition files must be ordinary
experiments the orchestrator can read: their method is routed, their choices
are the method's, every reference reaches an earlier step, and each matches
the experiment schema.
"""

import csv
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import discourse_runner  # noqa: E402

PLOT = ROOT / "plots/internet/megan_2022"
CONDITIONS = PLOT / "experiments" / "conditions"
TESTS = PLOT / "unit_tests" / "discourse_unit_tests.xlsx"
SEEDS = {"axes": "discourse_judgment_axes", "structures": "kyriarchy_structures",
         "moves": "discourse_power_moves", "output_schema": "discourse_output_schema"}


def sheet_answers():
    from canopy.orchestrator.references import load_crosswalk
    from soil.validate.read_coding_sheet import read_workbook
    modules = {k: load_crosswalk(v, ROOT / "seeds" / "crosswalks") for k, v in SEEDS.items()}
    _, doc, _ = read_workbook(TESTS, modules)
    return {r["comment_row"]: r["labels"] for r in doc["records"]}


def known_answers(tmp_path, spoil=()):
    answers = {}
    for key, labels in sheet_answers().items():
        obj = {"comment_row": key, **{k: v for k, v in labels.items() if k != "judgments"},
               "judgments": [{k: v for k, v in j.items() if k != "flags"} for j in labels["judgments"]]}
        answers[key] = "not json" if key in spoil else json.dumps(obj)
    path = tmp_path / "replay.json"
    path.write_text(json.dumps(answers))
    return str(path)


def scores_of(outputs, cid):
    with open(outputs[(f"{cid}_scores", "scores")], newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_a_reader_giving_the_known_answers_agrees_perfectly(tmp_path):
    _, out = discourse_runner.run(CONDITIONS / "discourse_unit_tests_full.yml", tmp_path,
                                  {"backend": "replay", "replay_file": known_answers(tmp_path)})
    kappa = [r for r in scores_of(out, "full") if r["metric"] == "cohen_kappa"]
    rows = [r for r in kappa if r["testable"] == "1" and r["value"]]
    assert rows and all(r["value"] == "1.0" for r in rows)
    assert {r["group_value"] for r in kappa} == {"all", "coded", "overt"}


def test_an_unreadable_answer_is_left_out_not_counted(tmp_path):
    _, out = discourse_runner.run(CONDITIONS / "discourse_unit_tests_full.yml", tmp_path,
                                  {"backend": "replay", "replay_file": known_answers(tmp_path, spoil={"u01a", "u02b"})})
    (row,) = [r for r in scores_of(out, "full") if r["indicator"] == "any_reversal" and r["group"] == "all"
              and r["metric"] == "cohen_kappa"]
    assert row["n"] == "42" and row["value"] == "1.0"
    (unread,) = [r for r in scores_of(out, "full") if r["metric"] == "n_unreadable"]
    assert unread["value"] == "2"


def test_every_compounding_condition_builds_a_different_prompt(tmp_path):
    hashes = set()
    for k in range(1, 7):
        res, _ = discourse_runner.run(CONDITIONS / f"discourse_unit_tests_e2_l{k}.yml", tmp_path,
                                      {"backend": "replay", "replay_file": known_answers(tmp_path)})
        hashes.add(res[f"e2_l{k}_prompts"]["system_hash"])
    assert len(hashes) == 6


@pytest.fixture(scope="module")
def method():
    return yaml.safe_load((ROOT / "garden/methods/discourse/power_inversion_reading.yml").read_text())


@pytest.mark.parametrize("path", sorted(CONDITIONS.glob("*.yml")), ids=lambda p: p.stem)
def test_each_condition_is_an_ordinary_experiment(path, method):
    exp = yaml.safe_load(path.read_text())
    assert exp["method"]["ref"] == method["id"]
    assert set(exp["choices"]) <= set(method["choices"])
    seen = set()
    for step in exp["steps"]:
        refs = [v for v in json.dumps(step.get("inputs", {})).split('"') if v.startswith("$steps.")]
        assert all(r.split(".")[1] in seen for r in refs), (step["id"], refs)
        seen.add(step["id"])
    assert len(seen) == len(exp["steps"])


def test_the_conditions_match_the_experiment_schema():
    jsonschema = pytest.importorskip("jsonschema")
    schema = yaml.safe_load((ROOT / "seeds/schemas/experiment.schema.yml").read_text())
    for path in sorted(CONDITIONS.glob("*.yml")):
        jsonschema.validate(yaml.safe_load(path.read_text()), schema)


def test_the_method_matches_the_method_schema_and_is_routed():
    from canopy.orchestrator.parsing import load_method_data
    load_method_data(ROOT / "garden/methods/discourse/power_inversion_reading.yml", ROOT)
    index = yaml.safe_load((ROOT / "garden/methods/index.yml").read_text())
    routes = {m["id"]: m["path"] for m in index["methods"].get("discourse", [])}
    assert routes.get("power_inversion_reading") == "discourse/power_inversion_reading.yml"


def test_the_condition_files_are_what_the_tool_writes(tmp_path):
    from canopy.tools.discourse_conditions import main
    names = main(["--out", str(tmp_path)])
    for name in names:
        assert (tmp_path / name).read_text() == (CONDITIONS / name).read_text(), name
