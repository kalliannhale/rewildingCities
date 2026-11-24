"""
soil/validate/mark_events.py
Kalli A. Hale | November 2026 | rewildingCities

A windowed comment corpus + the case's dated events -> each comment placed
in time relative to every event (D-413).

WHY ONE ERA, NOT SIX FLAGS. The events happen in order (the shooting, the
verdict, the sentence, the appeal, the defamation verdict, the denial of
review), so where a comment falls against all of them is one fact: which
interval it is in. `era` names it, and a stratified draw can then cut by
window and era together without multiplying strata.

    before_shooting  on_shooting  since_shooting  on_verdict  since_verdict ...

WHY THE DAY OF AN EVENT IS ITS OWN ERA. A comment posted on the day of the
verdict may come before or after it was read, and the day is local while a
YouTube timestamp is UTC. So each event's day, in the event's own timezone,
is its own era (on_<event>), and each per-event flag is blank on that day:

  after_<event>   1 after the event's day, 0 before it, blank on it

γ then compares a clean before with a clean after, and the event days can be
put back as a check on how much the cutoff matters. Nothing here moves a
comment; it only says where each one sits.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"corpus": <comment_corpus .csv>, windowed or not}
  output : comment_corpus (.csv) ~ adds era and after_<event> per event
  params : {"events": <the case's events declaration>}
"""
import csv
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    from canopy.pr_io import (parse_primitive_args, get_input, require_param,
                              WarningsCollector, primitive_success,
                              primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, require_param,
                       WarningsCollector, primitive_success,
                       primitive_failure, primitive_error_handling)

PRIMITIVE = "mark_events"
STATUSES = ("sourced", "to_verify")


def read_events(decl):
    """a declaration -> its events in date order, each with a parsed day and
    zone. refuses what would make a placement a guess. ~"""
    events, seen = [], set()
    for e in decl.get("events") or []:
        eid = e.get("id")
        if not eid or eid in seen:
            raise ValueError(f"every event needs its own id; {eid!r} is missing or repeated")
        seen.add(eid)
        try:
            day = date.fromisoformat(str(e.get("date")))
        except ValueError:
            raise ValueError(f"event {eid}: date {e.get('date')!r} is not YYYY-MM-DD")
        try:
            zone = ZoneInfo(str(e.get("timezone")))
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(f"event {eid}: timezone {e.get('timezone')!r} is not a known zone")
        if e.get("status") not in STATUSES:
            raise ValueError(f"event {eid}: status must be sourced or to_verify")
        if not e.get("source"):
            raise ValueError(f"event {eid}: every date names its source")
        events.append({"id": eid, "day": day, "zone": zone, "status": e["status"]})
    if not events:
        raise ValueError("the declaration holds no events")
    events.sort(key=lambda x: x["day"])
    return events


def parse_ts(s):
    if not s:
        return None
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else None


def place(t, events):
    """a timestamp -> (era, {after_<event>: 1, 0 or ''}). ~"""
    flags, era = {}, f"before_{events[0]['id']}"
    for e in events:
        local = t.astimezone(e["zone"]).date()
        if local > e["day"]:
            flags[f"after_{e['id']}"] = 1
            era = f"since_{e['id']}"
        elif local == e["day"]:
            flags[f"after_{e['id']}"] = ""
            era = f"on_{e['id']}"
        else:
            flags[f"after_{e['id']}"] = 0
    return era, flags


def mark(rows, events):
    """rows -> (rows with era and flags, counts by era, n undated). ~"""
    counts, undated = {}, 0
    for r in rows:
        t = parse_ts(r.get("published_at"))
        if t is None:
            undated += 1
            r["era"] = ""
            r.update({f"after_{e['id']}": "" for e in events})
            continue
        era, flags = place(t, events)
        r["era"] = era
        r.update(flags)
        counts[era] = counts.get(era, 0) + 1
    return rows, counts, undated


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        path = get_input(args["inputs"], "corpus")
        decl = require_param(args["params"], "events")
        try:
            events = read_events(decl)
        except ValueError as e:
            primitive_failure("Bad events declaration", str(e))
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            primitive_failure("Empty corpus", f"{path} has no rows")
        cases = {r.get("case_id") for r in rows}
        if cases != {decl.get("case_id")}:
            primitive_failure("Mixed cases", f"the corpus carries {sorted(map(str, cases))}; "
                                             f"the events are declared for {decl.get('case_id')!r}")
        rows, counts, undated = mark(rows, events)
        if undated:
            w.warn(f"{undated} comment(s) have no usable UTC timestamp; their era and flags are blank")
        unverified = [e["id"] for e in events if e["status"] == "to_verify"]
        if unverified:
            w.warn(f"{len(unverified)} event date(s) not yet verified: {', '.join(unverified)}")
        fields = []
        for r in rows:
            fields += [k for k in r if k not in fields]
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=fields, restval="")
            wr.writeheader()
            wr.writerows(rows)
        primitive_success({
            "output_path": args["output"], "semantic_type": "comment_corpus",
            "data_category": "tabular", "case_id": decl.get("case_id"),
            "n_comments": len(rows), "n_undated": undated,
            "events": [{"id": e["id"], "date": e["day"].isoformat(), "timezone": str(e["zone"]),
                        "status": e["status"]} for e in events],
            "counts_by_era": counts, "n_unverified_events": len(unverified),
        }, warnings=w)


if __name__ == "__main__":
    main()
