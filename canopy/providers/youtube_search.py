"""
canopy/providers/youtube_search.py

YouTube search, for building a case's video frame (D-447).

The search proposes and never decides. It writes a log of every result, with
the query, window and rank that found it; a person's command
(canopy.tools.frame_candidates) adds them to the frame as candidates, and the
decision column stays a person's. The search makes the frame reproducible; it
does not choose the sample.

A search is a snapshot. The same declaration is searched once: run again
unchanged, it spends nothing. A changed declaration adds a new dated snapshot
to the log, and earlier rows are never rewritten, so every candidate keeps the
exact query and date that found it.

search.list costs 100 quota units per call, against 1 for a page of comments.
"""

import csv
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .base import Provider, AcquisitionResult
from .youtube import API_ROOT, _api_key, _needs_key

logger = logging.getLogger("providers.youtube_search")

UNITS_PER_SEARCH = 100
LOG_COLUMNS = ["searched_at", "search_hash", "window", "query", "rank", "video_id",
               "channel_id", "channel_title", "title", "published_at",
               "order", "region_code", "relevance_language", "per_channel_cap"]


# ──────────────────────────────────────────────────────────────────────────
# the declaration
# ──────────────────────────────────────────────────────────────────────────

def _day_start_utc(event: dict) -> str:
    """the start of an event's own day, in its own timezone, as UTC (RFC 3339)."""
    local = datetime.fromisoformat(event["date"]).replace(tzinfo=ZoneInfo(event["timezone"]))
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def search_declaration(seed_name: str, crosswalks_root=None) -> tuple[dict, str]:
    """(the resolved declaration, its hash).

    the windows are resolved to UTC instants here, from the events seed, so
    the hash moves if an event's date is corrected: a window cut at a wrong
    date is a different search. ~"""
    from canopy.orchestrator.references import load_crosswalk
    if crosswalks_root is None:
        from canopy.paths import project_root
        crosswalks_root = project_root() / "seeds" / "crosswalks"
    seed = load_crosswalk(seed_name, crosswalks_root)
    events = {e["id"]: e for e in
              (load_crosswalk(seed["events"], crosswalks_root).get("events") or [])}

    windows = []
    for w in seed.get("windows") or []:
        resolved = {"id": w["id"]}
        for key, param in (("from_event", "published_after"), ("until_event", "published_before")):
            if w.get(key):
                if w[key] not in events:
                    raise ValueError(f"window {w['id']}: no event '{w[key]}' in {seed['events']}")
                resolved[param] = _day_start_utc(events[w[key]])
        windows.append(resolved)

    spec = {
        "seed": seed_name,
        "queries": list(seed.get("queries") or []),
        "windows": windows,
        "order": seed.get("order", "relevance"),
        "region_code": seed.get("region_code"),
        "relevance_language": seed.get("relevance_language"),
        "max_results": int(seed.get("max_results", 50)),
        "pages": int(seed.get("pages", 1)),
        "per_channel_cap": seed.get("per_channel_cap"),
    }
    if not spec["queries"] or not spec["windows"]:
        raise ValueError(f"{seed_name} declares no queries or no windows")
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:16]
    return spec, digest


def read_log(path) -> list[dict]:
    path = Path(path)
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ──────────────────────────────────────────────────────────────────────────
# the provider
# ──────────────────────────────────────────────────────────────────────────

