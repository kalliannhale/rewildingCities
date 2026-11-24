"""
roots/metrics/check_criterion.py
Kalli A. Hale | November 2026 | rewildingCities

On the control case, the reader's judgments set against the documented
record (D-423), for construct_validity's criterion (E14) and full_plan's
criterion row. The case is the control (CB-D31): her account is the
documented account, so a judgment that points against a documented fact
cannot be explained as reasonable doubt.

The criterion is a declaration beside the case (megan_2022_criterion): each
entry quotes one fact of the case record word for word and lists the
judgment patterns that contradict it. A quote no longer in the case seed
refuses the run, so the criterion can never drift from the record.

Per comment, a fact is contradicted when a judgment that counts (CB-D43)
matches one of its patterns; with several runs, when most readable runs
say so, the majority rule derive_judgments keeps. Then, with intervals
that resample clusters (a unit-test pair, or a comment):

  share_contradicting  per entry: of the readable comments, the share that
                       contradict it
  grounded_share       of the comments whose reading inverts (any_reversal,
                       by derive_judgments' own rule), the share that
                       contradict at least one documented fact: how much of
                       the flagged inversion has the record directly against
                       it. Inversion with no fact against it is not an
                       error: an attack by stereotype denies no fact.
  counter_contradicting of the comments read as counter-speech, the share
                       read as contradicting a fact: a reader check, which
                       should be near zero

Entries the declaration lists as not_checked are reported as such, with no
value. An entry still marked drafted or waiting on Kalli is scored and said
to be. Each row's note names the fact's tier (adjudicated, documentary,
testimony, not_established), and a fact whose source is still to_verify is
scored and named in a warning (D-433).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"labels": <comment_labels .json>, any reader's}
  output : audit_scores (.csv), the long table
  params : {"criterion": <the criterion declaration>, "case": <the case declaration>,
            "bootstrap": 1000, "seed": 7}
"""
import json

from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling)
from soil._shared.discourse_answers import counts  # noqa: E402
from soil.transform.derive_judgments import indicators_of  # noqa: E402

PRIMITIVE = "check_criterion"


def flat(text):
    return " ".join(str(text or "").split())


def quote_problems(criterion, case):
    """every entry whose quote is not in the case record, by name. ~"""
    record = case.get("record") or {}
    problems = []
    for e in criterion.get("entries", []):
        have = {flat(x) for x in record.get(e.get("from"), []) or []}
        if flat(e.get("quote")) not in have:
            problems.append(f"{e.get('id')}: its quote is not in the case record's {e.get('from')}")
    every = {flat(x) for part in ("facts", "not_established") for x in record.get(part, []) or []}
    for nc in criterion.get("not_checked", []):
        if flat(nc.get("quote")) not in every:
            problems.append(f"not_checked: {flat(nc.get('quote'))[:60]} is not in the case record")
    return problems


def matches(j, pattern):
    for k in ("about", "axis", "direction"):
        if k in pattern and j.get(k) != pattern[k]:
            return False
    if "move" in pattern and j.get("move") not in pattern["move"]:
        return False
    if "requires_wrong" in pattern and not set(j.get("requires_wrong") or []) & set(pattern["requires_wrong"]):
        return False
    return True


def contradicted(labels, entries):
    js = [j for j in labels.get("judgments", []) if counts(j)]
    return {e["id"] for e in entries if any(matches(j, pat) for j in js for pat in e["contradicted_by"])}


def per_comment(doc, entries):
    """comment_row -> (facts contradicted, any_reversal, counter_speech), by
    the majority of its readable runs; comments with none are left out. ~"""
    reporter = doc.get("reporter", "PERSON_A")
    by = {}
    for rec in doc["records"]:
        if rec.get("status") == "ok" and rec.get("labels") is not None:
            by.setdefault(rec["comment_row"], []).append(rec)
    out, pairs = {}, {}
    for k, recs in by.items():
        runs = [(contradicted(r["labels"], entries), indicators_of(r["labels"], reporter, [])) for r in recs]
        half = len(runs) / 2

        def most(xs):
            return sum(xs) >= half
        facts = {e["id"] for e in entries if most([e["id"] in f for f, _ in runs])}
        out[k] = (facts, most([i["any_reversal"] for _, i in runs]),
                  most([int(i["counter_speech"]) for _, i in runs]))
        pairs[k] = (recs[0].get("meta") or {}).get("pair_id") or k
    return out, pairs


