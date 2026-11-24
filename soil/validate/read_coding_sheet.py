"""
soil/validate/read_coding_sheet.py
Kalli A. Hale | November 2026 | rewildingCities

A coding sheet a human filled in (Google Sheets, downloaded as .xlsx) ->
either the comments it holds, or the human's answers in the exact shape a
model's answers take (D-411).

Every judgment row passes through soil/_shared/discourse_answers.py, the
checker the model's answers pass through, against the comment's own text.
The two readers differ in one thing, on purpose: when the model names a
value the codebook does not list, that is data, kept and flagged; when the
coder does, it is a typo, and the sheet is refused with every bad cell named
by its address, so it is fixed where it was made and never becomes data.

Refused, all at once:
  ~ a value not in the codebook, in any column
  ~ evidence that is empty, not in the comment, or over 15 words (CB-D43)
  ~ a judgment on a comment row the sheet does not hold
  ~ a judgment or a flag on a comment whose status is blank
  ~ a comment whose text was edited (its text_check no longer matches)
  ~ a comment row written twice

What travels with the answers, so the blindness rule can be enforced from
the receipts (evaluate_llm_reader): the sheet's hash, when it was read, the
hash of the comments it was written from, the coder, the pass, whether it
was blind, and how many comments are coded against only drafted. Only
comments with a status are answers; a blank status is a comment not yet
coded, and is left out, never read as "no judgments".

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"sheet": <coding_sheet or discourse_unit_tests .xlsx>}
  output : masked_comments (.csv) when emit is comments;
           comment_labels (.json) when emit is labels
  params : {"modules": {axes, structures, moves, output_schema},
            "emit": "comments" | "labels"}
"""
import csv
import hashlib
import json
from datetime import datetime, timezone

from openpyxl import load_workbook

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

from soil._shared.discourse_answers import AXES, PERSONS, COMMENT_FLAGS, check_answer, vocabulary  # noqa: E402
from soil._shared.coding_sheet import (COMMENTS, JUDGMENTS, INFO, STATUSES, AAE_VALUES, FLAG_VALUES,  # noqa: E402
                                       JUDGMENT_COLUMNS, FLAG_TO_COLUMN, THREAD_COLUMNS, SHEET_KIND,
                                       cell_text, split_judgment, split_list, text_check)
from openpyxl.utils import get_column_letter  # noqa: E402

PRIMITIVE = "read_coding_sheet"
CODER_KEYS = set(COMMENT_FLAGS) | {"aae", "status", "notes", "text_check"}


class SheetRefused(ValueError):
    def __init__(self, problems):
        self.problems = problems
        super().__init__(f"{len(problems)} problem(s) in the sheet:\n  " + "\n  ".join(problems[:200]))


def _table(ws):
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], []
    head = [cell_text(h) for h in rows[0]]
    return head, [[cell_text(v) for v in r] for r in rows[1:]]


