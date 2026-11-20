"""
tests/test_llm_experiment.py

Discourse Sprint 01.6. Experiment E1's tools, with no network: the prompt
builder keeps only what the model should read and an ablation removes only
its component, the contamination test finds quoted comments, batches never
change between conditions, the statistics match hand-computed values, and a
failure is never scored as 0.
"""

import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("llm_experiment", ROOT / "tests" / "llm_experiment.py")
ex = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ex)


def v1_1():
    return yaml.safe_load((ROOT / ex.CODEBOOK_V1_1).read_text(encoding="utf-8"))


def test_c0_is_the_pilots_prompt_byte_for_byte():
    assert ex.build_prompts("C0")[2] == "46dac0fa8227"


def test_the_prompt_holds_no_section_written_for_code_or_humans():
    secs = ex.model_sections(v1_1())
    for name in ("meta", "cascade", "derived_metrics", "decisions_log"):
        assert name not in secs
    assert "masking" not in secs["case_module"]
    assert {"record_card", "power_map", "lexicon", "counter_record"} <= set(secs["case_module"])


def test_items_lose_their_bookkeeping_and_keep_their_definitions():
    for group, items in ex.model_sections(v1_1())["items"].items():
        if group == "audience":
            continue
        for it in items:
            assert "status" not in it and "replaces_v1" not in it
            assert it.get("definition")


def test_c2_differs_from_c1_only_by_the_examples():
    c1 = ex.model_sections(v1_1())
    c2 = ex.model_sections(v1_1(), ex.EXAMPLE_KEYS)
    assert ex._strip(c1, ex.EXAMPLE_KEYS) == c2
    text = yaml.safe_dump(c2)
    for k in ex.EXAMPLE_KEYS:
        assert f"{k}:" not in text
    assert "near_misses:" in yaml.safe_dump(c1)


def test_the_contamination_test_finds_a_quoted_comment_and_not_a_common_word():
    prompt = 'anchors:\n- text: "The real shooter; a piece of shard glass, is still at large."\nThis rule says "this".'
    rows = [{"comment_row": "r1", "text": "Nobody did it. The real shooter; a piece of shard glass, is still at large."},
            {"comment_row": "r2", "text": "This 💯"},
            {"comment_row": "r3", "text": "This one is new and appears nowhere at all here"},
            {"comment_row": "r4", "text": "Wtf"}]
    assert ex.quoted_rows(prompt, rows) == {"r1", "r2"}


def test_batches_are_fixed_and_cover_every_row_once():
    rows = [{"comment_row": f"r{i:04d}", "text": "x"} for i in range(1, 84)]
    a = ex.fixed_batches(rows)
    b = ex.fixed_batches(list(reversed(rows)))
    assert [[r["comment_row"] for r in x] for x in a] == [[r["comment_row"] for r in x] for x in b]
    assert sorted(r["comment_row"] for x in a for r in x) == sorted(r["comment_row"] for r in rows)
    assert len(a) == 9 and all(len(x) <= ex.BATCH_SIZE for x in a)


def test_fleiss_matches_a_hand_computed_table():
    # 4 subjects, 3 runs. p1 = 7/12, so Pe = (49 + 25) / 144 = 74/144.
    # P_i = 1, 1, 1, 1/3, so Pbar = 10/12 = 120/144. kappa = 46/70.
    m = [[1, 1, 1], [0, 0, 0], [1, 1, 1], [1, 0, 0]]
    assert ex.fleiss_binary(m) == pytest.approx(46 / 70)


def test_fleiss_is_undefined_not_perfect_when_no_run_ever_says_1():
    assert ex.fleiss_binary([[0, 0, 0]] * 10) is None
    assert ex.positive_unanimity([[0, 0], [0, 0]]) is None


def test_the_bootstrap_repeats_with_the_same_seed():
    subj = {(f"r{i}", "x"): [i % 2, i % 3 == 0, 1] for i in range(30)}
    subj = {k: [int(v) for v in vals] for k, vals in subj.items()}
    rows = [k for k, _ in subj]
    assert ex.boot(subj, rows, ex.fleiss_binary) == ex.boot(subj, rows, ex.fleiss_binary)


def test_a_row_that_failed_in_any_run_is_left_out_never_scored_0():
    ok = {"s1_status": "ok", "s2_status": "ok", "credibility_victim_denied": "1"}
    bad = {"s1_status": "ok", "s2_status": "parse_failure", "credibility_victim_denied": ""}
    runs = [{"r1": ok, "r2": ok}, {"r1": ok, "r2": bad}]
    subj, failed = ex.subject_matrix(runs, ["credibility_victim_denied"], "C1", ["r1", "r2"])
    assert list(subj) == [("r1", "credibility_victim_denied")] and failed == 1


def test_an_item_coded_1_without_a_span_is_recorded():
    pairs = [("credibility_victim_denied", "credibility_victim_denied"),
             ("credibility_victim_motive", "credibility_victim_motive")]
    obj = {"credibility_victim_denied": 1, "credibility_victim_motive": 1,
           "s2_evidence": {"credibility_victim_denied": "She wasn't shot"}}
    assert ex.span_failures(obj, pairs, "s2") == ["credibility_victim_motive"]


def test_the_family_items_exist_in_their_codebooks():
    for cond, items in ex.FAMILY.items():
        assert set(items) <= set(ex.items_of(cond)), cond
