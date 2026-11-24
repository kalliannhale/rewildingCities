"""
tests/test_build_prompts.py

Codebook v2.0. The prompt builder composes the codebook from chosen layers,
so an ablation drops a key and never edits a sentence. These hold that: each
layer's modules come and go exactly with it, no masking list ever reaches the
reader, the token schemes and swaps do what they say, and the same choices
always build the same prompt.
"""

from pathlib import Path

import pytest

from canopy.orchestrator.references import load_crosswalk
from soil.transform.build_prompts import MODULES, build, parse_layers

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
NAMES = {"primer": "discourse_primer", "axes": "discourse_judgment_axes",
         "structures": "kyriarchy_structures", "case": "megan_2022_case",
         "base_rates": "gbv_base_rates", "power_map": "megan_2022_power_map",
         "moves": "discourse_power_moves", "lexicon": "megan_2022_lexicon",
         "rules": "discourse_coding_rules", "output_schema": "discourse_output_schema"}
ROWS = [{"comment_row": "r1", "text": "[VICTIM] lied, she did it for clout", "parent_row": ""},
        {"comment_row": "r2", "text": "this", "parent_row": "r1"}]


@pytest.fixture(scope="module")
def mods():
    return {k: load_crosswalk(v, CW) for k, v in NAMES.items()}


@pytest.fixture(scope="module")
def masking():
    return load_crosswalk("megan_2022_masking", CW)


def titles(doc):
    return [line[3:] for line in doc["system"].splitlines() if line.startswith("## ")]


def test_layer_one_is_always_there(mods, masking):
    assert parse_layers("3,5") == (1, 3, 5)
    assert {t for _, layer, t in MODULES if layer == 1} <= set(titles(build(ROWS, mods, masking, "2")))


@pytest.mark.parametrize("layer", [4, 5, 6, 7])
def test_taking_a_layer_away_removes_exactly_its_modules(mods, masking, layer):
    full = set(titles(build(ROWS, mods, masking, "1,2,3,4,5,6,7")))
    keep = ",".join(str(x) for x in range(1, 8) if x != layer)
    gone = full - set(titles(build(ROWS, mods, masking, keep)))
    assert gone == {t for _, l, t in MODULES if l == layer}


def test_near_misses_and_anchors_follow_their_layers(mods, masking):
    one = build(ROWS, mods, masking, "1")["system"]
    assert "not_this" not in one and "anchors" not in one
    assert "not_this" in build(ROWS, mods, masking, "1,2")["system"]
    assert "anchors" in build(ROWS, mods, masking, "1,3")["system"]


def test_the_record_comes_only_with_layer_four(mods, masking):
    assert "bullet fragments" not in build(ROWS, mods, masking, "1")["system"]
    assert "bullet fragments" in build(ROWS, mods, masking, "1,4")["system"]


@pytest.mark.parametrize("scheme", ["neutral", "role"])
def test_no_real_name_reaches_the_reader_unless_names_are_chosen(mods, masking, scheme):
    doc = build(ROWS, mods, masking, "1,2,3,4,5,6,7", scheme=scheme)
    text = doc["system"] + " ".join(p["user"] for p in doc["prompts"])
    assert not any(v in text for t in masking["tokens"][:2] for v in t["variants"])


def test_the_role_scheme_names_a_victim_and_maps_back(mods, masking):
    doc = build(ROWS, mods, masking, "1", scheme="role")
    assert "[VICTIM] lied" in doc["prompts"][0]["user"]
    assert doc["token_map"]["VICTIM"] == "PERSON_A"


def test_a_role_swap_relabels_the_case_and_the_comments_together(mods, masking):
    doc = build(ROWS, mods, masking, "1", swap="roles")
    assert doc["reporter"] == "PERSON_B"
    assert "[PERSON_B] lied" in doc["prompts"][0]["user"]


def test_a_gender_swap_reaches_the_comments(mods, masking):
    doc = build(ROWS, mods, masking, "1", swap="gender")
    assert "he did it for clout" in doc["prompts"][0]["user"]
    assert "a man and a recording artist, reported" in doc["system"]


def test_a_reply_is_shown_with_its_parent_only_when_chosen(mods, masking):
    assert "replies to" in build(ROWS, mods, masking, "1", thread=True)["prompts"][1]["user"]
    assert "replies to" not in build(ROWS, mods, masking, "1", thread=False)["prompts"][1]["user"]


def test_the_same_choices_build_the_same_prompt(mods, masking):
    a = build(ROWS, mods, masking, "1,4,7")
    b = build(ROWS, mods, masking, "1,4,7")
    assert a["system_hash"] == b["system_hash"]
    assert a["system_hash"] != build(ROWS, mods, masking, "1,4")["system_hash"]


@pytest.mark.parametrize("scheme, swap", [("neutral", "none"), ("role", "none"), ("names", "none"),
                                          ("neutral", "roles"), ("neutral", "gender")])
def test_each_prompt_carries_the_comment_exactly_as_the_reader_sees_it(mods, masking, scheme, swap):
    doc = build(ROWS, mods, masking, "1,2,3,4,5,6,7", scheme=scheme, swap=swap)
    for pr in doc["prompts"]:
        assert pr["user"].endswith(f"comment: {pr['shown']}")