class YouTubeSearchProvider(Provider):
    """Searches YouTube by a declared seed and adds a snapshot to the log."""

    @property
    def name(self) -> str:
        return "YouTube Data API (search)"

    def can_handle(self, source_config: dict) -> bool:
        return (source_config.get("type") == "api"
                and source_config.get("provider") == "youtube_search")

    def acquire(self, source_config, cache_path, dataset_name, **kwargs):
        import requests

        key = _api_key(source_config, kwargs)
        if not key:
            return _needs_key(dataset_name)
        if not source_config.get("seed"):
            return AcquisitionResult(dataset_name=dataset_name, success=False,
                                     message="the search source names no seed")
        try:
            spec, digest = search_declaration(source_config["seed"],
                                              kwargs.get("crosswalks_root"))
        except (ValueError, FileNotFoundError, KeyError) as e:
            return AcquisitionResult(dataset_name=dataset_name, success=False,
                                     message=f"the search declaration is refused: {e}")

        cache_path = Path(cache_path)
        existing = read_log(cache_path)
        if any(r.get("search_hash") == digest for r in existing):
            # a snapshot of this exact declaration is already in the log.
            return AcquisitionResult(
                dataset_name=dataset_name, success=True, path=str(cache_path),
                size_bytes=cache_path.stat().st_size,
                message=f"already searched as declared ({digest}); no quota spent",
                provenance={"api": "youtube/v3/search", "search_hash": digest,
                            "api_calls": 0, "already_searched": True})

        searched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        started = time.time()
        rows, calls = [], 0
        for window in spec["windows"]:
            for query in spec["queries"]:
                rank, token = 0, None
                for _ in range(spec["pages"]):
                    params = {"part": "snippet", "q": query, "type": "video",
                              "order": spec["order"], "maxResults": spec["max_results"],
                              "key": key}
                    for k, p in (("published_after", "publishedAfter"),
                                 ("published_before", "publishedBefore")):
                        if window.get(k):
                            params[p] = window[k]
                    if spec["region_code"]:
                        params["regionCode"] = spec["region_code"]
                    if spec["relevance_language"]:
                        params["relevanceLanguage"] = spec["relevance_language"]
                    if token:
                        params["pageToken"] = token
                    resp = requests.get(f"{API_ROOT}/search", params=params, timeout=60)
                    calls += 1
                    if resp.status_code >= 400:
                        try:
                            reason = resp.json()["error"]["errors"][0].get("reason", resp.status_code)
                        except Exception:
                            reason = resp.status_code
                        # all or nothing: half a snapshot logged under a whole
                        # declaration's hash would read later as searched.
                        return AcquisitionResult(
                            dataset_name=dataset_name, success=False,
                            message=(f"search refused ({reason}) after {calls} call(s); "
                                     f"nothing was added to the log"),
                            provenance={"search_hash": digest, "api_calls": calls})
                    doc = resp.json()
                    for item in doc.get("items") or []:
                        vid = (item.get("id") or {}).get("videoId")
                        if not vid:
                            continue
                        rank += 1
                        snip = item.get("snippet") or {}
                        rows.append({
                            "searched_at": searched_at, "search_hash": digest,
                            "window": window["id"], "query": query, "rank": rank,
                            "video_id": vid, "channel_id": snip.get("channelId", ""),
                            "channel_title": snip.get("channelTitle", ""),
                            "title": snip.get("title", ""),
                            "published_at": snip.get("publishedAt", ""),
                            "order": spec["order"], "region_code": spec["region_code"] or "",
                            "relevance_language": spec["relevance_language"] or "",
                            "per_channel_cap": spec["per_channel_cap"] or "",
                        })
                    token = doc.get("nextPageToken")
                    if not token:
                        break

        # the log only grows: earlier snapshots are carried over row for row.
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_suffix(cache_path.suffix + ".tmp")
        with open(tmp, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=LOG_COLUMNS, restval="", extrasaction="ignore")
            writer.writeheader()
            writer.writerows(existing)
            writer.writerows(rows)
        os.replace(tmp, cache_path)

        unique = len({r["video_id"] for r in rows})
        return AcquisitionResult(
            dataset_name=dataset_name, success=True, path=str(cache_path),
            size_bytes=cache_path.stat().st_size,
            message=(f"{len(rows)} results, {unique} distinct videos, from "
                     f"{len(spec['queries'])} queries x {len(spec['windows'])} windows "
                     f"in {calls} call(s) (~{calls * UNITS_PER_SEARCH:,} units)"),
            provenance={
                "api": "youtube/v3/search",
                "searched_at": searched_at,
                "search_hash": digest,
                "declaration": spec,
                "api_calls": calls,
                "quota_units_estimate": calls * UNITS_PER_SEARCH,
                "results": len(rows),
                "distinct_videos": unique,
                "duration_seconds": round(time.time() - started, 1),
            },
        )

    def discover(self, bbox, semantic_types=None, **kwargs):
        return []
