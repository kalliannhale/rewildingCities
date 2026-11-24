"""
tests/test_blindness.py

Holds and seals (D-417). A blind sheet's comments are held before any model
reads them; annotate_comments refuses a held comment, even inside another
sample, even as identical text; only a fully coded sheet can be sealed; and
only a sheet whose exact hash matches a seal is scored as a blind reference.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

from canopy.orchestrator.references import load_crosswalk
from canopy.tools import discourse_holds as tool
from soil._shared import blind_holds
from soil._shared.coding_sheet import COMMENTS, text_check
from soil.transform.write_coding_sheet import build_workbook

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
SEEDS = {"axes": "discourse_judgment_axes", "structures": "kyriarchy_structures",
         "moves": "discourse_power_moves", "output_schema": "discourse_output_schema"}
ROWS = [{"comment_row": "r1", "text": "She lied about everything.", "is_reply": "0", "parent_row": ""},
        {"comment_row": "r2", "text": "lol", "is_reply": "0", "parent_row": ""}]


@pytest.fixture()
def place(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    modules = {k: load_crosswalk(v, CW) for k, v in SEEDS.items()}
    wb, _ = build_workbook(ROWS, modules, coder="Kalli A. Hale", blind=True)
    sheet = tmp_path / "blind.xlsx"
    wb.save(sheet)
    return tmp_path, sheet, tmp_path / "holds.yml"


def code_all(sheet):
    wb = load_workbook(sheet)
    ws = wb[COMMENTS]
    col = [c.column_letter for c in ws[1] if c.value == "status"][0]
    for r in range(2, ws.max_row + 1):
        ws[f"{col}{r}"] = "coded"
    wb.save(sheet)


def annotate(tmp_path, holds, texts):
    prompts = {"system": "s", "vocab": {"structures": [], "moves": [], "stereotypes": [], "record_parties": []},
               "token_map": {}, "condition": {}, "system_hash": "x", "module_hashes": {}, "reporter": "PERSON_A",
               "prompts": [{"comment_row": f"q{i}", "user": "u", "shown": t, "text_check": text_check(t)}
                           for i, t in enumerate(texts)]}
    (tmp_path / "p.json").write_text(json.dumps(prompts))
    replay = tmp_path / "replay.json"
    replay.write_text(json.dumps({f"q{i}": "{}" for i in range(len(texts))}))
    res = subprocess.run([sys.executable, str(ROOT / "soil/classify/annotate_comments.py"),
                          json.dumps({"prompts": str(tmp_path / "p.json"), "holds": str(holds)}),
                          str(tmp_path / "l.json"), json.dumps({"backend": "replay", "replay_file": str(replay)})],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    return json.loads(res.stdout)


def test_a_held_comment_is_never_read_even_in_another_sample_or_as_the_same_words(place):
    tmp_path, sheet, holds = place
    tool.hold(str(sheet), holds)
    assert annotate(tmp_path, holds, ["something else", "lol"])["status"] == "failure"
    assert annotate(tmp_path, holds, ["something else"])["status"] == "success"


def test_a_sheet_with_an_uncoded_comment_cannot_be_sealed(place):
    tmp_path, sheet, holds = place
    tool.hold(str(sheet), holds)
    with pytest.raises(SystemExit, match="not coded"):
        tool.seal(str(sheet), holds)


def test_sealing_releases_the_comments_and_names_the_one_accepted_file(place):
    tmp_path, sheet, holds = place
    tool.hold(str(sheet), holds)
    code_all(sheet)
    tool.seal(str(sheet), holds)
    doc = blind_holds.load(holds)
    assert not blind_holds.held_checks(doc)
    assert annotate(tmp_path, holds, ["lol"])["status"] == "success"
    assert len(blind_holds.sealed_hashes(doc)) == 1


def test_a_sheet_that_was_never_held_cannot_be_sealed(place):
    tmp_path, sheet, holds = place
    code_all(sheet)
    with pytest.raises(SystemExit, match="no hold"):
        tool.seal(str(sheet), holds)


def test_the_holds_file_holds_no_text(place):
    tmp_path, sheet, holds = place
    tool.hold(str(sheet), holds)
    text = holds.read_text()
    assert "lied" not in text and "lol" not in text


def _evaluate(tmp_path, ref_row, holds):
    import csv
    for name, extra in (("pred", {}), ("ref", ref_row)):
        with open(tmp_path / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            row = {"comment_row": "r1", "register": "", "x": "1", **extra}
            wr = csv.DictWriter(fh, fieldnames=list(row))
            wr.writeheader()
            wr.writerow(row)
    inputs = {"predicted": str(tmp_path / "pred.csv"), "reference": str(tmp_path / "ref.csv")}
    if holds:
        inputs["holds"] = str(holds)
    res = subprocess.run([sys.executable, str(ROOT / "roots/metrics/evaluate_llm_reader.py"), json.dumps(inputs),
                          str(tmp_path / "s.csv"), json.dumps({"bootstrap": 0})],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    return json.loads(res.stdout)


def test_a_blind_reference_is_scored_only_when_its_exact_sheet_was_sealed(place):
    tmp_path, sheet, holds = place
    tool.hold(str(sheet), holds)
    code_all(sheet)
    tool.seal(str(sheet), holds)
    (sealed,) = blind_holds.sealed_hashes(blind_holds.load(holds))
    blind = {"meta_reader_kind": "human", "meta_reader_blind": "True"}
    assert _evaluate(tmp_path, {**blind, "meta_reader_sheet_hash": sealed}, holds)["status"] == "success"
    assert _evaluate(tmp_path, {**blind, "meta_reader_sheet_hash": "edited0after"}, holds)["status"] == "failure"
    assert _evaluate(tmp_path, {**blind, "meta_reader_sheet_hash": sealed}, None)["status"] == "failure"
