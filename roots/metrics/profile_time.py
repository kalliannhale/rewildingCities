"""
roots/metrics/profile_time.py
Kalli A. Hale | November 2026 | rewildingCities

A reading of a corpus -> its indicators over time (group 5, D-430), for
temporal_profile and the curiosity temporal_dynamics: window by window,
era by era, and before against after each dated event, across every
section or within each one. Descriptive: the model's gamma is the
estimate; this is what anyone can read off the counts.

THE TIME COMES FROM THE MASKED COMMENTS. window_comments and mark_events
write window_index, era and after_<event>; mask_comments carries them
(D-414). An exact timestamp never travels, so nothing here can place a
comment closer than its window.

BEFORE AND AFTER. For each event, the weighted share of comments after it
minus the share before it, with an interval over resampled comments. A
comment on the event's own day is in neither side (D-413: its flag is
blank), so the contrast is a clean before against a clean after.

SMALL CELLS. A bucket with fewer than min_comments comments has its count
reported and its shares left out, as in profile_sections. Floor 5.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"grid": <judgment_grid>, "comments": <masked_comments>}
  output : temporal_profile (.csv), a long table: section_id, by, bucket,
           quantity, value, lo, hi, n, note
  params : {"indicators": null (the headline), "by": ["window_index",
            "era"], "events": null (every after_ column carried),
            "within_sections": false, "min_comments": 10,
            "bootstrap": 1000, "seed": 7}
"""
import csv

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared import measurement as ms

PRIMITIVE = "profile_time"
FIELDS = ["section_id", "by", "bucket", "quantity", "value", "lo", "hi", "n", "note"]
FLOOR = 5


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def weight_of(r):
    return float(r["weight"]) if not ms.blank(r.get("weight")) else 1.0


def bucket_order(v):
    try:
        return (0, float(v), "")
    except ValueError:
        return (1, 0.0, v)


def shares(sec, by, bucket, rows, indicators, n_boot, seed):
    out = []
    for col in indicators:
        units = [(r["comment_row"], ag.as_bit(r[col]), 1, weight_of(r)) for r in rows if not ms.blank(r.get(col))]
        if not units:
            continue
        v, lo, hi, n = audits.ratio(units, lambda k: k, n_boot, seed, f"time|{sec}|{by}|{bucket}|{col}")
        out.append({"section_id": sec, "by": by, "bucket": bucket, "quantity": f"share__{col}", "value": ag.r3(v),
                    "lo": ag.r3(lo), "hi": ag.r3(hi), "n": n, "note": "weighted share, 95% interval"})
    return out


def contrast(sec, event, rows, indicators, n_boot, seed, min_n):
    flag = f"after_{event}"
    out = []
    sides = {k: [r for r in rows if str(r.get(flag, "")).strip() in vals] for k, vals in
             (("after", ("1", "1.0")), ("before", ("0", "0.0")))}
    n_day = len(rows) - len(sides["after"]) - len(sides["before"])
    if min(len(sides["after"]), len(sides["before"])) < min_n:
        return [{"section_id": sec, "by": "event", "bucket": event, "quantity": "n_before_after",
                 "value": f"{len(sides['before'])}/{len(sides['after'])}", "n": len(rows),
                 "note": f"a side under {min_n} comments: no contrast"}]
    for col in indicators:
        keyed = {r["comment_row"]: (ag.as_bit(r[col]), weight_of(r), str(r[flag]).strip() in ("1", "1.0"))
                 for r in sides["after"] + sides["before"] if not ms.blank(r.get(col))}
        order = sorted(keyed)
        members = {k: [k] for k in order}

        def stat(keys):
            num = {True: 0.0, False: 0.0}
            den = {True: 0.0, False: 0.0}
            for k in keys:
                y, w, after = keyed[k]
                num[after] += w * y
                den[after] += w
            if not den[True] or not den[False]:
                return None
            return num[True] / den[True] - num[False] / den[False]
        v, lo, hi = audits.resampled(order, members, stat, n_boot, seed, f"time|{sec}|contrast|{event}|{col}")
        out.append({"section_id": sec, "by": "event", "bucket": event, "quantity": f"after_minus_before__{col}",
                    "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi), "n": len(order),
                    "note": f"weighted share after minus before; {n_day} comment(s) on the day left out"})
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        grid = read_csv(get_input(args["inputs"], "grid"))
        if not grid:
            primitive_failure("Empty input", "the grid holds no rows")
        if "meta_simulated" in grid[0]:
            primitive_failure("A simulated grid", "profiles describe readings of real sections, never simulations")
        try:
            rows = ms.join_comments(grid, read_csv(get_input(args["inputs"], "comments")))
        except ValueError as e:
            primitive_failure("Join refused", str(e))
        min_n = int(get_param(p, "min_comments", 10))
        if min_n < FLOOR:
            primitive_failure("Floor too low", f"min_comments cannot go below {FLOOR}")
        by_fields = [b for b in get_param(p, "by", ["window_index", "era"]) if b in rows[0]]
        asked_events = get_param(p, "events")
        carried = [c[6:] for c in rows[0] if c.startswith("after_")]
        events = [e for e in (asked_events or carried) if e in carried]
        if asked_events and len(events) < len(asked_events):
            w.warn(f"not carried: {', '.join(e for e in asked_events if e not in carried)}")
        if not by_fields and not events:
            primitive_failure("No time", "the masked comments carry no window_index, era or after_ column: carry "
                                         "them through mask_comments")
        indicators = [c for c in (get_param(p, "indicators") or audits.HEADLINE) if c in rows[0]]
        n_boot, seed = int(get_param(p, "bootstrap", 1000)), int(get_param(p, "seed", 7))
        groups = [("all", rows)]
        if get_param(p, "within_sections", False):
            if "section_id" not in rows[0]:
                primitive_failure("No sections", "within_sections needs section_id carried")
            by_sec = {}
            for r in rows:
                by_sec.setdefault(str(r["section_id"]), []).append(r)
            groups += sorted(by_sec.items())
        out, small = [], 0
        for sec, members in groups:
            for b in by_fields:
                buckets = {}
                for r in members:
                    v = str(r.get(b, "")).strip()
                    if v:
                        buckets.setdefault(v, []).append(r)
                for v in sorted(buckets, key=bucket_order):
                    rs = buckets[v]
                    out.append({"section_id": sec, "by": b, "bucket": v, "quantity": "n_comments",
                                "value": len(rs), "n": len(rs), "note": ""})
                    if len(rs) < min_n:
                        small += 1
                        out[-1]["note"] = f"under {min_n} comments: shares left out"
                        continue
                    out += shares(sec, b, v, rs, indicators, n_boot, seed)
            for e in events:
                out += contrast(sec, e, members, indicators, n_boot, seed, min_n)
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
            wr.writeheader()
            wr.writerows(out)
        primitive_success({"output_path": args["output"], "semantic_type": "temporal_profile",
                           "data_category": "tabular", "by": by_fields, "events": events,
                           "n_small_buckets": small, "n_rows": len(out)}, warnings=w)


if __name__ == "__main__":
    main()
