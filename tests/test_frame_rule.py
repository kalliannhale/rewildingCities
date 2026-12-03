"""
tests/test_frame_rule.py

Durable invariants for the frame rule (D-451): it only ever excludes, its
reason names the rule, the count and the facts' date, a decided row is never
touched, and a candidate with no facts stops the whole run.
"""

import csv
from pathlib import Path

import pytest
import yaml

from canopy.orchestrator.references import load_crosswalk
from canopy.tools import frame_candidates

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["video_id", "label", "channel_type", "verified", "decision", "reason",
          "window", "query", "rank"]
FACT_FIELDS = ["video_id", "found", "title", "channel_id", "channel_title", "published_at",
               "comment_count", "comment_count_shown", "view_count", "fetched_at"]
WHEN = "2026-12-02T20:00:00+00:00"


@pytest.fixture
def plot(tmp_path):
    walks = tmp_path / "crosswalks"
    walks.mkdir()
    real = ROOT / "seeds" / "crosswalks" / "discourse" / "general" / "youtube_channel_types.yml"
    (walks / "youtube_channel_types.yml").write_text(real.read_text())
    (walks / "t_rule.yml").write_text(yaml.safe_dump(
        {"id": "t_rule", "min_comments": 100, "exclude_not_found": True,
         "exclude_count_hidden": True}))
    return tmp_path, walks


def frame(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
        w.writeheader()
        w.writerows(rows)


def facts(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FACT_FIELDS, restval="")
        w.writeheader()
        for r in rows:
            w.writerow({"found": "yes", "comment_count_shown": "yes", "fetched_at": WHEN, **r})


def cand(vid, **kw):
    return {"video_id": vid, "decision": "candidate", "window": "before_verdict",
            "query": "q", "rank": "1", **kw}


def run(plot_dir, walks):
    return frame_candidates.decide(plot_dir / "f.csv", plot_dir / "facts.csv", "t_rule",
                                   crosswalks_root=walks)


def test_the_real_rule_declares_its_floor():
    rule = load_crosswalk("megan_2022_frame_rule", ROOT / "seeds" / "crosswalks")
    assert rule["min_comments"] == 100


def test_the_rule_only_excludes_and_names_its_reason(plot):
    d, walks = plot
    frame(d / "f.csv", [cand("aaaaaaaaaaa"), cand("bbbbbbbbbbb"),
                        cand("ccccccccccc"), cand("ddddddddddd")])
    facts(d / "facts.csv", [
        {"video_id": "aaaaaaaaaaa", "comment_count": "5000"},
        {"video_id": "bbbbbbbbbbb", "comment_count": "99"},
        {"video_id": "ccccccccccc", "found": "no"},
        {"video_id": "ddddddddddd", "comment_count_shown": "no", "comment_count": ""}])
    assert run(d, walks) == {"excluded": 3, "candidates": 1}
    rows = {r["video_id"]: r for r in csv.DictReader(open(d / "f.csv"))}
    assert rows["aaaaaaaaaaa"]["decision"] == "candidate" and rows["aaaaaaaaaaa"]["reason"] == ""
    assert rows["bbbbbbbbbbb"]["reason"] == "rule t_rule: 99 comments, fewer than 100 (facts of 2026-12-02)"
    assert "not found" in rows["ccccccccccc"]["reason"]
    assert "comments likely off" in rows["ddddddddddd"]["reason"]
    assert all(r["decision"] in ("candidate", "exclude") for r in rows.values())


def test_a_decided_row_is_never_touched(plot):
    d, walks = plot
    mine = {"video_id": "aaaaaaaaaaa", "label": "mine", "channel_type": "news",
            "verified": "no", "decision": "include", "reason": "my reason, kept",
            "window": "since_verdict", "query": "", "rank": ""}
    frame(d / "f.csv", [mine, cand("bbbbbbbbbbb")])
    facts(d / "facts.csv", [{"video_id": "aaaaaaaaaaa", "comment_count": "3"},
                            {"video_id": "bbbbbbbbbbb", "comment_count": "300"}])
    run(d, walks)
    rows = list(csv.DictReader(open(d / "f.csv")))
    assert rows[0] == mine


def test_every_other_column_survives(plot):
    d, walks = plot
    frame(d / "f.csv", [cand("aaaaaaaaaaa", label="a label", query="tory lanez trial", rank="7")])
    facts(d / "facts.csv", [{"video_id": "aaaaaaaaaaa", "comment_count": "1"}])
    run(d, walks)
    row = next(csv.DictReader(open(d / "f.csv")))
    assert (row["label"], row["query"], row["rank"], row["window"]) == \
           ("a label", "tory lanez trial", "7", "before_verdict")


def test_a_candidate_without_facts_stops_everything(plot):
    d, walks = plot
    frame(d / "f.csv", [cand("aaaaaaaaaaa"), cand("bbbbbbbbbbb")])
    facts(d / "facts.csv", [{"video_id": "aaaaaaaaaaa", "comment_count": "1"}])
    before = (d / "f.csv").read_text()
    with pytest.raises(SystemExit):
        run(d, walks)
    assert (d / "f.csv").read_text() == before


def test_a_refused_frame_is_not_decided(plot):
    d, walks = plot
    frame(d / "f.csv", [cand("short")])
    facts(d / "facts.csv", [])
    before = (d / "f.csv").read_text()
    with pytest.raises(SystemExit):
        run(d, walks)
    assert (d / "f.csv").read_text() == before
