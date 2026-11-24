"""
tests/test_chain_time.py

The chain carries time and place (D-413, D-414, D-415). These hold that a
comment is placed against each event in the event's own timezone, with the
event's day kept apart; that the events declaration names a source and a
status for every date; that the mask carries only what is on its list and
never an id, an author or an exact time; that a weighted draw is never cut
to n rows; and that a draw can cross windows with eras and still weigh back
to its frame.
"""

import csv
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from canopy.orchestrator.references import load_crosswalk
from soil.validate.mark_events import mark, place, read_events
from soil.validate.mask_comments import NEVER_CARRIED, check_carry, mask_rows

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
EVENTS = {"case_id": "c", "events": [
    {"id": "verdict", "date": "2022-12-23", "timezone": "America/Los_Angeles", "source": "s", "status": "sourced"},
    {"id": "appeal", "date": "2025-11-12", "timezone": "America/Los_Angeles", "source": "s", "status": "to_verify"},
]}


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@pytest.fixture(scope="module")
def events():
    return read_events(EVENTS)


@pytest.mark.parametrize("stamp, era, after_verdict", [
    ("2022-12-22T12:00:00Z", "before_verdict", 0),
    ("2022-12-24T04:30:00Z", "on_verdict", ""),
    ("2022-12-24T09:00:00Z", "since_verdict", 1),
    ("2025-11-12T20:00:00Z", "on_appeal", 1),
    ("2026-01-01T00:00:00Z", "since_appeal", 1),
])
def test_a_comment_is_placed_in_the_events_own_timezone(events, stamp, era, after_verdict):
    got_era, flags = place(t(stamp), events)
    assert got_era == era and flags["after_verdict"] == after_verdict


def test_a_comment_with_no_timestamp_is_left_blank_not_guessed(events):
    rows, counts, undated = mark([{"published_at": ""}, {"published_at": "2023-01-01T00:00:00Z"}], events)
    assert undated == 1 and rows[0]["era"] == "" and rows[0]["after_verdict"] == ""
    assert counts == {"since_verdict": 1}


@pytest.mark.parametrize("change, says", [
    ({"date": "Dec 23"}, "YYYY-MM-DD"), ({"timezone": "Pacific"}, "timezone"),
    ({"status": "probably"}, "status"), ({"source": ""}, "source"),
])
def test_a_date_that_would_make_placement_a_guess_is_refused(change, says):
    bad = {"case_id": "c", "events": [{**EVENTS["events"][0], **change}]}
    with pytest.raises(ValueError, match=says):
        read_events(bad)


def test_the_cases_events_are_dated_sourced_and_in_order():
    decl = load_crosswalk("megan_2022_events", CW)
    events = read_events(decl)
    assert [e["id"] for e in events] == [e["id"] for e in decl["events"]]
    assert decl["case_id"] == load_crosswalk("megan_2022_case", CW)["case_id"]


def test_the_event_dates_never_reach_the_reader():
    import yaml
    from canopy.tools.discourse_conditions import MODULES
    assert "$crosswalks.megan_2022_events" not in MODULES.values()


@pytest.mark.parametrize("column", NEVER_CARRIED)
def test_an_id_an_author_or_an_exact_time_is_never_carried(column):
    with pytest.raises(ValueError, match="never carried"):
        check_carry([column], {column, "text"})


def test_a_column_off_the_list_is_left_behind_until_someone_decides():
    with pytest.raises(ValueError, match="not on the carry list"):
        check_carry(["author_display_name"], {"author_display_name"})
    with pytest.raises(ValueError, match="not a column"):
        check_carry(["weight"], {"text"})


def test_the_section_travels_as_section_id_and_the_rest_as_named():
    rows = [{"comment_id": "c1", "text": "hello", "parent_id": "", "video_id": "v9", "era": "since_verdict",
             "after_verdict": "1", "weight": "2.5", "author_channel_id": "UCsecret", "published_at": "2023"}]
    carry = check_carry(["section_id", "era", "after_verdict", "weight"], set(rows[0]))
    out, _ = mask_rows(rows, load_crosswalk("megan_2022_masking", CW), carry=carry)
    assert out[0]["section_id"] == "v9" and out[0]["era"] == "since_verdict" and out[0]["weight"] == "2.5"
    assert not {"author_channel_id", "published_at", "comment_id", "video_id"} & set(out[0])


def _run_mask(tmp_path, rows, params):
    src = tmp_path / "in.csv"
    with open(src, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    decl = load_crosswalk("megan_2022_masking", CW)
    res = subprocess.run([sys.executable, str(ROOT / "soil/validate/mask_comments.py"),
                          json.dumps({"comments": str(src)}), str(tmp_path / "out.csv"),
                          json.dumps({"masking": decl, **params})],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    return json.loads(res.stdout)


def test_a_weighted_draw_is_never_cut_to_n_rows(tmp_path):
    rows = [{"comment_id": f"c{i}", "text": f"comment {i}", "parent_id": "", "weight": "3.0"} for i in range(5)]
    meta = _run_mask(tmp_path, rows, {"n": 2})
    assert meta["status"] == "failure" and "weighted" in meta["message"]


def test_the_primitive_writes_carried_columns_after_the_four(tmp_path):
    rows = [{"comment_id": f"c{i}", "text": f"comment {i}", "parent_id": "", "video_id": "v1",
             "window_index": str(i % 2), "weight": "3.0"} for i in range(4)]
    meta = _run_mask(tmp_path, rows, {"carry": ["section_id", "window_index", "weight"]})
    assert meta["status"] == "success" and meta["carried"] == ["section_id", "window_index", "weight"]
    with open(tmp_path / "out.csv", newline="", encoding="utf-8") as fh:
        head = next(csv.reader(fh))
    assert head == ["comment_row", "text", "is_reply", "parent_row", "section_id", "window_index", "weight"]


def test_a_draw_can_cross_windows_with_eras_and_still_weigh_back_to_its_frame(tmp_path):
    rows = [{"comment_id": f"c{i}", "case_id": "c", "text": "x" * 20, "n_chars": "20",
             "window_index": str(i % 3), "era": ("before_verdict" if i < 40 else "since_verdict")}
            for i in range(90)]
    src = tmp_path / "corpus.csv"
    with open(src, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    res = subprocess.run([sys.executable, str(ROOT / "soil/validate/stratify_comments.py"),
                          json.dumps({"corpus": str(src)}), str(tmp_path / "s.csv"),
                          json.dumps({"n_target": 30, "stratum_field": "window_index,era"})],
                         cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT)})
    meta = json.loads(res.stdout)
    assert meta["status"] == "success" and meta["n_strata"] == 6
    assert meta["stratum_fields"] == ["window_index", "era"]
    assert abs(meta["ht_frame_estimate"] - 90) < 1
    assert all("|" in k for k in meta["drawn_by_stratum"])
