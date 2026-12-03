"""
tests/test_youtube_acquisition.py

Durable invariants for acquiring a case's comment sections (D-439 to D-445),
with YouTube replaced by a small fake so nothing touches the network.

A frame with any problem is refused before a call is made; a pull takes the
frame's include rows only; a part is reused only when it is settled; a quota
stop costs only what is left; a section with comments off is recorded, not
dropped; the key never reaches a record; and staleness sees a video the frame
gained.
"""

import csv
import json
from pathlib import Path

import pytest
import yaml

from canopy.manifest.staleness import staleness
from canopy.orchestrator.references import load_crosswalk
from canopy.providers import create_default_registry
from canopy.providers.youtube import (YouTubeCommentsProvider, YouTubeVideoFactsProvider,
                                      channel_types, read_frame)

ROOT = Path(__file__).resolve().parents[1]
KEY = "SECRET-KEY"
A, B, C = "aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"
OFF = "offoffoffof"
COMMENTS = {"type": "api", "provider": "youtube_comments", "case_id": "t",
            "frame": "video_frame.csv"}
FACTS = {"type": "api", "provider": "youtube_video_facts", "frame": "video_frame.csv"}


# ─────────────────────────────────────────────────────────────────────────
# the fake API
# ─────────────────────────────────────────────────────────────────────────

class FakeResponse:
    def __init__(self, doc, status=200):
        self._doc, self.status_code = doc, status

    def json(self):
        return self._doc

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def refusal(reason):
    return FakeResponse({"error": {"errors": [{"reason": reason}]}}, 403)


class FakeYouTube:
    """sections of n top-level comments each, one page per call, and a quota
    that refuses every call once it is spent. ~"""

    def __init__(self, sections, quota=10_000, disabled=()):
        self.sections, self.quota, self.disabled = sections, quota, set(disabled)
        self.calls, self.seen = 0, []

    def get(self, url, params=None, timeout=None):
        params = dict(params or {})
        self.seen.append((url, params))
        if self.calls >= self.quota:
            return refusal("quotaExceeded")
        self.calls += 1
        if url.endswith("/videos"):
            items = []
            for vid in params["id"].split(","):
                if vid in self.sections or vid in self.disabled:
                    stats = {"viewCount": "10"}
                    if vid not in self.disabled:
                        stats["commentCount"] = str(self.sections[vid])
                    items.append({"id": vid, "statistics": stats, "snippet": {
                        "title": f"title {vid}", "channelId": "UC1",
                        "channelTitle": "a channel", "publishedAt": "2022-12-01T00:00:00Z"}})
            return FakeResponse({"items": items})
        vid = params["videoId"]
        if vid in self.disabled:
            return refusal("commentsDisabled")
        n = self.sections[vid]
        start = int(params.get("pageToken", 0))
        stop = min(start + 100, n)
        items = [{"snippet": {"totalReplyCount": 0, "topLevelComment": {
            "id": f"{vid}-{i}", "snippet": {
                "textOriginal": f"comment {i}", "publishedAt": "2022-12-24T00:00:00Z",
                "authorChannelId": {"value": f"UCauthor{i}"}}}}}
            for i in range(start, stop)]
        doc = {"items": items}
        if stop < n:
            doc["nextPageToken"] = str(stop)
        return FakeResponse(doc)


@pytest.fixture
def plot(tmp_path):
    return tmp_path


def write_frame(plot, rows):
    with open(plot / "video_frame.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["video_id", "label", "channel_type",
                                           "verified", "decision", "reason"])
        w.writeheader()
        for r in rows:
            w.writerow({"label": "", "verified": "", "channel_type": "news",
                        "reason": "a reason", **r})


def pull(plot, fake, monkeypatch, source=COMMENTS, **extra):
    import requests
    monkeypatch.setattr(requests, "get", fake.get)
    return YouTubeCommentsProvider().acquire(
        {**source, **extra}, plot / ".data" / "comment_sections.json", "comment_sections",
        plot_dir=plot, youtube_api_key=KEY)