def read_workbook(path, modules):
    """the sheet -> (comments, labels doc, info), or SheetRefused naming every
    problem. comments are dicts; the labels doc is shaped like a model's. ~"""
    vocab = vocabulary(modules)
    wb = load_workbook(path, data_only=True)
    missing = [t for t in (COMMENTS, JUDGMENTS, INFO) if t not in wb.sheetnames]
    if missing:
        raise SheetRefused([f"the sheet has no {t} tab" for t in missing])
    info = {cell_text(r[0]): cell_text(r[1]) for r in wb[INFO].iter_rows(values_only=True) if r and r[0]}
    problems = []
    if info.get("sheet_kind") != SHEET_KIND:
        problems.append(f"{INFO}: this is not a discourse coding sheet")

    head, body = _table(wb[COMMENTS])
    need = ["comment_row", "text", "text_check", "status"] + list(COMMENT_FLAGS)
    gone = [c for c in need if c not in head]
    if gone:
        raise SheetRefused([f"{COMMENTS}: the column {c} is missing" for c in gone])
    at = {k: i for i, k in enumerate(head)}
    letter = {k: get_column_letter(i + 1) for i, k in enumerate(head)}
    comments, seen = {}, set()
    for n, vals in enumerate(body, 2):
        r = dict(zip(head, vals + [""] * (len(head) - len(vals))))
        key = r["comment_row"]
        if not key:
            continue
        if key in seen:
            problems.append(f"{COMMENTS}!A{n}: {key} is written twice")
            continue
        seen.add(key)
        if text_check(r["text"]) != r["text_check"]:
            problems.append(f"{COMMENTS}!{letter['text']}{n}: the text of {key} was changed")
        if r["status"] and r["status"] not in STATUSES:
            problems.append(f"{COMMENTS}!{letter['status']}{n}: status {r['status']!r} is not drafted or coded")
        for k in COMMENT_FLAGS:
            if r[k] and r[k] not in FLAG_VALUES:
                problems.append(f"{COMMENTS}!{letter[k]}{n}: {k} must be 0 or 1, not {r[k]!r}")
            elif r[k] == "1" and not r["status"]:
                problems.append(f"{COMMENTS}!{letter[k]}{n}: {key} has a flag but no status")
        if "aae" in at and r["aae"] and r["aae"] not in AAE_VALUES:
            problems.append(f"{COMMENTS}!{letter['aae']}{n}: aae must be yes, no or unsure")
        comments[key] = {"row": n, **r}

    jhead, jbody = _table(wb[JUDGMENTS])
    gone = [c for c in JUDGMENT_COLUMNS if c not in jhead]
    if gone:
        raise SheetRefused([f"{JUDGMENTS}: the column {c} is missing" for c in gone])
    jl = {k: get_column_letter(jhead.index(k) + 1) for k in JUDGMENT_COLUMNS}
    judged = {}
    for n, vals in enumerate(jbody, 2):
        j = dict(zip(jhead, vals + [""] * (len(jhead) - len(vals))))
        if not any(j.get(k) for k in JUDGMENT_COLUMNS):
            continue
        key = j["comment_row"]
        if key not in comments:
            problems.append(f"{JUDGMENTS}!{jl['comment_row']}{n}: {key or 'a blank row key'} is not a comment in this sheet")
            continue
        if not comments[key]["status"]:
            problems.append(f"{JUDGMENTS}!{jl['comment_row']}{n}: {key} has a judgment but no status")
        if j["about"] not in PERSONS:
            problems.append(f"{JUDGMENTS}!{jl['about']}{n}: about must be one of {', '.join(PERSONS)}")
            continue
        pair = split_judgment(j["judgment"])
        if not pair or pair[0] not in AXES or pair[1] not in AXES[pair[0]]:
            problems.append(f"{JUDGMENTS}!{jl['judgment']}{n}: {j['judgment']!r} is not a judgment in the codebook")
            continue
        obj = {"judgments": [{"about": j["about"], "axis": pair[0], "direction": pair[1],
                              "structures": split_list(j["structures"]), "move": j["move"] or None,
                              "stereotype": j["stereotype"] or None,
                              "requires_wrong": split_list(j["requires_wrong"]), "evidence": j["evidence"]}]}
        labels, notes = check_answer(obj, vocab, None, shown=comments[key]["text"])
        for note in notes:
            problems.append(f"{JUDGMENTS}!A{n}: {note}")
        for got in labels["judgments"]:
            for flag in got["flags"]:
                problems.append(f"{JUDGMENTS}!{jl[FLAG_TO_COLUMN[flag]]}{n}: {flag.replace('_', ' ')}")
            judged.setdefault(key, []).append(got)
    if problems:
        raise SheetRefused(problems)

    carried = [k for k in head if k not in CODER_KEYS and k not in ("comment_row", "text")]
    rows, records = [], []
    n_coded = n_drafted = 0
    for key, c in comments.items():
        row = {"comment_row": key, "text": c["text"], "is_reply": c.get("is_reply") or "0",
               "parent_row": c.get("parent_row", "")}
        row.update({k: c[k] for k in carried if k not in THREAD_COLUMNS})
        rows.append(row)
        if not c["status"]:
            continue
        n_coded += c["status"] == "coded"
        n_drafted += c["status"] == "drafted"
        labels = {k: int(c[k] == "1") for k in COMMENT_FLAGS}
        labels["judgments"] = judged.get(key, [])
        meta = {k: c[k] for k in carried if k not in THREAD_COLUMNS and c[k]}
        meta["coding_status"] = c["status"]
        if c.get("aae"):
            meta["aae"] = c["aae"]
        records.append({"comment_row": key, "run": 0, "status": "ok", "raw": None,
                        "labels": labels, "meta": meta})
    kind = "human" if not n_drafted else ("constructed" if not n_coded else "mixed")
    doc = {"condition": {"reader": "human"},
           "reader": {"kind": kind, "coder": info.get("coder", ""), "pass": info.get("pass", ""),
                      "blind": info.get("blind") == "yes", "n_coded": n_coded, "n_drafted": n_drafted,
                      "source_hash": info.get("source_hash", ""), "texts_hash": info.get("texts_hash", ""),
                      "prefill_reader": info.get("prefill_reader", "")},
           "reporter": info.get("reporter") or "PERSON_A", "vocab": vocab, "records": records}
    return rows, doc, info


def file_hash(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        src = get_input(args["inputs"], "sheet")
        emit = require_param(p, "emit")
        if emit not in ("comments", "labels"):
            primitive_failure("Unknown emit", f"emit must be comments or labels; got {emit!r}")
        try:
            rows, doc, info = read_workbook(src, require_param(p, "modules"))
        except SheetRefused as e:
            primitive_failure("Sheet refused", str(e))
        sheet_hash = file_hash(src)
        read_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        out = args["output"]
        if emit == "comments":
            fields = []
            for r in rows:
                fields += [k for k in r if k not in fields]
            with open(out, "w", newline="", encoding="utf-8") as fh:
                wr = csv.DictWriter(fh, fieldnames=fields, restval="")
                wr.writeheader()
                wr.writerows(rows)
            stype, extra = "masked_comments", {"n_comments": len(rows)}
        else:
            doc["reader"].update(sheet_hash=sheet_hash, read_at=read_at)
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
            stype = "comment_labels"
            uncoded = len(rows) - len(doc["records"])
            if uncoded:
                w.info(f"{uncoded} comment(s) have no status yet; they are not coded and are left out")
            if doc["reader"]["n_drafted"]:
                w.warn(f"{doc['reader']['n_drafted']} comment(s) are drafted, not yet confirmed by the coder")
            extra = {"n_records": len(doc["records"]), "n_uncoded": uncoded,
                     "reader_kind": doc["reader"]["kind"], "n_coded": doc["reader"]["n_coded"],
                     "n_drafted": doc["reader"]["n_drafted"]}
        primitive_success({"output_path": out, "semantic_type": stype, "data_category": "tabular",
                           "sheet_hash": sheet_hash, "read_at": read_at,
                           "source_hash": info.get("source_hash", ""), "coder": info.get("coder", ""),
                           "pass": info.get("pass", ""), "blind": info.get("blind") == "yes", **extra},
                          warnings=w)


if __name__ == "__main__":
    main()
