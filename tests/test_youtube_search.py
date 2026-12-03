"""
tests/test_youtube_search.py

Durable invariants for searching a case's video frame (D-447 to D-450), with
YouTube replaced by a fake so nothing touches the network.

The windows are cut at the events seed's days, in each event's own timezone;
one declaration is searched once; a changed declaration adds a snapshot and
never rewrites one; a refusal adds nothing; the key never reaches the log; and
the append tool adds candidates only, never touching a row already there.
"""

import csv
from pathlib import Path

import pytest
import yaml

from canopy.manifest.staleness import staleness
from canopy.providers import create_default_registry
from canopy.providers.youtube_search import (LOG_COLUMNS, YouTubeSearchProvider, read_log,
                                             search_declaration)
from canopy.tools import frame_candidates

ROOT = Path(__file__).resolve().parents[1]
KEY = "SECRET-KEY"
SOURCE = {"type": "api", "provider": "youtube_search", "seed": "t_search"}
EVENTS = {"id": "t_events", "events": [
    {"id": "shooting", "date": "2020-07-12", "timezone": "America/Los_Angeles"},
    {"id": "verdict", "date": "2022-12-23", "timezone": "America/Los_Angeles"}]}


def seed(queries=("q one", "q two"), cap=2, order="viewCount"):
    return {"id": "t_search", "events": "t_events", "order": order, "region_code": "US",
            "relevance_language": "en", "max_results": 50, "pages": 1,
            "per_channel_cap": cap, "queries": list(queries),
            "windows": [{"id": "before_verdict", "from_event": "shooting", "until_event": "verdict"},
                        {"id": "since_verdict", "from_event": "verdict"}]}


@pytest.fixture
def walks(tmp_path):
    root = tmp_path / "crosswalks"
    root.mkdir()
    (root / "t_events.yml").write_text(yaml.safe_dump(EVENTS))
    (root / "t_search.yml").write_text(yaml.safe_dump(seed()))
    return root


class Resp:
    def __init__(self, doc, status=200):
        self._doc, self.status_code = doc, status

    def json(self):
        return self._doc


class FakeSearch:
    """three results per call, from two channels, ids unique per query and
    window unless `shared` names an id every call returns. ~"""

    def __init__(self, refuse_after=None, shared=None):
        self.calls, self.seen, self.refuse_after, self.shared = 0, [], refuse_after, shared

    def get(self, url, params=None, timeout=None):
        self.seen.append(dict(params))
        if self.refuse_after is not None and self.calls >= self.refuse_after:
            return Resp({"error": {"errors": [{"reason": "quotaExceeded"}]}}, 403)
        self.calls += 1
        tag = f"{params['q'][:1]}{params['q'][-1]}{'a' if 'publishedBefore' in params else 'b'}"
        ids = [self.shared] if self.shared else []
        ids += [f"{tag}{i}".ljust(11, "x") for i in range(3 - len(ids))]
        return Resp({"items": [{"id": {"kind": "youtube#video", "videoId": v}, "snippet": {
            "channelId": f"UC{i % 2}", "channelTitle": f"chan {i % 2}", "title": f"title {v}",
            "publishedAt": "2022-01-01T00:00:00Z"}} for i, v in enumerate(ids)]})


def search(tmp_path, walks, fake, monkeypatch):
    import requests
    monkeypatch.setattr(requests, "get", fake.get)
    return YouTubeSearchProvider().acquire(SOURCE, tmp_path / "video_search.csv", "video_search",
                                           crosswalks_root=walks, youtube_api_key=KEY)


# ─────────────────────────────────────────────────────────────────────────
# the declaration
# ─────────────────────────────────────────────────────────────────────────

def test_windows_are_cut_at_the_start_of_each_event_day_in_its_own_timezone(walks):
    spec, _ = search_declaration("t_search", walks)
    before, since = spec["windows"]
    assert before == {"id": "before_verdict", "published_after": "2020-07-12T07:00:00Z",
                      "published_before": "2022-12-23T08:00:00Z"}
    assert since == {"id": "since_verdict", "published_after": "2022-12-23T08:00:00Z"}


def test_the_real_seed_resolves_against_the_real_events():
    spec, digest = search_declaration("megan_2022_search", ROOT / "seeds" / "crosswalks")
    assert spec["order"] == "viewCount" and len(digest) == 16
    assert spec["windows"][0]["published_before"] == spec["windows"][1]["published_after"]


def test_a_window_naming_an_unknown_event_is_refused(walks):
    bad = seed()
    bad["windows"][0]["until_event"] = "nope"
    (walks / "t_search.yml").write_text(yaml.safe_dump(bad))
    with pytest.raises(ValueError, match="no event 'nope'"):
        search_declaration("t_search", walks)


# ─────────────────────────────────────────────────────────────────────────
# the snapshot
# ─────────────────────────────────────────────────────────────────────────

def test_one_call_per_query_and_window_with_every_parameter_declared(tmp_path, walks, monkeypatch):
    fake = FakeSearch()
    result = search(tmp_path, walks, fake, monkeypatch)
    assert result.success and fake.calls == 4
    p = fake.seen[0]
    assert p["type"] == "video" and p["order"] == "viewCount"
    assert p["regionCode"] == "US" and p["relevanceLanguage"] == "en"
    assert p["publishedBefore"] == "2022-12-23T08:00:00Z"
    rows = read_log(result.path)
    assert len(rows) == 12 and set(rows[0]) == set(LOG_COLUMNS)
    assert [r["rank"] for r in rows[:3]] == ["1", "2", "3"]
    assert result.provenance["quota_units_estimate"] == 400