# ─────────────────────────────────────────────────────────────────────────
# the seed and the frame
# ─────────────────────────────────────────────────────────────────────────

def test_the_screen_seed_names_its_reasons_and_never_stance():
    seed = load_crosswalk("megan_2022_screen", ROOT / "seeds" / "crosswalks")
    assert set(seed["exclude_reasons"]) == {"not_about_the_case", "not_in_english"}
    assert "stance" in seed["never_a_reason"]


def test_the_channel_types_seed_loads_and_maps_every_type_to_a_coarse_one():
    seed = load_crosswalk("youtube_channel_types", ROOT / "seeds" / "crosswalks")
    coarse = {spec["coarse"] for spec in seed["types"].values()}
    assert coarse == {"news", "music_media", "commentary", "party_own", "other"}
    assert channel_types()["gossip"] == "commentary"
    assert "verified" not in seed["types"]       # an axis of its own, not a type


@pytest.mark.parametrize("row, said", [
    ({"video_id": A, "decision": "include", "channel_type": "nope"}, "unknown channel type"),
    ({"video_id": A, "decision": "include", "reason": ""}, "needs its reason"),
    ({"video_id": A, "decision": "exclude", "reason": ""}, "needs its reason"),
    ({"video_id": A, "decision": "include", "channel_type": ""}, "needs its channel type"),
    ({"video_id": "short", "decision": "include"}, "11 letters"),
    ({"video_id": A, "decision": "maybe"}, "decision must be"),
    ({"video_id": A, "decision": "include", "verified": "kinda"}, "verified is"),
])
def test_a_frame_with_a_problem_is_refused_by_row(plot, row, said):
    write_frame(plot, [row])
    _, problems = read_frame(plot / "video_frame.csv", channel_types())
    assert problems and said in problems[0] and "row 2" in problems[0]


def test_a_video_twice_is_refused(plot):
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": A, "decision": "exclude"}])
    _, problems = read_frame(plot / "video_frame.csv", channel_types())
    assert any("already in the frame" in p for p in problems)


def test_a_refused_frame_makes_no_call(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include", "channel_type": "nope"}])
    fake = FakeYouTube({A: 5})
    result = pull(plot, fake, monkeypatch)
    assert not result.success and "refused" in result.message
    assert fake.calls == 0


# ─────────────────────────────────────────────────────────────────────────
# the pull
# ─────────────────────────────────────────────────────────────────────────

def test_only_included_videos_are_pulled_and_candidates_are_named(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": B, "decision": "exclude"},
                       {"video_id": C, "decision": "candidate", "reason": ""}])
    result = pull(plot, FakeYouTube({A: 150, B: 7, C: 9}), monkeypatch)
    assert result.success
    payload = json.loads(Path(result.path).read_text())
    assert payload["videos"] == [A]
    assert {c["video_id"] for c in payload["comments"]} == {A}
    assert len(payload["comments"]) == 150
    assert any("1 candidate" in w["message"] for w in result.warnings)


