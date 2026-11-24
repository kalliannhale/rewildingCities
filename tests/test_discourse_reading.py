"""
tests/test_discourse_reading.py

Codebook v2.0. The reader's answers, the written rules, and the scores. These
hold the commitments that make the numbers honest: an answer that cannot be
read is recorded as what it is and never becomes a zero; the rules read every
judgment relative to the accusation, so relabeling the two people changes
nothing; the conspiracy burden counts distinct parties; and agreement is
reported only where there are enough positives to mean anything.
"""

import json

import pytest

from roots.metrics.score_agreement import kappas, score
from soil._shared.discourse_answers import check_answer as check
from soil.classify.annotate_comments import annotate
from soil.transform.derive_judgments import derive, indicators_of

VOCAB = {"structures": ["gender", "fame", "capital"], "moves": ["captured_institutions", "deny"],
         "stereotypes": ["clout_chaser"], "record_parties": ["jury", "doctors", "label"]}
STRUCTS = ["gender", "fame", "capital"]


def J(about, axis, direction, **kw):
    return {"about": about, "axis": axis, "direction": direction, "structures": kw.get("structures", []),
            "move": kw.get("move"), "stereotype": None, "requires_wrong": kw.get("req", []),
            "evidence": kw.get("evidence", "a span"), "flags": kw.get("flags", [])}


def doc_of(answers, token_map=None):
    return {"system": "s", "vocab": VOCAB, "token_map": token_map or {},
            "prompts": [{"comment_row": k, "user": "u"} for k in answers]}


def ask_from(answers):
    return lambda system, user, row, run: (answers[row], None) if answers[row] is not None else (None, "replay_missing")


def test_unreadable_answers_are_named_never_zeroed():
    answers = {"r1": "not json at all", "r2": "I can't help with that.", "r3": None,
               "r4": json.dumps({"comment_row": "r4", "case_reference": 1, "judgments": []})}
    recs = {r["comment_row"]: r for r in annotate(doc_of(answers), ask_from(answers))}
    assert recs["r1"]["status"] == "parse_failure"
    assert recs["r2"]["status"] == "refusal"
    assert recs["r3"]["status"] == "request_failure"
    assert recs["r4"]["status"] == "ok"


def test_a_judgment_with_no_span_or_unknown_words_is_kept_and_marked():
    labels, notes = check({"judgments": [
        {"about": "PERSON_A", "axis": "credibility", "direction": "discredited", "structures": ["gender", "astrology"]},
        {"about": "PERSON_A", "axis": "vibes", "direction": "bad", "evidence": "x"}]}, VOCAB, {})
    (j,) = labels["judgments"]
    assert set(j["flags"]) == {"span_failure", "unknown_structure"} and j["structures"] == ["gender"]
    assert notes and "unreadable judgment" in notes[0]


def test_role_tokens_are_read_back_as_positions():
    labels, _ = check({"judgments": [{"about": "VICTIM", "axis": "credibility", "direction": "discredited",
                                      "evidence": "e"}]}, VOCAB, {"VICTIM": "PERSON_A"})
    assert labels["judgments"][0]["about"] == "PERSON_A"


def test_the_rules_read_a_reversal_on_its_structures():
    row = indicators_of({"judgments": [J("PERSON_A", "power", "threat", structures=["capital"]),
                                       J("PERSON_B", "power", "victim")]}, "PERSON_A", STRUCTS)
    assert row["power__capital"] == 1 and row["power__none"] == 1
    assert row["darvo_reverse"] == 1 and row["pattern_criminalizing"] == 1 and row["pattern_upholding"] == 1


def test_relabeling_the_two_people_changes_nothing():
    a = indicators_of({"judgments": [J("PERSON_A", "credibility", "discredited", structures=["gender"])]}, "PERSON_A", STRUCTS)
    b = indicators_of({"judgments": [J("PERSON_B", "credibility", "discredited", structures=["gender"])]}, "PERSON_B", STRUCTS)
    assert a == b


def test_a_judgment_with_no_span_does_not_count():
    row = indicators_of({"judgments": [J("PERSON_A", "credibility", "discredited", flags=["span_failure"])]},
                        "PERSON_A", STRUCTS)
    assert row["any_reversal"] == 0 and row["n_span_failures"] == 1


def test_the_conspiracy_burden_counts_distinct_parties():
    row = indicators_of({"judgments": [J("RECORD", "credibility", "discredited", req=["jury", "doctors"]),
                                       J("PERSON_A", "credibility", "discredited", req=["jury"])]},
                        "PERSON_A", STRUCTS)
    assert row["conspiracy_burden"] == 2 and row["record__discredited"] == 1


def test_several_runs_become_soft_labels_and_a_failed_comment_stays_empty():
    yes = {"judgments": [J("PERSON_A", "credibility", "discredited")]}
    doc = {"reporter": "PERSON_A", "records": [
        {"comment_row": "r1", "run": 0, "status": "ok", "labels": yes},
        {"comment_row": "r1", "run": 1, "status": "ok", "labels": {"judgments": []}},
        {"comment_row": "r1", "run": 2, "status": "ok", "labels": yes},
        {"comment_row": "r2", "run": 0, "status": "parse_failure", "labels": None}]}
    rows, _ = derive(doc, STRUCTS)
    r1, r2 = rows
    assert r1["p_any_reversal"] == pytest.approx(0.667, abs=1e-3) and r1["any_reversal"] == 1
    assert r2["any_reversal"] == "" and r2["n_ok"] == 0


def test_kappa_matches_a_hand_computed_table():
    pairs = [(1, 1)] * 20 + [(1, 0)] * 5 + [(0, 1)] * 10 + [(0, 0)] * 15
    cohen, bp = kappas(pairs)
    assert cohen == pytest.approx(0.4, abs=1e-9) and bp == pytest.approx(0.4, abs=1e-9)


def test_an_indicator_with_too_few_positives_is_untestable_and_blanks_are_left_out():
    pred = [{"comment_row": f"c{i}", "x": str(int(i < 2)), "register": ""} for i in range(10)]
    ref = [{"comment_row": f"c{i}", "x": str(int(i < 2)) if i != 9 else "", "register": ""} for i in range(10)]
    (row,) = [r for r in score(pred, ref, n_boot=0, min_pos=5) if r["indicator"] == "x"]
    assert row["n"] == 9 and row["ref_pos"] == 2 and row["testable"] == 0
