"""
soil/validate/parse_audit.py
Kalli A. Hale | November 2026 | rewildingCities

A model's raw answers -> a parse-audit sheet: a seeded sample of answers,
each shown beside what the parser read from it, for Kalli to judge row by
row (D-420). It answers format_and_parsing (E12) and Bean et al.'s
"validate the output parser". roots/metrics/score_parse_audit.py reads the
filled sheet back into rates.

WHAT IS JUDGED, per sampled answer:
  judgment        each judgment the parser read: matches the raw answer, or
                  was misread (a value, a person or a span read wrong)
  comment_flags   the four comment-level flags as read: matches, or misread
  anything_missed whether the raw answer holds a judgment the parser did
                  not read: none_missed, or missed
  status          for an answer recorded as a parse failure or a refusal:
                  status_right (there was no readable answer), or
                  status_wrong (an answer was there, and was lost)

THE SAMPLE is stratified by how the answer was recorded: ok_clean, ok_flagged
(a span flag, an unknown value or a checker note), parse_failure, refusal.
Each stratum is asked for the same share of n; a stratum that cannot fill
its share is taken whole, and the shortfall is reported, never topped up
from another stratum (the rule stratify_comments keeps). Every row carries
its stratum's weight, so the overall rates are weighted back. A request
failure has no raw answer to audit; it is counted and left out.

It shows a model's answers, so it is an audit sheet, never a coding sheet
(soil/_shared/audit_sheet.py), and it is written only from a model's
labels. A comment still held for a blind sheet is refused (D-417), the
same rule annotate_comments keeps.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"labels": <comment_labels .json> (a model's),
            "prompts": <annotation_prompts .json> (what the model was shown),
            "holds": <blind_holds .yml> (optional)}
  output : parse_audit_sheet (.xlsx)
  params : {"n": 40, "seed": 7}
"""
import hashlib
import json
import math
import random

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from soil._shared import audit_sheet, blind_holds  # noqa: E402
from soil._shared.discourse_answers import COMMENT_FLAGS  # noqa: E402

PRIMITIVE = "parse_audit"
KIND, VERSION = "parse_audit_sheet", "1"
STRATA = ("ok_clean", "ok_flagged", "parse_failure", "refusal")
VERDICTS = {"judgment": ["matches", "misread"],
            "comment_flags": ["matches", "misread"],
            "anything_missed": ["none_missed", "missed"],
            "status": ["status_right", "status_wrong"]}
COLUMNS = ["audit_row", "comment_row", "run", "stratum", "weight", "check", "shown", "raw", "parsed"]


def stratum_of(rec):
    if rec.get("status") == "ok":
        js = (rec.get("labels") or {}).get("judgments", [])
        return "ok_flagged" if rec.get("notes") or any(j.get("flags") for j in js) else "ok_clean"
    return rec.get("status")


def draw(records, n, seed):
    """the sample: {stratum: (size, taken records)}, and the request
    failures left out. ~"""
    by, failed = {}, 0
    for rec in records:
        s = stratum_of(rec)
        if s not in STRATA:
            failed += 1
            continue
        by.setdefault(s, []).append(rec)
    present = [s for s in STRATA if by.get(s)]
    if not present:
        return {}, failed
    quota = math.ceil(n / len(present))
    rng = random.Random(f"{seed}|parse_audit")
    out = {}
    for s in present:
        pool = sorted(by[s], key=lambda r: (r["comment_row"], r.get("run", 0)))
        take = pool if len(pool) <= quota else rng.sample(pool, quota)
        out[s] = (len(pool), sorted(take, key=lambda r: (r["comment_row"], r.get("run", 0))))
    return out, failed