def test_a_whole_part_is_reused_and_costs_nothing(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"}])
    pull(plot, FakeYouTube({A: 150}), monkeypatch)
    again = FakeYouTube({A: 150})
    result = pull(plot, again, monkeypatch)
    assert again.calls == 0
    assert result.provenance["videos_reused"] == [A]
    assert len(json.loads(Path(result.path).read_text())["comments"]) == 150


def test_a_capped_part_is_never_taken_for_a_whole_section(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"}])
    capped = pull(plot, FakeYouTube({A: 250}), monkeypatch, max_threads_per_video=100)
    assert capped.provenance["videos_settled"] == []
    whole = pull(plot, FakeYouTube({A: 250}), monkeypatch)
    assert whole.provenance["videos_pulled_now"] == [A]
    assert whole.provenance["videos_settled"] == [A]
    assert len(json.loads(Path(whole.path).read_text())["comments"]) == 250


def test_an_excluded_video_never_leaks_in_from_its_old_part(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": B, "decision": "include"}])
    pull(plot, FakeYouTube({A: 5, B: 5}), monkeypatch)
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": B, "decision": "exclude"}])
    result = pull(plot, FakeYouTube({A: 5, B: 5}), monkeypatch)
    payload = json.loads(Path(result.path).read_text())
    assert {c["video_id"] for c in payload["comments"]} == {A}


def test_a_quota_stop_costs_only_what_is_left(plot, monkeypatch):
    write_frame(plot, [{"video_id": v, "decision": "include"} for v in (A, B, C)])
    first = pull(plot, FakeYouTube({A: 150, B: 150, C: 150}, quota=3), monkeypatch)
    assert first.success
    assert first.provenance["videos_settled"] == [A]
    assert any("quota ran out" in w["message"] for w in first.warnings)
    statuses = {s["video_id"]: s["status"] for s in first.provenance["sections"]}
    assert statuses[A] == "ok" and statuses[C] == "not_attempted"

    second = FakeYouTube({A: 150, B: 150, C: 150})
    result = pull(plot, second, monkeypatch)
    assert result.provenance["videos_reused"] == [A]
    assert sorted(result.provenance["videos_pulled_now"]) == [B, C]
    assert second.calls == 4
    assert result.provenance["videos_settled"] == [A, B, C]


def test_comments_off_is_recorded_and_settled(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": OFF, "decision": "include"}])
    result = pull(plot, FakeYouTube({A: 5}, disabled=[OFF]), monkeypatch)
    sections = {s["video_id"]: s for s in result.provenance["sections"]}
    assert sections[OFF]["status"] == "refused"
    assert sections[OFF]["reason"] == "commentsDisabled"
    assert result.provenance["videos_settled"] == [A, OFF]
    again = FakeYouTube({A: 5}, disabled=[OFF])
    pull(plot, again, monkeypatch)
    assert again.calls == 0


def test_the_key_never_reaches_a_record(plot, monkeypatch):
    write_frame(plot, [{"video_id": A, "decision": "include"}])
    fake = FakeYouTube({A: 5})
    result = pull(plot, fake, monkeypatch)
    assert all(p.get("key") == KEY for _, p in fake.seen)
    assert KEY not in repr(result.provenance)
    assert KEY not in Path(result.path).read_text()
    for part in (plot / ".data" / "comment_sections").glob("*.json"):
        assert KEY not in part.read_text()


# ─────────────────────────────────────────────────────────────────────────
# the facts
# ─────────────────────────────────────────────────────────────────────────

def test_facts_read_every_row_in_batches_of_fifty(plot, monkeypatch):
    import requests
    ids = [f"v{i:010d}" for i in range(51)]
    write_frame(plot, [{"video_id": v, "decision": "candidate", "reason": ""} for v in ids])
    fake = FakeYouTube({v: 3 for v in ids[:-1]})       # the last one is gone
    monkeypatch.setattr(requests, "get", fake.get)
    out = plot / "video_facts.csv"
    result = YouTubeVideoFactsProvider().acquire(FACTS, out, "video_facts",
                                                 plot_dir=plot, youtube_api_key=KEY)
    assert result.success and fake.calls == 2
    rows = list(csv.DictReader(open(out)))
    assert [r["video_id"] for r in rows] == ids
    assert rows[-1]["found"] == "no"
    assert result.provenance["videos_not_found"] == [ids[-1]]
    assert KEY not in repr(result.provenance)


def test_a_hidden_count_is_a_hint_not_a_number(plot, monkeypatch):
    import requests
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": OFF, "decision": "include"}])
    monkeypatch.setattr(requests, "get", FakeYouTube({A: 250}, disabled=[OFF]).get)
    out = plot / "video_facts.csv"
    result = YouTubeVideoFactsProvider().acquire(FACTS, out, "video_facts",
                                                 plot_dir=plot, youtube_api_key=KEY)
    rows = {r["video_id"]: r for r in csv.DictReader(open(out))}
    assert rows[OFF]["comment_count"] == "" and rows[OFF]["comment_count_shown"] == "no"
    assert result.provenance["included_comment_count"] == 250
    assert result.provenance["pull_units_floor"] == 3


# ─────────────────────────────────────────────────────────────────────────
# the system finds them, and sees the frame grow
# ─────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("source", [COMMENTS, FACTS])
def test_the_default_registry_handles_both_sources(source):
    assert create_default_registry().find_provider(source) is not None


def test_the_manifest_schema_names_both_providers():
    schema = yaml.safe_load((ROOT / "seeds/schemas/manifest.schema.yml").read_text())
    text = json.dumps(schema)
    assert "youtube_comments" in text and "youtube_video_facts" in text


class Dataset:
    def __init__(self, name, source):
        self.name, self.source = name, source


def changelog(plot, name, prov):
    path = plot / ".manifest_changelog.yml"
    path.write_text(yaml.safe_dump([{"changes": [{"dataset": name, "provenance": prov}]}]))
    return path


def test_a_video_added_to_the_frame_makes_the_holding_stale(plot):
    write_frame(plot, [{"video_id": A, "decision": "include"}])
    log = changelog(plot, "comment_sections", {"videos_settled": [A]})
    assert staleness(Dataset("comment_sections", COMMENTS), log)["stale"] is False
    write_frame(plot, [{"video_id": A, "decision": "include"},
                       {"video_id": B, "decision": "include"}])
    judged = staleness(Dataset("comment_sections", COMMENTS), log)
    assert judged["stale"] is True and judged["missing"] == [B]


def test_a_frame_row_never_read_makes_the_facts_stale(plot):
    write_frame(plot, [{"video_id": A, "decision": "candidate", "reason": ""}])
    log = changelog(plot, "video_facts", {"videos_requested": [A]})
    assert staleness(Dataset("video_facts", FACTS), log)["stale"] is False
    write_frame(plot, [{"video_id": A, "decision": "candidate", "reason": ""},
                       {"video_id": B, "decision": "candidate", "reason": ""}])
    assert staleness(Dataset("video_facts", FACTS), log)["missing"] == [B]


def test_the_pilot_door_is_not_judged(plot):
    pilot = {"type": "api", "provider": "youtube_comments", "video_ids": [A]}
    assert staleness(Dataset("yt_raw", pilot), plot / ".manifest_changelog.yml") is None


@pytest.mark.parametrize("value, seconds", [
    ("PT45S", 45), ("PT2M5S", 125), ("PT1H0M3S", 3603), ("P1DT1H", 90000),
    ("", None), (None, None), ("not a duration", None)])
def test_a_duration_reads_as_seconds(value, seconds):
    from canopy.providers.youtube import iso_duration_seconds
    assert iso_duration_seconds(value) == seconds


def test_the_facts_ask_for_and_carry_the_duration(plot, monkeypatch):
    import requests
    write_frame(plot, [{"video_id": A, "decision": "include"}])
    fake = FakeYouTube({A: 5})
    real_get = fake.get

    def get(url, params=None, timeout=None):
        resp = real_get(url, params=params, timeout=timeout)
        if url.endswith("/videos"):
            for item in resp._doc["items"]:
                item["contentDetails"] = {"duration": "PT58S"}
        return resp
    monkeypatch.setattr(requests, "get", get)
    out = plot / "video_facts.csv"
    YouTubeVideoFactsProvider().acquire(FACTS, out, "video_facts", plot_dir=plot,
                                        youtube_api_key=KEY)
    assert "contentDetails" in fake.seen[0][1]["part"]
    assert next(csv.DictReader(open(out)))["duration_seconds"] == "58"
