"""
tests/test_mask_comments.py

Discourse Sprint 01. Masking is a primitive that reads its people from a
crosswalk (CB-D13, CB-D23). These hold it to the rules the pilot broke:
whole words only, possessives kept, a statute never read as a person, the
longest name first, a reply carrying its parent's row, and a keymap that
never lands inside what the annotator reads.
"""

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from canopy.orchestrator.references import load_crosswalk
from soil.validate.mask_comments import compile_masking, mask_rows, mask_text

ROOT = Path(__file__).resolve().parents[1]
PRIMITIVE = ROOT / "soil" / "validate" / "mask_comments.py"
DEV_SHEET = ROOT / "plots/internet/megan_2022/.data/pilot_small/coding_sheet_masked.csv"


@pytest.fixture(scope="module")
def decl():
    return load_crosswalk("megan_2022_masking", ROOT / "seeds" / "crosswalks")


@pytest.fixture(scope="module")
def compiled(decl):
    return compile_masking(decl)


@pytest.mark.parametrize("raw, masked", [
    ("Kelcy definitely shot her", "[OTHER_1] definitely shot her"),
    ("toreys apology in the jail", "[PERSON_B]s apology in the jail"),
    ("Especially MTS", "Especially [PERSON_A]"),
    ("Kelsey's friend Kylie Jenner", "[OTHER_1]'s friend [OTHER_2]"),
    ("Tory Lanez shot Megan Thee Stallion", "[PERSON_B] shot [PERSON_A]"),
    ("Sonstar Peterson spoke", "[OTHER_7] spoke"),
    ("@some.one said Meaghan lied", "[USER] said [PERSON_A] lied"),
])
def test_every_declared_variant_is_masked_as_a_whole_word(compiled, raw, masked):
    assert mask_text(raw, compiled) == masked


@pytest.mark.parametrize("text", [
    "Megan's Law is a statute",
    "an omega megaphone",
    "the story of history",
    "Roc Nation tampered",
])
def test_statutes_institutions_and_words_inside_words_are_left_alone(compiled, text):
    assert mask_text(text, compiled) == text


@pytest.mark.parametrize("scheme, masked", [
    ("neutral", "[PERSON_B] shot [PERSON_A], [OTHER_1] saw"),
    ("role", "[ACCUSED] shot [VICTIM], [OTHER_1] saw"),
    ("names", "Tory shot Meg, Kelsey saw"),
])
def test_each_token_scheme_writes_its_own_tokens(decl, scheme, masked):
    assert mask_text("Tory shot Meg, Kelsey saw", compile_masking(decl, scheme)) == masked


def test_an_unknown_scheme_is_refused(decl):
    with pytest.raises(ValueError, match="token_scheme"):
        compile_masking(decl, "nicknames")


def test_masking_twice_gives_the_same_text_as_masking_once(compiled):
    once = mask_text("Tory shot Meg, Kelsey saw", compiled)
    assert mask_text(once, compiled) == once


def test_a_variant_claimed_by_two_tokens_is_refused():
    with pytest.raises(ValueError, match="claimed by"):
        compile_masking({"tokens": [{"token": "[A]", "variants": ["Sam"]},
                                    {"token": "[B]", "variants": ["sam"]}]})


def test_a_reply_carries_its_parents_row_or_absent(decl):
    rows = [{"comment_id": "c1", "parent_id": "", "text": "top"},
            {"comment_id": "c2", "parent_id": "c1", "text": "reply"},
            {"comment_id": "c3", "parent_id": "gone", "text": "orphan"},
            {"comment_id": "c4", "parent_id": "", "text": "   "}]
    out, keymap = mask_rows(rows, decl, seed=7)
    by_id = {k["comment_id"]: k["comment_row"] for k in keymap}
    rows_by_key = {r["comment_row"]: r for r in out}
    assert len(out) == 3, "an empty comment is not a row"
    assert rows_by_key[by_id["c1"]]["parent_row"] == ""
    assert rows_by_key[by_id["c2"]]["parent_row"] == by_id["c1"]
    assert rows_by_key[by_id["c3"]]["parent_row"] == "absent"


def test_the_same_seed_gives_the_same_rows(decl):
    rows = [{"comment_id": f"c{i}", "parent_id": "", "text": f"t{i}"} for i in range(20)]
    assert mask_rows(rows, decl, seed=3) == mask_rows(rows, decl, seed=3)


def test_the_primitive_writes_no_comment_id_and_puts_the_keymap_beside_it(tmp_path, decl):
    src = tmp_path / "sample.csv"
    with open(src, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["comment_id", "parent_id", "text", "author_channel_id"])
        w.writeheader()
        w.writerow({"comment_id": "c1", "parent_id": "", "text": "Tory did it", "author_channel_id": "UCx"})
        w.writerow({"comment_id": "c2", "parent_id": "c1", "text": "no, Kelsey", "author_channel_id": "UCy"})
    out = tmp_path / "masked.csv"
    res = subprocess.run(
        [sys.executable, str(PRIMITIVE), json.dumps({"comments": str(src)}), str(out),
         json.dumps({"masking": decl, "seed": 7})],
        cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    meta = json.loads(res.stdout)
    assert meta["status"] == "success", meta
    assert meta["semantic_type"] == "masked_comments"
    header = out.read_text(encoding="utf-8").splitlines()[0]
    assert header == "comment_row,text,is_reply,parent_row"
    assert "c1" not in out.read_text() and "UCx" not in out.read_text()
    keymap = Path(meta["keymap_path"])
    assert keymap.name == "masked_keymap.csv" and keymap.parent == out.parent


@pytest.mark.skipif(not DEV_SHEET.is_file(), reason="the development set lives in .data, outside git")
def test_the_masked_development_set_holds_no_declared_variant(decl, compiled):
    with open(DEV_SHEET, newline="", encoding="utf-8") as f:
        texts = [mask_text(r["text"], compiled) for r in csv.DictReader(f)]
    for t in decl["tokens"]:
        for v in t["variants"]:
            pat = compile_masking({"tokens": [{"token": "X", "variants": [v]}]})[3][0][0]
            hits = [x for x in texts if pat.search(x)]
            assert not hits, f"{v!r} survives masking in {len(hits)} row(s)"
