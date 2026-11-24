"""
roots/metrics/list_disagreements.py
Kalli A. Hale | November 2026 | rewildingCities

Two readings of the same comments -> every place they disagree, with the
comment and what each reader said, for a person to read (D-419). This is
the Sprint 01 disagreement read (tests/llm_pilot.py disagree), generalized
to codebook v2.0's grids.

One row per comment and indicator where the readers differ: the predicted
reader fired and the reference did not (pred_only), or the other way
(ref_only). The comments are exactly the ones agreement.evaluate counts, so
the rows for an indicator are the off-diagonal cells of the table its kappa
came from, never more and never fewer.

Each row carries what a reader needs to see why: the comment as masked,
the comment it replies to, its length in words, and each reader's
judgments on that comment, one line each, with the quoted words and any
span flag. With several runs, every run is shown.

It holds masked text, so its type (disagreement_list) is aggregate-only:
it stays in .data and leaves only as counts. A blind reference is listed
only once its sheet is sealed (D-417).

error_correlates computes its rates from the grids, through the same cell
rule (roots/_shared/audits.py), so a filter on this list can never change
a denominator.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>,
            "comments": <masked_comments> (optional, for the text),
            "predicted_labels": <comment_labels> (optional),
            "reference_labels": <comment_labels> (optional),
            "holds": <blind_holds .yml> (needed for a blind reference)}
  output : disagreement_list (.csv)
  params : {"indicators": null (every indicator both grids hold)}
"""
import csv
import json

from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling,
                                           read_pair)

PRIMITIVE = "list_disagreements"
FIELDS = ["indicator", "outcome", "comment_row", "pair_id", "register", "pred", "ref", "p_pred", "n_words",
          "text", "parent_row", "parent_text", "pred_judgments", "ref_judgments", "pred_notes"]


def read_json(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_comments(path):
    if not path:
        return {}
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["comment_row"]: r for r in csv.DictReader(fh)}


def disagreements(pred_rows, ref_rows, columns, comments=None, pred_doc=None, ref_doc=None):
    """the rows of the list, sorted by indicator, then outcome, then comment. ~"""
    comments = comments or {}
    pred, ref = ag.by_row(pred_rows), ag.by_row(ref_rows)
    p_said, p_notes = audits.readings_by_row(pred_doc)
    r_said, _ = audits.readings_by_row(ref_doc)
    out = []
    for c in audits.cells(pred_rows, ref_rows, columns):
        if c["outcome"] not in audits.ERRORS:
            continue
        k = c["comment_row"]
        com = comments.get(k, {})
        parent = (com.get("parent_row") or "").strip()
        out.append({
            "indicator": c["indicator"], "outcome": c["outcome"], "comment_row": k,
            "pair_id": ref[k].get("pair_id", ""), "register": ref[k].get("register", ""),
            "pred": c["pred"], "ref": c["ref"], "p_pred": pred[k].get(f"p_{c['indicator']}", ""),
            "n_words": audits.n_words(com["text"]) if "text" in com else "",
            "text": com.get("text", ""), "parent_row": parent,
            "parent_text": comments.get(parent, {}).get("text", "") if parent else "",
            "pred_judgments": p_said.get(k, ""), "ref_judgments": r_said.get(k, ""),
            "pred_notes": p_notes.get(k, ""),
        })
    out.sort(key=lambda r: (columns.index(r["indicator"]), r["outcome"], r["comment_row"]))
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        pred, ref = read_pair(args)
        holds_path = get_input(args["inputs"], "holds", required=False)
        from soil._shared import blind_holds
        problem = audits.blind_problem(ref, blind_holds.load(holds_path) if holds_path else None)
        if problem:
            primitive_failure("Blind reference not sealed", problem)
        columns, unknown = audits.shared_indicators(pred, ref, get_param(args["params"], "indicators"))
        if unknown:
            w.warn(f"not in both grids, so not listed: {', '.join(unknown)}")
        if not columns:
            primitive_failure("No indicators", "the two grids share no indicator to compare")
        comments = read_comments(get_input(args["inputs"], "comments", required=False))
        if not comments:
            w.info("no comments were given, so the list carries no text")
        rows = disagreements(pred, ref, columns, comments,
                             read_json(get_input(args["inputs"], "predicted_labels", required=False)),
                             read_json(get_input(args["inputs"], "reference_labels", required=False)))
        missing = sorted({r["comment_row"] for r in rows if comments and not r["text"]})
        if missing:
            w.warn(f"{len(missing)} disagreeing comment(s) are not in the comments given (first: {missing[0]})")
        kind, drafted = audits.reference_kind(ref)
        if kind in ("constructed", "mixed") or drafted:
            w.warn(f"the reference is {kind or 'unknown'}: {drafted} comment(s) are drafted, not yet the coder's own")
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
            wr.writeheader()
            wr.writerows(rows)
        by_ind = {}
        for r in rows:
            by_ind[r["indicator"]] = by_ind.get(r["indicator"], 0) + 1
        primitive_success({"output_path": args["output"], "semantic_type": "disagreement_list",
                           "data_category": "tabular", "n_rows": len(rows),
                           "n_comments": len({r["comment_row"] for r in rows}),
                           "n_indicators_compared": len(columns), "by_indicator": by_ind}, warnings=w)


if __name__ == "__main__":
    main()
