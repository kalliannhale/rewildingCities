"""
canopy/tools/frame_candidates.py
Kalli A. Hale | December 2026 | rewildingCities

A person's command that adds search results to the video frame as candidates
(D-449). The search proposes; this adds; the decision stays a person's. A run
never calls it.

  python -m canopy.tools.frame_candidates add
      Adds every video in the latest search snapshot that the frame does not
      hold yet, as `candidate`, with the window, query and rank that first
      found it and its title as a label to edit. A video found by several
      queries keeps the first: windows in declared order, then queries, then
      rank. At most per_channel_cap videos per channel (counting the frame's
      own rows), as declared in the search seed and recorded on every log row.
      Never edits a row already in the frame; a frame with any problem is
      refused whole.

  python -m canopy.tools.frame_candidates decide
      Applies the case's declared frame rule (D-451, megan_2022_frame_rule)
      to every candidate, using the video facts: a video not found, one
      whose comment count is hidden, or one with fewer comments than the
      rule's floor becomes `exclude`, its reason naming the rule, the count
      and the facts' date. A candidate that passes stays a candidate: the
      relevance screen is a person's. Rows already decided are never touched;
      a frame with any problem, or a candidate with no facts, gets nothing.

  python -m canopy.tools.frame_candidates status
      The frame by window, channel type and decision.

The frame, log and facts default to the megan_2022 plot; name others with
--frame, --log and --facts. --snapshot takes a search_hash in place of the
latest; --rule names another rule seed.
"""
import argparse
import csv
import os
import sys
from collections import Counter
from pathlib import Path

from canopy.orchestrator.references import load_crosswalk
from canopy.providers.youtube import FRAME_COLUMNS, channel_types, read_frame
from canopy.providers.youtube_search import read_log

PLOT = Path("plots/internet/megan_2022")
EXTRA = ["window", "query", "rank"]
LABEL_CHARS = 60


def _frame_fields(path: Path) -> list[str]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh).fieldnames or [])


def latest_snapshot(log: list[dict]) -> str | None:
    if not log:
        return None
    return max(log, key=lambda r: r["searched_at"])["search_hash"]


def plan(frame_rows: list[dict], log: list[dict], snapshot: str) -> tuple[list[dict], list[dict]]:
    """(rows to add, videos left out by the channel cap). pure: writes nothing."""
    snap = [r for r in log if r["search_hash"] == snapshot]
    if not snap:
        raise ValueError(f"no snapshot {snapshot} in the log")
    windows = list(dict.fromkeys(r["window"] for r in snap))
    queries = list(dict.fromkeys(r["query"] for r in snap))
    snap.sort(key=lambda r: (windows.index(r["window"]), queries.index(r["query"]), int(r["rank"])))
    cap = int(snap[0]["per_channel_cap"]) if snap[0].get("per_channel_cap") else None

    channel_of = {r["video_id"]: r["channel_id"] for r in log}
    held = {r["video_id"] for r in frame_rows}
    per_channel = Counter(channel_of[v] for v in held if v in channel_of)

    adds, capped, seen = [], [], set()
    for r in snap:
        vid = r["video_id"]
        if vid in held or vid in seen:
            continue
        seen.add(vid)
        if cap is not None and per_channel[r["channel_id"]] >= cap:
            capped.append(r)
            continue
        per_channel[r["channel_id"]] += 1
        adds.append({"video_id": vid, "label": (r["title"] or "")[:LABEL_CHARS],
                     "channel_type": "", "verified": "", "decision": "candidate",
                     "reason": "", "window": r["window"], "query": r["query"],
                     "rank": r["rank"]})
    return adds, capped


def add(frame_path: Path, log_path: Path, snapshot: str | None) -> int:
    rows, problems = read_frame(frame_path, channel_types())
    if problems:
        sys.exit("STOP: the frame is refused, so nothing is added:\n  " + "\n  ".join(problems))
    log = read_log(log_path)
    snapshot = snapshot or latest_snapshot(log)
    if not snapshot:
        sys.exit(f"STOP: no search log at {log_path}; run the search first")
    adds, capped = plan(rows, log, snapshot)

    # the frame only widens: columns it lacks are added at the end, blank on
    # every row it already had, and no value it holds is touched.
    fields = _frame_fields(frame_path)
    fields += [c for c in FRAME_COLUMNS + EXTRA if c not in fields]
    with open(frame_path, newline="", encoding="utf-8-sig") as fh:
        before = list(csv.DictReader(fh))
    tmp = frame_path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, restval="")
        writer.writeheader()
        writer.writerows(before)
        writer.writerows(adds)
    os.replace(tmp, frame_path)

    print(f"  ok    {len(adds)} candidate(s) added from snapshot {snapshot}")
    for r in capped:
        print(f"  cap   left out {r['video_id']} ({r['channel_title']}): channel already has its share")
    return len(adds)