def test_the_same_declaration_is_searched_once(tmp_path, walks, monkeypatch):
    search(tmp_path, walks, FakeSearch(), monkeypatch)
    again = FakeSearch()
    result = search(tmp_path, walks, again, monkeypatch)
    assert again.calls == 0 and result.provenance["already_searched"]
    assert len(read_log(result.path)) == 12


def test_a_changed_declaration_adds_a_snapshot_and_keeps_the_first(tmp_path, walks, monkeypatch):
    first = search(tmp_path, walks, FakeSearch(), monkeypatch)
    old = read_log(first.path)
    (walks / "t_search.yml").write_text(yaml.safe_dump(seed(queries=("q one", "q two", "q three"))))
    second = search(tmp_path, walks, FakeSearch(), monkeypatch)
    rows = read_log(second.path)
    assert rows[:12] == old
    assert len(rows) == 12 + 18
    assert len({r["search_hash"] for r in rows}) == 2


def test_a_refusal_adds_nothing_to_the_log(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(refuse_after=2), monkeypatch)
    assert not result.success and "nothing was added" in result.message
    assert not (tmp_path / "video_search.csv").exists()


def test_the_key_never_reaches_the_log_or_the_record(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(), monkeypatch)
    assert KEY not in Path(result.path).read_text()
    assert KEY not in repr(result.provenance)


def test_the_registry_finds_the_search():
    assert create_default_registry().find_provider(SOURCE) is not None


class Dataset:
    def __init__(self, name, source):
        self.name, self.source = name, source


def test_the_log_is_stale_only_when_the_declaration_changes(tmp_path, monkeypatch):
    _, digest = search_declaration("megan_2022_search", ROOT / "seeds" / "crosswalks")
    log = tmp_path / ".manifest_changelog.yml"
    log.write_text(yaml.safe_dump([{"changes": [{"dataset": "video_search",
                                                 "provenance": {"search_hash": digest}}]}]))
    real = {"type": "api", "provider": "youtube_search", "seed": "megan_2022_search"}
    assert staleness(Dataset("video_search", real), log)["stale"] is False
    log.write_text(yaml.safe_dump([{"changes": [{"dataset": "video_search",
                                                 "provenance": {"search_hash": "0" * 16}}]}]))
    assert staleness(Dataset("video_search", real), log)["stale"] is True


# ─────────────────────────────────────────────────────────────────────────
# the append tool
# ─────────────────────────────────────────────────────────────────────────

def write_frame(path, rows, fields=("video_id", "label", "channel_type", "verified",
                                    "decision", "reason")):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(fields), restval="")
        w.writeheader()
        w.writerows(rows)


def test_add_appends_candidates_and_never_touches_a_held_row(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(), monkeypatch)
    log = read_log(result.path)
    kept = {"video_id": log[0]["video_id"], "label": "MY label", "channel_type": "news",
            "verified": "no", "decision": "include", "reason": "my reason, kept"}
    frame = tmp_path / "video_frame.csv"
    write_frame(frame, [kept])
    frame_candidates.add(frame, Path(result.path), None)
    rows = list(csv.DictReader(open(frame)))
    assert {k: rows[0][k] for k in kept} == kept
    assert rows[0]["query"] == "" and rows[0]["window"] == ""
    added = rows[1:]
    assert all(r["decision"] == "candidate" and r["reason"] == "" for r in added)
    assert all(r["window"] and r["query"] and r["rank"] for r in added)
    assert log[0]["video_id"] not in {r["video_id"] for r in added}


def test_the_channel_cap_counts_the_frames_own_rows(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(), monkeypatch)
    frame = tmp_path / "video_frame.csv"
    write_frame(frame, [])
    frame_candidates.add(frame, Path(result.path), None)
    rows = list(csv.DictReader(open(frame)))
    channel = {r["video_id"]: r["channel_id"] for r in read_log(result.path)}
    per = {}
    for r in rows:
        per[channel[r["video_id"]]] = per.get(channel[r["video_id"]], 0) + 1
    assert per and max(per.values()) <= 2


def test_a_video_found_twice_keeps_its_first_finding(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(shared="sharedvid01"), monkeypatch)
    adds, _ = frame_candidates.plan([], read_log(result.path),
                                    frame_candidates.latest_snapshot(read_log(result.path)))
    shared = [a for a in adds if a["video_id"] == "sharedvid01"]
    assert len(shared) == 1
    assert shared[0]["window"] == "before_verdict" and shared[0]["query"] == "q one"
    assert shared[0]["rank"] == "1"


def test_a_refused_frame_gets_nothing(tmp_path, walks, monkeypatch):
    result = search(tmp_path, walks, FakeSearch(), monkeypatch)
    frame = tmp_path / "video_frame.csv"
    write_frame(frame, [{"video_id": "short", "decision": "include", "reason": "x",
                         "channel_type": "news"}])
    before = frame.read_text()
    with pytest.raises(SystemExit):
        frame_candidates.add(frame, Path(result.path), None)
    assert frame.read_text() == before
