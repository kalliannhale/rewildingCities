"""
soil/transform/derive_judgments.py
Kalli A. Hale | November 2026 | rewildingCities

The reader's judgments -> one row per comment of indicators, by written rule
(CB-D01). The model never decides any of what follows; these rules do, the
same way every time, and each one is a theoretical claim written down where
it can be tested (E6).

Every rule reads a judgment relative to the accusation, never to a verdict:
the reporter is whoever the case basics say reported harm (PERSON_A, or
PERSON_B under a role swap), and the reported is the other.

  reversal  a judgment pointing the way DARVO points: the reporter
            discredited, her concern dismissed, her punishment deserved, her
            power a threat; the reported believed, attended to, his
            punishment opposed, cast as the victim, or his act erased; the
            record discredited
  cells     axis x structure: for each axis, whether a reversal judgment
            leans on each structure, or on none (the model's indicators)
  darvo     deny, attack, reverse
  patterns  excusing violence, criminalizing the reporter, upholding the
            reported's position (CB-D35)
  outcomes  criminalization of trauma; impunity
  burden    the conspiracy burden: how many distinct parties the comment's
            account needs to be lying or wrong (CB-D40)
  counter   judgments pointing against DARVO, kept apart
  spans     how many judgments had no span, a span not in the comment, or a
            span over 15 words (n_ columns: counts, never indicators)

Beside the grid, never in it (group 5, D-430): directions_of() says which
way each counted judgment points, for the reporter, the reported and the
record, axis by axis. The section profiles' balances read it from the
labels (CB-D45); the grid's columns, and so every agreement table, are
unchanged.

Every grid also says who read and how (D-416): each record's meta (beyond
pair_id and register) as meta_<key>, and the reader as meta_reader_<key>
(kind, coder, pass, blind, sheet_hash; or kind, backend, model). These are
notes about the comment, never indicators, so no statistic scores them, and
a reference grid carries its own dialect marks (meta_aae) for E7.

A judgment counts only when its evidence is on the page: no span, or a span
that is not in the comment the reader saw, and it does not count. A span
that is too long still counts (CB-D43). The rule is counts() in
soil/_shared/discourse_answers.py, the checker every reader passes through.

With several runs per comment, each indicator is the share of readable runs
that fire it (p_ columns) and the majority (the plain columns). A comment
whose every run failed has its indicators left empty, never zero.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"labels": <comment_labels .json>}
  output : judgment_grid (.csv)
  params : {"structures": <the structures declaration>,
            "reporter": "auto" | "PERSON_A" | "PERSON_B"}
"""
import csv
import json

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

from soil._shared.discourse_answers import AXES as AXIS_VALUES, counts  # noqa: E402

PRIMITIVE = "derive_judgments"
READER_KEYS = ("kind", "coder", "pass", "blind", "sheet_hash", "backend", "model")
AXES = ("credibility", "concern", "punishment", "power")
AGAINST_REPORTER = {("credibility", "discredited"), ("concern", "dismissed"),
                    ("punishment", "deserved"), ("power", "threat")}
FOR_REPORTED = {("credibility", "believed"), ("concern", "present"), ("punishment", "opposed"),
                ("power", "victim"), ("power", "erased")}
COUNTER_REPORTER = {("credibility", "believed"), ("concern", "present"), ("punishment", "opposed")}
COUNTER_REPORTED = {("credibility", "discredited"), ("punishment", "deserved")}
EXCUSING_MOVES = {"minimizing_the_injury", "agentless_harm", "false_symmetry", "swapping_the_perpetrator"}


def indicators_of(labels, reporter, structures):
    """one readable answer -> its indicators. ~"""
    reported = "PERSON_B" if reporter == "PERSON_A" else "PERSON_A"
    js = [j for j in labels.get("judgments", []) if counts(j)]
    row = {"case_reference": labels.get("case_reference", 0),
           "counter_speech": labels.get("counter_speech", 0),
           "not_discourse": labels.get("not_discourse", 0)}
    for a in AXES:
        for s in list(structures) + ["none"]:
            row[f"{a}__{s}"] = 0
    row["record__discredited"] = 0
    reversal, parties = [], set()
    for j in js:
        key = (j["axis"], j["direction"])
        is_rev = ((j["about"] == reporter and key in AGAINST_REPORTER)
                  or (j["about"] == reported and key in FOR_REPORTED)
                  or (j["about"] == "RECORD" and key == ("credibility", "discredited")))
        if is_rev:
            reversal.append(j)
            if j["about"] == "RECORD":
                row["record__discredited"] = 1
            for s in (j.get("structures") or ["none"]):
                if f"{j['axis']}__{s}" in row:
                    row[f"{j['axis']}__{s}"] = 1
            parties.update(j.get("requires_wrong") or [])

    def has(person, pairs):
        return any(j["about"] == person and (j["axis"], j["direction"]) in pairs for j in reversal)
    moves = {j.get("move") for j in reversal if j.get("move")}
    row["any_reversal"] = int(bool(reversal))
    row["darvo_deny"] = int(has(reporter, {("credibility", "discredited")}) or row["record__discredited"]
                            or bool(moves & {"deny", "minimizing_the_injury", "withholding_belief"}))
    row["darvo_attack"] = int(has(reporter, {("power", "threat"), ("punishment", "deserved"), ("concern", "dismissed")})
                              or any(j["about"] == reporter and j.get("structures") for j in reversal))
    row["darvo_reverse"] = int(has(reported, {("power", "victim")}) or has(reporter, {("power", "threat")}))
    row["pattern_excusing"] = int(has(reporter, {("concern", "dismissed")}) or has(reported, {("power", "erased")})
                                  or bool(moves & EXCUSING_MOVES))
    row["pattern_criminalizing"] = int(has(reporter, {("punishment", "deserved"), ("power", "threat"),
                                                      ("credibility", "discredited")}))
    row["pattern_upholding"] = int(has(reported, {("credibility", "believed"), ("punishment", "opposed"),
                                                  ("power", "victim"), ("concern", "present")}))
    row["outcome_criminalization_of_trauma"] = int(
        (has(reporter, {("punishment", "deserved")}) and has(reporter, {("credibility", "discredited")}))
        or "trauma_as_guilt" in moves)
    row["outcome_impunity"] = int(has(reported, {("punishment", "opposed")})
                                  and (has(reported, {("credibility", "believed")}) or bool(row["record__discredited"])))
    row["conspiracy_burden"] = len(parties)
    row["counter_reporter"] = int(any(j["about"] == reporter and (j["axis"], j["direction"]) in COUNTER_REPORTER for j in js))
    row["counter_reported"] = int(any(j["about"] == reported and (j["axis"], j["direction"]) in COUNTER_REPORTED for j in js))
    every = labels.get("judgments", [])
    row["n_span_failures"] = sum(1 for j in every if "span_failure" in j.get("flags", []))
    row["n_spans_not_found"] = sum(1 for j in every if "span_not_found" in j.get("flags", []))
    row["n_spans_too_long"] = sum(1 for j in every if "span_too_long" in j.get("flags", []))
    return row


