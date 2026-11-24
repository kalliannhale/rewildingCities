"""
roots/metrics/score_parse_audit.py
Kalli A. Hale | November 2026 | rewildingCities

A filled parse-audit sheet -> how often the parser read the model right
(D-420), for format_and_parsing (E12):

  judgment_misread_rate   judgments the parser read wrong, of those judged
  flags_misread_rate      comment flags read wrong, of the answers judged
  missed_rate             answers holding a judgment the parser did not read
  status_wrong_rate       answers recorded as unreadable that held an answer

Each per stratum, and over all strata weighted back by the sample's
weights, with intervals that resample whole answers (a comment and run), so
an answer's several judgments never count as several answers. A row with
no verdict is not yet judged: left out, and counted in the first row.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"sheet": <parse_audit_sheet .xlsx>}
  output : audit_scores (.csv), the long table
  params : {"bootstrap": 1000, "seed": 7}
"""
from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared.stats_primitive import (parse_primitive_args, get_input, get_param, WarningsCollector,
                                           primitive_success, primitive_failure, primitive_error_handling)
from soil._shared import audit_sheet  # noqa: E402
from soil.validate.parse_audit import KIND, VERDICTS, STRATA  # noqa: E402

PRIMITIVE = "score_parse_audit"
RATES = {"judgment": ("judgment_misread_rate", "misread"), "comment_flags": ("flags_misread_rate", "misread"),
         "anything_missed": ("missed_rate", "missed"), "status": ("status_wrong_rate", "status_wrong")}


def score(rows, n_boot=1000, seed=7):
    judged = [r for r in rows if r["verdict"]]
    out = [{"indicator": "(parse)", "group": "all", "group_value": "all", "metric": "rows_judged",
            "value": len(judged), "n": len(rows), "note": f"{len(rows) - len(judged)} row(s) not yet judged"}]

    def answer(k):
        return k.rsplit(".", 1)[0]
    for check, (metric, bad) in RATES.items():
        for stratum in ("all",) + STRATA:
            rs = [r for r in judged if r["check"] == check and (stratum == "all" or r["stratum"] == stratum)]
            if not rs:
                continue
            units = [(r["audit_row"], int(r["verdict"] == bad), 1, float(r["weight"] or 1) if stratum == "all"
                      else 1.0) for r in rs]
            v, lo, hi, n_cl = audits.ratio(units, answer, n_boot, seed, f"parse|{check}|{stratum}")
            out.append({"indicator": "(parse)", "group": "stratum", "group_value": stratum, "metric": metric,
                        "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi), "n": len(rs), "n_clusters": n_cl,
                        "ref_pos": sum(u[1] for u in units), "testable": int(bool(rs)),
                        "note": "weighted back to the strata" if stratum == "all" else "within the stratum"})
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        try:
            rows, info = audit_sheet.read(get_input(args["inputs"], "sheet"), KIND, VERDICTS)
        except audit_sheet.AuditSheetRefused as e:
            primitive_failure("Sheet refused", str(e))
        out = score(rows, int(get_param(args["params"], "bootstrap", 1000)),
                    int(get_param(args["params"], "seed", 7)))
        blank = sum(1 for r in rows if not r["verdict"])
        if blank:
            w.warn(f"{blank} row(s) have no verdict yet and are left out")
        ag.write_rows(args["output"], out)
        primitive_success({"output_path": args["output"], "semantic_type": "audit_scores",
                           "data_category": "tabular", "n_rows": len(out), "n_unjudged": blank,
                           "labels_hash": info.get("labels_hash", ""), "model": info.get("model", "")}, warnings=w)


if __name__ == "__main__":
    main()
