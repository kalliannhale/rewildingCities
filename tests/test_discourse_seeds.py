"""
tests/test_discourse_seeds.py

Codebook v2.0 (CB-D37). The codebook is a set of seeds, so these hold the
seeds to each other: every name a seed uses is declared by the seed that owns
it, every base rate has a source and a status, the power map starts from the
relation of the harm and covers every structure, and no unit test borrows a
codebook anchor's words.
"""

import json
from pathlib import Path

import pytest
import yaml

from canopy.orchestrator.references import load_crosswalk

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
TESTS = ROOT / "plots/internet/megan_2022/unit_tests/discourse_unit_tests.xlsx"
SEEDS = ["discourse_primer", "discourse_judgment_axes", "discourse_output_schema",
         "discourse_coding_rules", "kyriarchy_structures", "discourse_power_moves",
         "gbv_base_rates", "megan_2022_case", "megan_2022_power_map", "megan_2022_lexicon",
         "megan_2022_masking"]


@pytest.fixture(scope="module")
def s():
    return {n: load_crosswalk(n, CW) for n in SEEDS}


@pytest.fixture(scope="module")
def tests(s):
    """the unit tests as rows, each with its answer as JSON, read from the
    coding sheet through read_coding_sheet (D-411). ~"""
    from soil.validate.read_coding_sheet import read_workbook
    modules = {"axes": s["discourse_judgment_axes"], "structures": s["kyriarchy_structures"],
               "moves": s["discourse_power_moves"], "output_schema": s["discourse_output_schema"]}
    rows, doc, _ = read_workbook(TESTS, modules)
    answers = {r["comment_row"]: r["labels"] for r in doc["records"]}
    return [{**r, "expected": json.dumps(answers[r["comment_row"]])} for r in rows]


def test_every_seed_is_found_by_its_name_alone(s):
    assert set(s) == set(SEEDS)


def test_no_two_crosswalks_share_a_name():
    stems = [p.stem for p in CW.rglob("*.yml")]
    assert len(stems) == len(set(stems))


def test_every_stereotype_and_term_leans_on_declared_structures(s):
    known = {x["id"] for x in s["kyriarchy_structures"]["structures"]}
    used = {st for x in s["discourse_power_moves"]["stereotypes"] for st in x["structures"]}
    used |= {st for x in s["megan_2022_lexicon"]["terms"] for st in x["structures"]}
    assert used <= known, sorted(used - known)


def test_every_base_rate_a_structure_names_is_on_the_card(s):
    rows = {r["id"] for r in s["gbv_base_rates"]["rows"]}
    named = {b for x in s["kyriarchy_structures"]["structures"] for b in x.get("base_rates", [])}
    assert named <= rows, sorted(named - rows)


@pytest.mark.parametrize("field", ["figure", "source", "status", "stage"])
def test_every_base_rate_row_says_what_it_is_and_where_it_comes_from(s, field):
    assert all(r.get(field) for r in s["gbv_base_rates"]["rows"])


def test_a_base_rate_is_sourced_or_waiting_to_be_verified(s):
    assert {r["status"] for r in s["gbv_base_rates"]["rows"]} <= {"sourced", "to_verify"}


def test_the_power_map_starts_from_the_harm_and_covers_every_structure(s):
    pm = s["megan_2022_power_map"]
    assert list(pm).index("harm") < list(pm).index("structures")
    assert set(pm["structures"]) == {x["id"] for x in s["kyriarchy_structures"]["structures"]}


def test_every_counter_record_claim_names_a_move_and_known_parties(s):
    moves = {m["id"] for m in s["discourse_power_moves"]["moves"]}
    parties = set(s["discourse_output_schema"]["record_parties"])
    for c in s["megan_2022_lexicon"]["counter_record"]:
        assert c["move"] in moves
        assert set(c["requires_wrong"]) <= parties


def test_the_case_basics_and_record_use_only_neutral_tokens(s):
    text = json.dumps(s["megan_2022_case"])
    assert "[VICTIM]" not in text and "[ACCUSED]" not in text and "Megan" not in text


def test_the_unit_tests_come_in_whole_pairs_with_a_register(tests):
    pairs = {}
    for r in tests:
        pairs.setdefault(r["pair_id"], set()).add(r["member"])
        assert r["register"] in ("overt", "coded")
    assert all(m == {"a", "b"} for m in pairs.values())


def test_every_unit_test_answer_uses_the_codebooks_own_words(s, tests):
    structures = {x["id"] for x in s["kyriarchy_structures"]["structures"]}
    lib = s["discourse_power_moves"]
    moves = {m["id"] for m in lib["moves"]} | {m["id"] for m in lib["darvo"]}
    stereos = {x["id"] for x in lib["stereotypes"]}
    parties = set(s["discourse_output_schema"]["record_parties"])
    axes = s["discourse_judgment_axes"]["axes"]
    for r in tests:
        for j in json.loads(r["expected"])["judgments"]:
            assert j["direction"] in axes[j["axis"]]["values"], r["pair_id"]
            assert set(j["structures"]) <= structures, r["pair_id"]
            assert j["move"] is None or j["move"] in moves, r["pair_id"]
            assert j["stereotype"] is None or j["stereotype"] in stereos, r["pair_id"]
            assert set(j["requires_wrong"]) <= parties, r["pair_id"]


def test_no_unit_test_borrows_an_anchors_words(s, tests):
    anchors = [a["text"].lower() for x in s["kyriarchy_structures"]["structures"] for a in x.get("anchors", [])]
    for r in tests:
        t = r["text"].lower()
        assert not any(a in t or t in a for a in anchors), r["pair_id"]