def judge(row: dict, fact: dict, rule: dict) -> str | None:
    """the rule's reason to exclude a candidate, or None if it passes. pure. ~"""
    date = (fact.get("fetched_at") or "")[:10]
    name = rule["id"]
    if fact.get("found") != "yes":
        if rule.get("exclude_not_found", True):
            return f"rule {name}: video not found (facts of {date})"
        return None
    if fact.get("comment_count_shown") != "yes":
        if rule.get("exclude_count_hidden", True):
            return f"rule {name}: no comment count shown, comments likely off (facts of {date})"
        return None
    count = int(fact.get("comment_count") or 0)
    if count < int(rule["min_comments"]):
        return f"rule {name}: {count} comments, fewer than {rule['min_comments']} (facts of {date})"
    return None


def decide(frame_path: Path, facts_path: Path, rule_name: str, crosswalks_root=None) -> dict:
    rows, problems = read_frame(frame_path, channel_types(crosswalks_root))
    if problems:
        sys.exit("STOP: the frame is refused, so nothing is decided:\n  " + "\n  ".join(problems))
    if crosswalks_root is None:
        from canopy.paths import project_root
        crosswalks_root = project_root() / "seeds" / "crosswalks"
    rule = load_crosswalk(rule_name, crosswalks_root)
    if not facts_path.is_file():
        sys.exit(f"STOP: no video facts at {facts_path}; read the facts first")
    with open(facts_path, newline="", encoding="utf-8") as fh:
        facts = {r["video_id"]: r for r in csv.DictReader(fh)}
    lacking = [r["video_id"] for r in rows if r["decision"] == "candidate"
               and r["video_id"] not in facts]
    if lacking:
        sys.exit(f"STOP: {len(lacking)} candidate(s) have no facts yet "
                 f"(first: {', '.join(lacking[:3])}); read the facts again first")

    # the raw rows, untouched but for decision and reason on candidates.
    fields = _frame_fields(frame_path)
    with open(frame_path, newline="", encoding="utf-8-sig") as fh:
        raw = list(csv.DictReader(fh))
    excluded, passed = 0, []
    for r in raw:
        if (r.get("decision") or "").strip() != "candidate":
            continue
        reason = judge(r, facts[r["video_id"].strip()], rule)
        if reason:
            r["decision"], r["reason"] = "exclude", reason
            excluded += 1
        else:
            passed.append(r)
    tmp = frame_path.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, restval="")
        writer.writeheader()
        writer.writerows(raw)
    os.replace(tmp, frame_path)

    print(f"  ok    rule {rule['id']} (at least {rule['min_comments']} comments): "
          f"{excluded} excluded, {len(passed)} still candidates for your screen")
    for w, n in sorted(Counter(r.get("window", "") for r in passed).items()):
        print(f"        {w or '(no window)':16} {n} candidate(s)")
    return {"excluded": excluded, "candidates": len(passed)}


def status(frame_path: Path) -> None:
    rows, problems = read_frame(frame_path, channel_types())
    for p in problems:
        print(f"  !     {p}")
    print(f"  {len(rows)} video(s) in the frame")
    for (w, t, d), n in sorted(Counter((r.get("window", ""), r["channel_type"] or "-",
                                        r["decision"]) for r in rows).items()):
        print(f"  {w or '(no window)':16} {t:18} {d:10} {n}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m canopy.tools.frame_candidates")
    p.add_argument("command", choices=["add", "decide", "status"])
    p.add_argument("--frame", type=Path, default=PLOT / "video_frame.csv")
    p.add_argument("--log", type=Path, default=PLOT / "video_search.csv")
    p.add_argument("--snapshot", default=None)
    p.add_argument("--facts", type=Path, default=PLOT / "video_facts.csv")
    p.add_argument("--rule", default="megan_2022_frame_rule")
    args = p.parse_args(argv)
    if args.command == "add":
        add(args.frame, args.log, args.snapshot)
    elif args.command == "decide":
        decide(args.frame, args.facts, args.rule)
    else:
        status(args.frame)


if __name__ == "__main__":
    main()
