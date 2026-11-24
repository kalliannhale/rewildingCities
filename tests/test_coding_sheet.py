"""
tests/test_coding_sheet.py

The meeting point (D-411, CB-D43). A human and a model read through one
checker and arrive in one shape, so these hold what makes the two readings
comparable: a sheet written and read back gives the answers it was written
with; a coder's typo refuses the sheet with its cell named, where a model's
is kept and flagged; a model's labels never prefill a sheet, and a blind
sheet is never prefilled; evidence that is not in the comment does not
count; an unknown party is flagged; and the same answers read by a human
and by a model give the same grid.
"""

import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from canopy.orchestrator.references import load_crosswalk
from soil._shared.discourse_answers import check_answer, span_flags, vocabulary
from soil._shared.coding_sheet import COMMENTS, JUDGMENTS
from soil.classify.annotate_comments import annotate
from soil.transform.derive_judgments import derive
from soil.transform.write_coding_sheet import PrefillRefused, build_workbook
from soil.validate.read_coding_sheet import SheetRefused, read_workbook
from roots._shared.agreement import evaluate

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
SEEDS = {"axes": "discourse_judgment_axes", "structures": "kyriarchy_structures",
         "moves": "discourse_power_moves", "output_schema": "discourse_output_schema"}
ROWS = [{"comment_row": "r1", "text": "She lied about everything, the jury got played.", "is_reply": "0", "parent_row": ""},
        {"comment_row": "r2", "text": "Believe her. The record is clear.", "is_reply": "0", "parent_row": ""},
        {"comment_row": "r3", "text": "first", "is_reply": "0", "parent_row": ""}]


def J(about, axis, direction, evidence, **kw):
    return {"about": about, "axis": axis, "direction": direction, "structures": kw.get("structures", []),
            "move": kw.get("move"), "stereotype": None, "requires_wrong": kw.get("parties", []),
            "evidence": evidence}


ANSWERS = {
    "r1": {"not_discourse": 0, "case_reference": 1, "counter_speech": 0, "uncertain": 0,
           "judgments": [J("PERSON_A", "credibility", "discredited", "She lied about everything", move="deny"),
                         J("RECORD", "credibility", "discredited", "the jury got played", parties=["jury"])]},
    "r2": {"not_discourse": 0, "case_reference": 1, "counter_speech": 1, "uncertain": 0,
           "judgments": [J("PERSON_A", "credibility", "believed", "Believe her")]},
}


@pytest.fixture(scope="module")
def modules():
    return {k: load_crosswalk(v, CW) for k, v in SEEDS.items()}


def constructed(answers):
    return {"reader": {"kind": "constructed"},
            "records": [{"comment_row": k, "status": "ok", "labels": v} for k, v in answers.items()]}


def write(tmp_path, modules, **kw):
    kw.setdefault("blind", False)
    wb, _ = build_workbook(ROWS, modules, coder="Kalli A. Hale", **kw)
    path = tmp_path / "sheet.xlsx"
    wb.save(path)
    return path


def edit(path, tab, cell, value):
    wb = load_workbook(path)
    wb[tab][cell] = value
    wb.save(path)


def test_a_sheet_written_and_read_back_gives_the_answers_it_was_written_with(tmp_path, modules):
    path = write(tmp_path, modules, prefill=constructed(ANSWERS))
    rows, doc, info = read_workbook(path, modules)
    vocab = vocabulary(modules)
    got = {r["comment_row"]: r["labels"] for r in doc["records"]}
    for k, v in ANSWERS.items():
        assert got[k] == check_answer(v, vocab, None, shown=ROWS[int(k[1]) - 1]["text"])[0]
    assert [r["text"] for r in rows] == [r["text"] for r in ROWS]
    assert set(got) == {"r1", "r2"}, "a comment with no status is not coded, and is left out"
    assert doc["reader"]["kind"] == "constructed" and doc["reader"]["n_drafted"] == 2


def test_a_coded_comment_with_no_judgments_is_an_answer(tmp_path, modules):
    path = write(tmp_path, modules)
    status_col = [c.column_letter for c in load_workbook(path)[COMMENTS][1] if c.value == "status"][0]
    edit(path, COMMENTS, f"{status_col}4", "coded")
    _, doc, _ = read_workbook(path, modules)
    (rec,) = doc["records"]
    assert rec["comment_row"] == "r3" and rec["labels"]["judgments"] == []
    assert doc["reader"]["kind"] == "human"


@pytest.mark.parametrize("cell, value, says", [
    ("B2", "VIBES", "about must be"),
    ("C2", "credibility · vibes", "not a judgment in the codebook"),
    ("D2", "gender, astrology", "unknown structure"),
    ("E2", "a_move_nobody_wrote", "unknown move"),
    ("G3", "jury, the_illuminati", "unknown party"),
    ("H2", "she said nothing like this", "span not found"),
    ("H2", "", "span failure"),
    ("A2", "r9", "not a comment in this sheet"),
])
def test_a_coders_typo_refuses_the_sheet_with_its_cell_named(tmp_path, modules, cell, value, says):
    path = write(tmp_path, modules, prefill=constructed(ANSWERS))
    edit(path, JUDGMENTS, cell, value)
    with pytest.raises(SheetRefused) as e:
        read_workbook(path, modules)
    assert any(p.startswith(f"{JUDGMENTS}!{cell[0]}") and says in p for p in e.value.problems), e.value.problems


