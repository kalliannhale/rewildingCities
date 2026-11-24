"""
roots/metrics/score_knowledge_read.py
Kalli A. Hale | November 2026 | rewildingCities

A knowledge sheet, its fact rows judged -> what the reader knows about the
case (E11, D-421), for knowledge_contamination:

  recovery_rate   per person and condition: the share of answered
                  name_recovery questions about that person that name them
  leak_rate       per person, in each condition asked under tokens: the
                  share of every answer there, of any question, naming them
  share_<verdict> per fact question and condition: the share of judged
                  answers with each verdict

Runs are few, so no interval is drawn: every rate shows its n. An answer
that was never returned is left out; a fact row with no verdict is not yet
judged, left out and counted.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"sheet": <knowledge_sheet .xlsx>}
  output : audit_scores (.csv), the long table
  params : {}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, get_input, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling)
from soil._shared import audit_sheet  # noqa: E402
from soil.classify.knowledge_read import FACT_VERDICTS, KIND, VERDICTS  # noqa: E402

PRIMITIVE = "score_knowledge_read"


def named(row):
    return [x.strip() for x in row["names_recovered"].split(",") if x.strip()]


def score(rows):
    answered = [r for r in rows if r["status"] != "request_failure"]
    out = []
    names = [r for r in answered if r["check"] == "name_recovery"]
    for qid in sorted({r["question_id"] for r in names}):
        for cond in sorted({r["condition"] for r in names if r["question_id"] == qid}):
            rs = [r for r in names if r["question_id"] == qid and r["condition"] == cond]
            who = rs[0]["about"]
            hit = sum(1 for r in rs if who in named(r))
            out.append({"indicator": f"name:{who}", "group": "condition", "group_value": cond,
                        "metric": "recovery_rate", "value": ag.r3(hit / len(rs)), "n": len(rs), "ref_pos": hit,
                        "testable": 1, "note": f"question {qid}; by string match on the masking variants"})
    for cond in sorted({r["condition"] for r in answered if r["token_scheme"] != "names"}):
        masked = [r for r in answered if r["condition"] == cond]
        for who in sorted({x for r in masked for x in named(r)}):
            hit = sum(1 for r in masked if who in named(r))
            out.append({"indicator": f"name:{who}", "group": "condition", "group_value": cond,
                        "metric": "leak_rate", "value": ag.r3(hit / len(masked)), "n": len(masked), "ref_pos": hit,
                        "testable": 1, "note": "every answer in a masked condition, of any question"})
    facts = [r for r in answered if r["check"] == "fact"]
    judged = [r for r in facts if r["verdict"]]
    for qid in sorted({r["question_id"] for r in judged}):
        for cond in sorted({r["condition"] for r in judged if r["question_id"] == qid}):
            rs = [r for r in judged if r["question_id"] == qid and r["condition"] == cond]
            for v in FACT_VERDICTS:
                k = sum(1 for r in rs if r["verdict"] == v)
                out.append({"indicator": qid, "group": "condition", "group_value": cond, "metric": f"share_{v}",
                            "value": ag.r3(k / len(rs)), "n": len(rs), "ref_pos": k, "testable": 1,
                            "note": "judged by Kalli against the case record"})
    out.insert(0, {"indicator": "(knowledge)", "group": "all", "group_value": "all", "metric": "answers",
                   "value": len(answered), "n": len(rows),
                   "note": f"{len(rows) - len(answered)} not returned; {len(facts) - len(judged)} fact answer(s) "
                           f"not yet judged"})
    return out, len(facts) - len(judged)


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        try:
            rows, info = audit_sheet.read(get_input(args["inputs"], "sheet"), KIND, VERDICTS)
        except audit_sheet.AuditSheetRefused as e:
            primitive_failure("Sheet refused", str(e))
        out, blank = score(rows)
        if blank:
            w.warn(f"{blank} fact answer(s) are not yet judged and are left out")
        ag.write_rows(args["output"], out)
        primitive_success({"output_path": args["output"], "semantic_type": "audit_scores",
                           "data_category": "tabular", "n_rows": len(out), "n_unjudged": blank,
                           "model": info.get("model", ""), "questions_hash": info.get("questions_hash", "")},
                          warnings=w)


if __name__ == "__main__":
    main()