def sheet_rows(sample, shown):
    from roots._shared.audits import judgment_text
    rows = []
    for s in STRATA:
        if s not in sample:
            continue
        size, taken = sample[s]
        weight = round(size / len(taken), 4)
        for rec in taken:
            base = {"comment_row": rec["comment_row"], "run": rec.get("run", 0), "stratum": s, "weight": weight,
                    "shown": shown.get(rec["comment_row"], ""), "raw": rec.get("raw") or ""}
            stem = f"{rec['comment_row']}.{rec.get('run', 0)}"
            if rec.get("status") != "ok":
                rows.append({**base, "audit_row": f"{stem}.status", "check": "status",
                             "parsed": f"recorded as {rec.get('status')}"})
                continue
            labels = rec.get("labels") or {}
            rows.append({**base, "audit_row": f"{stem}.flags", "check": "comment_flags",
                         "parsed": ", ".join(f"{k} {labels.get(k, 0)}" for k in COMMENT_FLAGS)})
            for i, j in enumerate(labels.get("judgments", []), 1):
                rows.append({**base, "audit_row": f"{stem}.j{i}", "check": "judgment", "parsed": judgment_text(j)})
            notes = "; ".join(rec.get("notes") or [])
            rows.append({**base, "audit_row": f"{stem}.missed", "check": "anything_missed",
                         "parsed": f"{len(labels.get('judgments', []))} judgment(s) read"
                                   + (f"; set aside by the checker: {notes}" if notes else "")})
    return rows


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        lpath = get_input(args["inputs"], "labels")
        with open(lpath, encoding="utf-8") as fh:
            doc = json.load(fh)
        with open(lpath, "rb") as fh:
            labels_hash = hashlib.sha256(fh.read()).hexdigest()[:12]
        if (doc.get("reader") or {}).get("kind") != "model":
            primitive_failure("Not a model's labels", "a parse audit checks how a model's raw answers were "
                              "read; a coding sheet's answers have no raw text to check")
        with open(get_input(args["inputs"], "prompts"), encoding="utf-8") as fh:
            prompts = json.load(fh)
        if prompts.get("system_hash") != doc.get("system_hash"):
            primitive_failure("Prompts do not match", f"the labels were read under system {doc.get('system_hash')}, "
                              f"the prompts are {prompts.get('system_hash')}")
        shown = {pr["comment_row"]: pr.get("shown", "") for pr in prompts["prompts"]}
        checks = {pr["comment_row"]: pr.get("text_check") for pr in prompts["prompts"]}
        holds_path = get_input(args["inputs"], "holds", required=False)
        if holds_path:
            held = blind_holds.held_checks(blind_holds.load(holds_path))
            hit = sorted(k for k, c in checks.items() if c in held)
            if hit:
                primitive_failure("Held for a blind sheet", f"{len(hit)} comment(s) are held for a blind sheet "
                                  f"that is not sealed (first: {', '.join(hit[:5])})")
        else:
            w.warn("no holds file was given, so no comment was checked against a blind sheet")
        n, seed = int(get_param(p, "n", 40)), int(get_param(p, "seed", 7))
        sample, failed = draw(doc["records"], n, seed)
        if not sample:
            primitive_failure("Nothing to audit", "no answer has raw text to check")
        if failed:
            w.info(f"{failed} request failure(s) have no raw answer and are left out")
        quota = math.ceil(n / len(sample))
        short = {s: quota - len(t) for s, (size, t) in sample.items() if len(t) < quota}
        if short:
            w.info(f"strata taken whole, short of their share of {quota}: {short}")
        rows = sheet_rows(sample, shown)
        facts = [("labels", lpath), ("labels_hash", labels_hash), ("model", doc.get("model")),
                 ("backend", doc.get("backend")), ("system_hash", doc.get("system_hash")),
                 ("n_asked", n), ("seed", seed),
                 ("strata", json.dumps({s: {"size": size, "taken": len(t)} for s, (size, t) in sample.items()})),
                 ("request_failures_left_out", failed),
                 ("how_to_judge", "Read raw beside parsed. judgment and comment_flags: matches, or misread. "
                                  "anything_missed: missed if the raw answer holds a judgment not read. status: "
                                  "status_wrong if a readable answer was lost. Never edit the grey columns.")]
        wb = audit_sheet.build(KIND, VERSION, COLUMNS, rows, VERDICTS, facts,
                               widths={"shown": 50, "raw": 60, "parsed": 60, "check": 16},
                               wrap=("shown", "raw", "parsed"))
        wb.save(args["output"])
        primitive_success({"output_path": args["output"], "semantic_type": KIND, "data_category": "tabular",
                           "n_answers": sum(len(t) for _, t in sample.values()), "n_rows": len(rows),
                           "strata": {s: len(t) for s, (_, t) in sample.items()}, "labels_hash": labels_hash},
                          warnings=w)


if __name__ == "__main__":
    main()
