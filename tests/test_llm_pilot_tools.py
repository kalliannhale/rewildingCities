"""
tests/test_llm_pilot_tools.py

Discourse Sprint 01. The pilot's tools: no table may repeat a column name
(CB-D15), v1.0 moved to seeds/codebooks/ byte-for-byte (its prompt hash is
the pilot's), and disagree finds the rows two runs differ on.
"""

import csv
import hashlib
import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "plots/internet/megan_2022/.data/pilot_small"

_spec = importlib.util.spec_from_file_location("llm_pilot", ROOT / "tests" / "llm_pilot.py")
lp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lp)


def test_a_repeated_column_name_is_refused():
    with pytest.raises(ValueError, match="uncertain"):
        lp.unique_columns(["comment_row", "uncertain", "advocate", "uncertain"])


def test_v1_0s_two_uncertain_flags_get_two_columns():
    cb = yaml.safe_load((ROOT / lp.CODEBOOK_V1_0).read_text(encoding="utf-8"))
    p1, p2 = lp.label_fields(cb)
    assert ("uncertain", "s1_uncertain") in p1 and ("uncertain", "s2_uncertain") in p2


def test_v1_1s_label_fields_are_unique_and_binary():
    cb = yaml.safe_load((ROOT / "seeds/codebooks/power_inversion_v1_1.yml").read_text(encoding="utf-8"))
    p1, p2 = lp.label_fields(cb)
    cols = [c for _, c in p1 + p2]
    assert len(cols) == len(set(cols))
    assert not any(c.endswith(("_evidence", "_on_behalf_of")) for c in cols)


def test_v1_0_reproduces_the_pilots_prompt_hash():
    cb = (ROOT / lp.CODEBOOK_V1_0).read_text(encoding="utf-8")
    s1 = lp.INSTRUCTIONS.format(stage="stage1") + cb
    s2 = lp.INSTRUCTIONS.format(stage="stage2") + cb
    assert hashlib.sha256((s1 + s2).encode()).hexdigest()[:12] == "46dac0fa8227"


def test_disagree_finds_a_flip_and_skips_rows_not_labelled_cleanly():
    a = {"r1": {"s1_status": "ok", "accused_advocacy": "1"},
         "r2": {"s1_status": "ok", "accused_advocacy": "0"},
         "r3": {"s1_status": "parse_failure", "accused_advocacy": "1"}}
    b = {"r1": {"s1_status": "ok", "accused_advocacy": "0"},
         "r2": {"s1_status": "ok", "accused_advocacy": "0"},
         "r3": {"s1_status": "ok", "accused_advocacy": "0"}}
    rows = lp.disagreements(a, b, ["accused_advocacy"])
    assert [r["comment_row"] for r in rows] == ["r1"]
    assert rows[0]["flips"] == "accused_advocacy:1->0"


@pytest.mark.skipif(not (PILOT / "llm_labels_small_run1.csv").is_file(),
                    reason="the pilot's labels live in .data, outside git")
def test_disagree_on_the_pilot_returns_its_nine_advocacy_flips():
    def load(name):
        with open(PILOT / name, newline="", encoding="utf-8") as f:
            return {r["comment_row"]: r for r in csv.DictReader(f)}
    rows = lp.disagreements(load("llm_labels_small_run1.csv"), load("llm_labels_small_run2.csv"),
                            lp.DEFAULT_DISAGREE)
    assert [r["comment_row"] for r in rows] == [
        "r0001", "r0003", "r0011", "r0015", "r0019", "r0034", "r0052", "r0062", "r0074"]
