"""
soil/validate/prepare_unit_tests.py
Kalli A. Hale | November 2026 | rewildingCities

The unit tests -> either the comments the reader is asked about, or the
answers they were written to have.

A unit test is a constructed comment whose judgments are known by
construction, written in pairs that differ in one feature (use against
mention, sarcasm both ways, coded against overt). Each carries its register,
so every experiment can report coded and overt apart (E9, CB-D34).

Run it twice in an experiment: once with emit: comments, which feeds
build_prompts, and once with emit: expected, which feeds derive_judgments to
make the reference grid that score_agreement compares the reader against.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"tests": <discourse_unit_tests .csv>}
  output : masked_comments (.csv) when emit is comments;
           comment_labels (.json) when emit is expected
  params : {"emit": "comments" | "expected"}
"""
import csv
import json

try:
    from canopy.pr_io import (parse_primitive_args, get_input, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

PRIMITIVE = "prepare_unit_tests"
REQUIRED = {"pair_id", "member", "register", "text", "expected"}


def read_tests(path):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("text") or "").strip()]
    if not rows:
        raise ValueError(f"{path} holds no unit tests")
    missing = REQUIRED - set(rows[0])
    if missing:
        raise ValueError(f"{path} lacks {sorted(missing)}")
    for r in rows:
        if r["register"] not in ("overt", "coded"):
            raise ValueError(f"{r['pair_id']}{r['member']}: register must be overt or coded")
        r["comment_row"] = f"u{r['pair_id']}{r['member']}"
        r["expected_obj"] = json.loads(r["expected"])
    return rows


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        emit = require_param(args["params"], "emit")
        try:
            rows = read_tests(get_input(args["inputs"], "tests"))
        except (ValueError, json.JSONDecodeError) as e:
            primitive_failure("Unreadable unit tests", str(e))
        out = args["output"]
        if emit == "comments":
            with open(out, "w", newline="", encoding="utf-8") as fh:
                wr = csv.DictWriter(fh, fieldnames=["comment_row", "text", "is_reply", "parent_row",
                                                    "pair_id", "register"])
                wr.writeheader()
                for r in rows:
                    wr.writerow({"comment_row": r["comment_row"], "text": r["text"], "is_reply": 0,
                                 "parent_row": "", "pair_id": r["pair_id"], "register": r["register"]})
            stype = "masked_comments"
        elif emit == "expected":
            doc = {"condition": {"expected": True}, "reporter": "PERSON_A", "records": [
                {"comment_row": r["comment_row"], "run": 0, "status": "ok",
                 "labels": {**{k: r["expected_obj"].get(k, 0) for k in
                               ("not_discourse", "case_reference", "counter_speech", "uncertain")},
                            "judgments": [{**j, "flags": []} for j in r["expected_obj"].get("judgments", [])]},
                 "meta": {"pair_id": r["pair_id"], "register": r["register"]}} for r in rows]}
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
            stype = "comment_labels"
        else:
            primitive_failure("Unknown emit", f"emit must be comments or expected; got {emit!r}")
        primitive_success({"output_path": out, "semantic_type": stype, "data_category": "tabular",
                           "n_tests": len(rows), "n_pairs": len({r["pair_id"] for r in rows}),
                           "n_coded": sum(r["register"] == "coded" for r in rows)}, warnings=w)


if __name__ == "__main__":
    main()