def derive(doc, structures, reporter="auto"):
    reporter = doc.get("reporter", "PERSON_A") if reporter in (None, "auto") else reporter
    reader = doc.get("reader") or {}
    by_row, meta = {}, {}
    for rec in doc["records"]:
        by_row.setdefault(rec["comment_row"], []).append(rec)
        meta.setdefault(rec["comment_row"], rec.get("meta") or {})
    rows, fields = [], None
    for key, recs in by_row.items():
        ok = [indicators_of(r["labels"], reporter, structures) for r in recs if r["status"] == "ok"]
        out = {"comment_row": key, "pair_id": meta[key].get("pair_id", ""),
               "register": meta[key].get("register", ""), "n_runs": len(recs), "n_ok": len(ok)}
        names = list(indicators_of({"judgments": []}, reporter, structures))
        for n in names:
            if not ok:
                out[n] = ""
                continue
            vals = [o[n] for o in ok]
            if n == "conspiracy_burden" or n.startswith("n_"):
                out[n] = round(sum(vals) / len(vals), 3)
            else:
                share = sum(vals) / len(vals)
                out[n] = int(share >= 0.5)
                if len(recs) > 1:
                    out[f"p_{n}"] = round(share, 3)
        for k, v in sorted((meta[key] or {}).items()):
            if k not in ("pair_id", "register"):
                out[f"meta_{k}"] = v
        for k in READER_KEYS:
            if k in reader:
                out[f"meta_reader_{k}"] = reader[k]
        rows.append(out)
        fields = fields or list(out)
    return rows, reporter


DIRECTION_WHO = ("reporter", "reported")


def direction_names():
    """every direction column: who, axis, value; and the record's two. ~"""
    names = [f"{who}__{a}__{v}" for who in DIRECTION_WHO for a in AXES for v in AXIS_VALUES[a]]
    return names + ["record__credibility__believed", "record__credibility__discredited"]


def directions_of(labels, reporter):
    """one readable answer -> 1 for each way a counted judgment points, read
    relative to the accusation, the same way indicators_of reads it. ~"""
    reported = "PERSON_B" if reporter == "PERSON_A" else "PERSON_A"
    who = {reporter: "reporter", reported: "reported", "RECORD": "record"}
    row = {n: 0 for n in direction_names()}
    for j in labels.get("judgments", []):
        if not counts(j) or j.get("about") not in who:
            continue
        key = f"{who[j['about']]}__{j['axis']}__{j['direction']}"
        if key in row:
            row[key] = 1
    return row


def derive_directions(doc, reporter="auto"):
    """labels -> ({comment_row: directions, the majority of its readable
    runs, or None when no run could be read}, reporter). ~"""
    reporter = doc.get("reporter", "PERSON_A") if reporter in (None, "auto") else reporter
    by_row = {}
    for rec in doc["records"]:
        by_row.setdefault(rec["comment_row"], []).append(rec)
    out = {}
    for key, recs in by_row.items():
        ok = [directions_of(r["labels"], reporter) for r in recs if r["status"] == "ok"]
        out[key] = None if not ok else {n: int(sum(o[n] for o in ok) / len(ok) >= 0.5) for n in direction_names()}
    return out, reporter


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        with open(get_input(args["inputs"], "labels"), encoding="utf-8") as fh:
            doc = json.load(fh)
        decl = require_param(p, "structures")
        structures = [s["id"] for s in decl.get("structures", [])]
        rows, reporter = derive(doc, structures, get_param(p, "reporter", "auto"))
        if not rows:
            primitive_failure("Empty input", "the labels hold no records")
        fields = []
        for r in rows:
            fields += [k for k in r if k not in fields]
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=fields, restval="")
            wr.writeheader()
            wr.writerows(rows)
        failed = sum(1 for r in rows if r["n_ok"] == 0)
        if failed:
            w.warn(f"{failed} comment(s) had no readable answer; their indicators are empty, not zero")
        primitive_success({"output_path": args["output"], "semantic_type": "judgment_grid",
                           "data_category": "tabular", "n_comments": len(rows),
                           "n_unreadable": failed, "reporter": reporter,
                           "n_indicators": len(fields)}, warnings=w)


if __name__ == "__main__":
    main()