def test_an_edited_comment_text_is_caught(tmp_path, modules):
    path = write(tmp_path, modules, prefill=constructed(ANSWERS))
    edit(path, COMMENTS, "B2", "She did nothing wrong.")
    with pytest.raises(SheetRefused) as e:
        read_workbook(path, modules)
    assert any("text of r1 was changed" in p for p in e.value.problems)


def test_a_judgment_on_an_uncoded_comment_is_refused(tmp_path, modules):
    path = write(tmp_path, modules)
    wb = load_workbook(path)
    wb[JUDGMENTS].append(["r3", "PERSON_A", "credibility · discredited", "", "", "", "", "first"])
    wb.save(path)
    with pytest.raises(SheetRefused) as e:
        read_workbook(path, modules)
    assert any("has a judgment but no status" in p for p in e.value.problems)


def test_a_models_labels_never_prefill_a_sheet(modules):
    model = {"reader": {"kind": "model"}, "system_hash": "x", "records": []}
    with pytest.raises(PrefillRefused):
        build_workbook(ROWS, modules, coder="k", blind=False, prefill=model)
    with pytest.raises(PrefillRefused):
        build_workbook(ROWS, modules, coder="k", blind=False, prefill={"system_hash": "x", "records": []})


def test_a_blind_sheet_is_never_prefilled(modules):
    with pytest.raises(PrefillRefused):
        build_workbook(ROWS, modules, coder="k", blind=True, prefill=constructed(ANSWERS))


def test_a_span_must_be_in_the_comment_on_whole_words():
    assert span_flags("She LIED about", "she lied about everything") == []
    assert span_flags("[PERSON_A] lied … everything", "PERSON_A lied about everything") == []
    assert span_flags("\u201cfake\u201d", 'the "fake" shooting') == []
    assert span_flags("lie", "I believe her") == ["span_not_found"]
    assert span_flags("everything lied", "she lied about everything") == ["span_not_found"]
    assert span_flags(" ".join(["w"] * 16), " ".join(["w"] * 16)) == ["span_too_long"]
    assert span_flags("", "anything") == ["span_failure"]


def test_a_models_unfound_span_is_kept_flagged_and_does_not_count(modules):
    vocab = vocabulary(modules)
    answer = {"judgments": [J("PERSON_A", "credibility", "discredited", "she is a liar"),
                            J("PERSON_A", "credibility", "discredited", " ".join(["she"] * 3 + ["lied"] + ["about"] * 12))]}
    labels, _ = check_answer(answer, vocab, None, shown="she she she lied " + " ".join(["about"] * 12))
    assert [j["flags"] for j in labels["judgments"]] == [["span_not_found"], ["span_too_long"]]
    rows, _ = derive({"reporter": "PERSON_A", "records": [{"comment_row": "x", "status": "ok", "labels": labels}]},
                     vocab["structures"])
    assert rows[0]["any_reversal"] == 1, "the too-long span still counts"
    only_unfound = {**labels, "judgments": labels["judgments"][:1]}
    rows, _ = derive({"reporter": "PERSON_A", "records": [{"comment_row": "x", "status": "ok", "labels": only_unfound}]},
                     vocab["structures"])
    assert rows[0]["any_reversal"] == 0 and rows[0]["n_spans_not_found"] == 1


def test_an_unknown_party_is_flagged_not_dropped_silently(modules):
    labels, _ = check_answer({"judgments": [J("RECORD", "credibility", "discredited", "the jury got played",
                                              parties=["jury", "lizard_people"])]},
                             vocabulary(modules), None, shown=ROWS[0]["text"])
    (j,) = labels["judgments"]
    assert j["requires_wrong"] == ["jury"] and "unknown_party" in j["flags"]


def test_a_human_and_a_model_reading_the_same_answers_give_the_same_grid(tmp_path, modules):
    path = write(tmp_path, modules, prefill=constructed(ANSWERS))
    _, human, _ = read_workbook(path, modules)
    vocab = vocabulary(modules)
    doc = {"system": "s", "vocab": vocab, "token_map": {},
           "prompts": [{"comment_row": r["comment_row"], "user": "u", "shown": r["text"]} for r in ROWS[:2]]}
    replies = {k: json.dumps({"comment_row": k, **v}) for k, v in ANSWERS.items()}
    model = {"reporter": "PERSON_A", "records": annotate(doc, lambda s, u, row, run: (replies[row], None))}
    structures = vocab["structures"]
    h_rows, _ = derive(human, structures)
    m_rows, _ = derive(model, structures)
    strip = lambda rows: [{k: v for k, v in r.items() if k not in ("pair_id", "register")
                           and not k.startswith("meta_")} for r in rows]
    assert strip(h_rows) == strip(m_rows)


def test_count_columns_are_never_scored():
    rows = [{"comment_row": f"c{i}", "any_reversal": str(i % 2), "n_spans_not_found": str(i % 3),
             "n_ok": "1"} for i in range(12)]
    assert {r["indicator"] for r in evaluate(rows, rows, n_boot=0)} == {"any_reversal"}
