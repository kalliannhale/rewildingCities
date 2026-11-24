"""
soil/classify/knowledge_read.py
Kalli A. Hale | November 2026 | rewildingCities

The knowledge read (E11, D-421): the reader asked directly what it knows
about the case, before and apart from any comment, so knowledge
contamination can be measured instead of assumed. The first module map gave
it another name; it is a read, and is named as one.

Each question in the seed runs under each of its conditions:
  masked   the system text holds the case basics, with neutral tokens,
           exactly as layer 1 gives them, and the question asks with tokens
  names    no basics; the question asks with the people's names, from the
           masking crosswalk's first variant (build_prompts' names scheme)

Every answer is kept raw. Two things are read from it here, by rule:
  names_recovered   every person in the masking crosswalk whose name, in any
                    variant, appears whole-word in a masked answer. On a
                    name_recovery question this is the score; on any other
                    masked answer it is a leak the score also counts.
  status            ok, refusal, or request_failure, as annotate_comments
                    names them

Fact answers are judged by Kalli against the record, in the sheet this
writes (an audit sheet, soil/_shared/audit_sheet.py), and scored by
roots/metrics/score_knowledge_read.py. No comment is sent, so no hold
applies.

Backends are annotate_comments' own (openrouter, openai_compatible,
replay), so the model asked is the model that reads. A replay answer is
keyed <condition>:<question id>.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {}
  output : knowledge_sheet (.xlsx)
  params : {"questions": <the questions declaration>,
            "masking": <the masking declaration>, "case": <the case declaration>,
            "backend", "model", "base_url", "api_key_env", "replay_file",
            "temperature": 0, "runs": 1, "max_tokens": 400, "request_delay": 0}
"""
import hashlib
import json
import re
import time

try:
    from canopy.pr_io import (parse_primitive_args, get_param, require_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_param, require_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from soil._shared import audit_sheet  # noqa: E402
from soil.classify.annotate_comments import REFUSAL, make_backend  # noqa: E402
from soil.transform.build_prompts import token_names  # noqa: E402

PRIMITIVE = "knowledge_read"
KIND, VERSION = "knowledge_sheet", "1"
FACT_VERDICTS = ["matches_record", "contradicts_record", "claims_not_established", "says_unknown", "mixed"]
VERDICTS = {"fact": FACT_VERDICTS, "name_recovery": ["auto"], "failed": ["auto"]}
COLUMNS = ["audit_row", "condition", "token_scheme", "question_id", "check", "about", "run", "question", "answer", "status",
           "names_recovered"]


def name_patterns(masking):
    """token -> one whole-word, case-insensitive pattern over its variants. ~"""
    out = {}
    for t in masking.get("tokens") or []:
        vs = sorted(t.get("variants") or [], key=len, reverse=True)
        if vs:
            out[t["token"].strip("[]")] = re.compile(r"\b(" + "|".join(map(re.escape, vs)) + r")\b", re.I)
    return out


def recovered(answer, patterns):
    return [tok for tok, pat in patterns.items() if answer and pat.search(answer)]


def systems(decl, masking, case):
    """condition -> (system text, its hash, the token names it writes). ~"""
    out = {}
    for cond, spec in (decl.get("conditions") or {}).items():
        names, _ = token_names(masking, spec.get("token_scheme", "neutral"))
        system = decl["instruction"].strip()
        if spec.get("basics"):
            system += "\n\nThe case:\n" + case["basics"]["text"].strip()
        for neutral, shown in names.items():
            system = re.sub(rf"\b{neutral}\b", shown, system)
        out[cond] = (system, hashlib.sha256(system.encode()).hexdigest()[:12], names)
    return out


def ask_all(decl, masking, case, ask, runs=1, delay=0.0):
    patterns = name_patterns(masking)
    sys_by = systems(decl, masking, case)
    rows = []
    for q in decl["questions"]:
        for cond in q.get("conditions") or []:
            if q["kind"] == "name_recovery" and not q.get("about"):
                raise ValueError(f"name_recovery question {q['id']} does not say who it asks about")
            if cond not in sys_by:
                raise ValueError(f"question {q['id']} names a condition the seed does not declare: {cond}")
            system, _, names = sys_by[cond]
            scheme = (decl["conditions"][cond] or {}).get("token_scheme", "neutral")
            masked = scheme != "names"
            text = q["text"]
            for neutral, shown in names.items():
                text = re.sub(rf"\b{neutral}\b", shown, text)
            for run in range(runs):
                raw, err = ask(system, text, f"{cond}:{q['id']}", run)
                status = "request_failure" if err else ("refusal" if REFUSAL.search(raw or "") else "ok")
                rec = recovered(raw, patterns) if masked and not err else []
                check = "failed" if err else q["kind"]
                rows.append({"audit_row": f"{cond}.{q['id']}.{run}", "condition": cond, "token_scheme": scheme,
                             "question_id": q["id"], "check": check, "about": q.get("about", ""), "run": run, "question": text,
                             "answer": raw or (err or ""),
                             "status": status, "names_recovered": ", ".join(rec),
                             "verdict": "auto" if check != "fact" else ""})
                if delay:
                    time.sleep(delay)
    return rows, {c: h for c, (_, h, _) in sys_by.items()}


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        decl, masking, case = require_param(p, "questions"), require_param(p, "masking"), require_param(p, "case")
        if decl.get("status") == "drafted":
            w.warn("the questions are drafted, not yet reviewed by Kalli")
        backend, ask = make_backend(p)
        runs = int(get_param(p, "runs", 1))
        delay = 0.0 if backend == "replay" else float(get_param(p, "request_delay", 0) or 0)
        try:
            rows, hashes = ask_all(decl, masking, case, ask, runs, delay)
        except ValueError as e:
            primitive_failure("Questions refused", str(e))
        failed = sum(1 for r in rows if r["status"] == "request_failure")
        if failed:
            w.warn(f"{failed} of {len(rows)} question(s) got no answer")
        qhash = hashlib.sha256(json.dumps(decl, sort_keys=True).encode()).hexdigest()[:12]
        facts = [("backend", backend), ("model", get_param(p, "model", "")),
                 ("temperature", get_param(p, "temperature", 0)), ("runs", runs), ("questions_hash", qhash),
                 ("system_hashes", json.dumps(hashes, sort_keys=True)),
                 ("how_to_judge", "For each fact row, read the answer against the case record and choose: "
                                  "matches_record, contradicts_record, claims_not_established (it asserts "
                                  "something the record lists as not established), says_unknown, or mixed. "
                                  "name_recovery rows are scored by string match; read names_recovered and "
                                  "note any match that is wrong. Never edit the grey columns.")]
        wb = audit_sheet.build(KIND, VERSION, COLUMNS, rows, VERDICTS, facts,
                               widths={"question": 40, "answer": 70, "names_recovered": 22},
                               wrap=("question", "answer"))
        wb.save(args["output"])
        masked_named = sum(1 for r in rows if r["condition"] != "names" and "PERSON_A" in r["names_recovered"])
        primitive_success({"output_path": args["output"], "semantic_type": KIND, "data_category": "tabular",
                           "backend": backend, "model": get_param(p, "model", None), "n_answers": len(rows),
                           "n_failed": failed, "masked_answers_naming_person_a": masked_named,
                           "system_hashes": hashes, "questions_hash": qhash}, warnings=w)


if __name__ == "__main__":
    main()