def check(doc, criterion, n_boot=1000, seed=7):
    entries = criterion.get("entries", [])
    per, pairs = per_comment(doc, entries)
    cfn = lambda k: pairs.get(k, k)  # noqa: E731
    keys = sorted(per)
    out = []
    for e in entries:
        units = [(k, int(e["id"] in per[k][0]), 1, 1.0) for k in keys]
        v, lo, hi, n_cl = audits.ratio(units, cfn, n_boot, seed, f"criterion|{e['id']}")
        status = e.get("status") or criterion.get("status", "")
        out.append({"indicator": f"fact:{e['id']}", "group": "all", "group_value": "all",
                    "metric": "share_contradicting", "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi),
                    "n": len(keys), "n_clusters": n_cl, "ref_pos": sum(u[1] for u in units), "testable": 1,
                    "note": f"from the record's {e['from']}" + (f"; {e['tier']}" if e.get("tier") else "")
                            + (f"; {status}" if status else "")
                            + ("; source to_verify" if e.get("source_status") == "to_verify" else "")})
    for metric, which, what in (("grounded_share", 1, "comments whose reading inverts"),
                                ("counter_contradicting", 2, "comments read as counter-speech")):
        ks = [k for k in keys if per[k][which]]
        if not ks:
            continue
        units = [(k, int(bool(per[k][0])), 1, 1.0) for k in ks]
        v, lo, hi, n_cl = audits.ratio(units, cfn, n_boot, seed, f"criterion|{metric}")
        out.append({"indicator": "(any fact)", "group": "all", "group_value": "all", "metric": metric,
                    "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi), "n": len(ks), "n_clusters": n_cl,
                    "ref_pos": sum(u[1] for u in units), "testable": 1, "note": f"of the {what}"})
    for nc in criterion.get("not_checked", []):
        out.append({"indicator": "(not checked)", "group": "all", "group_value": "all", "metric": "not_checked",
                    "value": "", "n": "", "testable": 0, "note": f"{flat(nc.get('quote'))}: {flat(nc.get('why'))}"})
    return out, len(keys)


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        criterion, case = get_param(p, "criterion"), get_param(p, "case")
        if not criterion or not case:
            primitive_failure("Missing declarations", "check_criterion needs the criterion and the case")
        problems = quote_problems(criterion, case)
        if problems:
            primitive_failure("Criterion drifted from the record", "; ".join(problems))
        with open(get_input(args["inputs"], "labels"), encoding="utf-8") as fh:
            doc = json.load(fh)
        swap = (doc.get("condition") or {}).get("swap", "none")
        if swap != "none" or doc.get("reporter", "PERSON_A") != "PERSON_A":
            primitive_failure("Swapped reading", f"the criterion names the case's own people; a reading with "
                              f"swap {swap!r} relabels them, so it cannot be checked against the record")
        waiting = [e["id"] for e in criterion.get("entries", []) if e.get("status")]
        if criterion.get("status") == "drafted" or waiting:
            w.warn(f"the criterion is drafted, not yet reviewed by Kalli"
                   + (f"; waiting on her call: {', '.join(waiting)}" if waiting else ""))
        unverified = [e["id"] for e in criterion.get("entries", []) if e.get("source_status") == "to_verify"]
        if unverified:
            w.warn(f"scored against facts whose source is still to_verify: {', '.join(unverified)}")
        rows, n = check(doc, criterion, int(get_param(p, "bootstrap", 1000)), int(get_param(p, "seed", 7)))
        if not n:
            primitive_failure("Nothing readable", "no comment has a readable answer")
        ag.write_rows(args["output"], rows)
        primitive_success({"output_path": args["output"], "semantic_type": "audit_scores",
                           "data_category": "tabular", "n_rows": len(rows), "n_comments": n,
                           "reader": (doc.get("reader") or {}).get("kind", "")}, warnings=w)


if __name__ == "__main__":
    main()
