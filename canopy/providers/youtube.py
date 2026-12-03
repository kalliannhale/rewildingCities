"""
canopy/providers/youtube.py

YouTube Data API v3 providers: comment threads, and the facts of the videos.

Acquires the comment discourse attached to a set of videos. One video is a
vantage point, not a dataset; a case is assembled from several, so the
comments provider writes ONE corpus from many sections.

Which videos is a research judgment, kept by hand in the plot's video frame
(D-440): one row per video, with its channel type, a decision (candidate,
include, exclude) and the reason. The comments provider pulls the frame's
`include` rows; the facts provider reads every row, so an exclusion is
evidenced too.

Each section is pulled into its own part (D-442), and the one payload is
rebuilt from the parts every run. A quota stop then costs only what is left:
a part that came back whole is reused, anything else is pulled again.

Free, but key-gated and quota-metered.
"""

import csv
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .base import Provider, AcquisitionResult, DiscoveryResult

logger = logging.getLogger("providers.youtube")

API_ROOT = "https://www.googleapis.com/youtube/v3"

# commentThreads.list and comments.list each cost 1 quota unit per call,
# regardless of page size. The default daily ceiling is 10,000 units. We
# record the count rather than enforce it: a provider that silently stops
# at a budget would truncate exactly like the ArcGIS bug this file is
# written to avoid.
PAGE_SIZE = 100

# videos.list takes at most 50 ids per call, at 1 unit per call.
FACTS_BATCH = 50

FRAME_COLUMNS = ["video_id", "label", "channel_type", "verified", "decision", "reason"]
DECISIONS = ("candidate", "include", "exclude")
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

# a refusal that is a FACT about the video, not a gap in the pull: asking
# again tomorrow gets the same answer, so the section is settled as refused.
# a quota stop or a dropped page is never settled.
SETTLED_REFUSALS = ("commentsDisabled", "notFound", "videoNotFound")


# ──────────────────────────────────────────────────────────────────────────
# the video frame
# ──────────────────────────────────────────────────────────────────────────

def channel_types(crosswalks_root=None) -> dict:
    """the declared channel types, {fine: coarse}, from the seed (D-441)."""
    from canopy.orchestrator.references import load_crosswalk
    if crosswalks_root is None:
        from canopy.paths import project_root
        crosswalks_root = project_root() / "seeds" / "crosswalks"
    seed = load_crosswalk("youtube_channel_types", crosswalks_root)
    return {name: spec["coarse"] for name, spec in (seed.get("types") or {}).items()}


def read_frame(path, types: dict) -> tuple[list[dict], list[str]]:
    """the frame's rows, and every problem with them (D-440).

    a frame with any problem is refused whole, before a single call is made:
    a pull from a frame that is half right would be a sample nobody chose.
    every problem names its row, so the fix is one look away. ~"""
    path = Path(path)
    if not path.is_file():
        return [], [f"no video frame at {path}"]
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in FRAME_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            return [], [f"the frame lacks column(s): {', '.join(missing)}"]
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]

    problems, seen = [], set()
    for n, r in enumerate(rows, start=2):        # row 1 is the header
        vid, decision = r["video_id"], r["decision"]
        where = f"row {n} ({vid or 'no id'})"
        if not VIDEO_ID.match(vid):
            problems.append(f"{where}: a video id is 11 letters, digits, - or _")
        if vid in seen:
            problems.append(f"{where}: this video is already in the frame")
        seen.add(vid)
        if decision not in DECISIONS:
            problems.append(f"{where}: decision must be one of {', '.join(DECISIONS)}")
        if decision in ("include", "exclude") and not r["reason"]:
            problems.append(f"{where}: an {decision} needs its reason")
        if decision == "include" and not r["channel_type"]:
            problems.append(f"{where}: an included video needs its channel type")
        if r["channel_type"] and r["channel_type"] not in types:
            problems.append(f"{where}: unknown channel type '{r['channel_type']}' "
                            f"(declared: {', '.join(types)})")
        if r["channel_type"] == "other" and not r["reason"]:
            problems.append(f"{where}: 'other' needs a reason that says what it is")
        if r["verified"] not in ("yes", "no", ""):
            problems.append(f"{where}: verified is yes, no, or blank")
    return rows, problems


def iso_duration_seconds(value) -> int | None:
    """an ISO 8601 duration (PT1H2M3S, P1DT2H) in seconds, or None. D-452: the
    facts carry each video's length so a Short's format is visible; a length
    alone does not say a video is a Short, so no rule reads it. ~"""
    if not value:
        return None
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    if not m:
        return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + se


def included_ids(rows: list[dict]) -> list[str]:
    """the videos a pull takes, in frame order."""
    return [r["video_id"] for r in rows if r["decision"] == "include"]


def _api_key(source_config: dict, kwargs: dict) -> str | None:
    env = source_config.get("api_key_env")
    return (kwargs.get("youtube_api_key")
            or (os.environ.get(env) if env else None)
            or os.environ.get("YOUTUBE_API_KEY"))


def _needs_key(dataset_name: str) -> "AcquisitionResult":
    return AcquisitionResult(
        dataset_name=dataset_name,
        success=False,
        message=f"YouTube API key required for '{dataset_name}'.",
        requires_auth=True,
        auth_instructions=(
            "To set up the YouTube Data API:\n"
            "  1. Create a project at https://console.cloud.google.com/\n"
            "  2. Enable 'YouTube Data API v3'\n"
            "  3. Create an API key (no OAuth needed for public comments)\n"
            "  4. export YOUTUBE_API_KEY=...\n"
            "Default quota is 10,000 units/day; one page of 100 comments "
            "costs 1 unit."
        ),
        warnings=[{
            "level": "info",
            "primitive": "youtube_provider",
            "message": f"'{dataset_name}' needs a YouTube Data API key.",
        }],
    )


def _frame_for(source_config: dict, kwargs: dict, dataset_name: str):
    """(rows, refusal): the frame a source names, read and checked."""
    plot_dir = kwargs.get("plot_dir")
    if plot_dir is None:
        return None, AcquisitionResult(
            dataset_name=dataset_name, success=False,
            message="a frame is named, but no plot directory was given to find it in")
    rows, problems = read_frame(Path(plot_dir) / source_config["frame"],
                                channel_types(kwargs.get("crosswalks_root")))
    if problems:
        return None, AcquisitionResult(
            dataset_name=dataset_name, success=False,
            message="the video frame is refused: " + "; ".join(problems))
    return rows, None


def _write_json(path: Path, doc: dict) -> None:
    """write whole or not at all: a part half-written by a dropped connection
    must never be read back as a section. ~"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w") as fh:
        json.dump(doc, fh)
    os.replace(tmp, path)


class YouTubeCommentsProvider(Provider):
    """Acquires comment threads from the YouTube Data API v3."""

    @property
    def name(self) -> str:
        return "YouTube Data API (comments)"

    def can_handle(self, source_config: dict) -> bool:
        return (
            source_config.get("type") == "api"
            and source_config.get("provider") == "youtube_comments"
        )

    # ──────────────────────────────────────────────────────────────────────
    # fetch
    # ──────────────────────────────────────────────────────────────────────

    def _page(self, requests, path: str, params: dict, timeout: int = 60):
        """One API call. Returns (doc, error_reason). Never raises for an
        API-level refusal: a disabled comment section is a FACT about the
        video, not a failure of acquisition, and it has to reach provenance
        intact rather than as an exception string."""
        resp = requests.get(f"{API_ROOT}/{path}", params=params, timeout=timeout)
        if resp.status_code == 403:
            try:
                reason = resp.json()["error"]["errors"][0].get("reason", "forbidden")
            except Exception:
                reason = "forbidden"
            return None, reason
        if resp.status_code == 404:
            return None, "notFound"
        resp.raise_for_status()
        return resp.json(), None

    def _fetch_replies(self, requests, parent_id: str,
                       key: str) -> tuple[list, int, str | None]:
        """Full reply chain for one top-level comment.

        commentThreads.list returns at most ~5 replies inline no matter what
        is asked of it. Taking those as the whole thread would understate
        reply volume on exactly the threads that drew the most argument ~ the
        same silent truncation as a FeatureServer page read as a full layer.
        So any thread claiming more replies than came inline is re-fetched
        in full through comments.list.

        Returns (replies, calls, reason). reason is None on a clean fetch and
        the API's refusal reason otherwise (e.g. quotaExceeded). A failed
        re-fetch must say so: dropping the reason here is how a thread loses
        its replies without anyone being told.
        """
        out, calls, token, reason = [], 0, None, None
        while True:
            params = {"part": "snippet", "parentId": parent_id,
                      "maxResults": PAGE_SIZE, "key": key, "textFormat": "plainText"}
            if token:
                params["pageToken"] = token
            doc, reason = self._page(requests, "comments", params)
            calls += 1
            if doc is None:
                break
            out.extend(doc.get("items") or [])
            token = doc.get("nextPageToken")
            if not token:
                break
        return out, calls, reason

    def _fetch_video(self, requests, video_id: str, key: str,
                     max_threads: int | None) -> dict:
        """Every comment thread on one video, with its full reply chains."""
        threads: list = []
        token, calls, reason = None, 0, None

        while True:
            params = {"part": "snippet,replies", "videoId": video_id,
                      "maxResults": PAGE_SIZE, "order": "time",
                      "key": key, "textFormat": "plainText"}
            if token:
                params["pageToken"] = token

            doc, reason = self._page(requests, "commentThreads", params)
            calls += 1
            if doc is None:
                break

            page = doc.get("items") or []
            threads.extend(page)
            token = doc.get("nextPageToken")

            # stop on absence of a token, not on a short page: YouTube will
            # return fewer than maxResults and still hand back a token.
            if not token:
                break
            if max_threads is not None and len(threads) >= max_threads:
                reason = "stopped_at_max_threads"
                break

        records: list[dict] = []
        reply_calls = 0
        reply_failures: list[dict] = []
        for t in threads:
            top = t.get("snippet", {}).get("topLevelComment", {})
            tsnip = top.get("snippet", {})
            records.append(self._record(top.get("id"), tsnip, video_id, parent_id=None))

            declared = t.get("snippet", {}).get("totalReplyCount", 0) or 0
            inline = (t.get("replies") or {}).get("comments") or []

            if declared > len(inline):
                full, c, r_reason = self._fetch_replies(requests, top.get("id"), key)
                reply_calls += c
                if r_reason is None:
                    source = full
                else:
                    # The re-fetch failed partway (or at once). Keep whichever
                    # set is larger so a failure never leaves a thread with
                    # FEWER replies than it arrived with, and record it.
                    source = full if len(full) >= len(inline) else inline
                    reply_failures.append({
                        "thread_id": top.get("id"),
                        "reason": r_reason,
                        "declared_replies": declared,
                        "kept_replies": len(source),
                    })
            else:
                source = inline

            for r in source:
                records.append(self._record(r.get("id"), r.get("snippet", {}),
                                            video_id, parent_id=top.get("id")))

        # Three outcomes, never two. "refused" means nothing came back;
        # "partial" means comments came back but the record is incomplete,
        # either because thread paging stopped early or because some reply
        # chains failed. Calling a partial video "refused" hides real data;
        # calling it "ok" hides the gap.
        if not records:
            status = "refused"
        elif reason or reply_failures:
            status = "partial"
        else:
            status = "ok"

        return {
            "video_id": video_id,
            "records": records,
            "thread_count": len(threads),
            "comment_count": len(records),
            "api_calls": calls + reply_calls,
            "status": status,
            "reason": reason,                 # thread-level stop reason, if any
            "reply_failures": reply_failures, # per-thread reply gaps, if any
        }

    @staticmethod
    def _record(cid, snip: dict, video_id: str, parent_id: str | None) -> dict:
        """One comment, flattened to the fields the corpus needs.

        Author CHANNEL ID is kept because it is the only stable handle for
        'same account, two comments' and the sampling design needs that.
        Display name and avatar are dropped: they identify a person and the
        analysis never asks who anyone is.
        """
        return {
            "comment_id": cid,
            "video_id": video_id,
            "parent_id": parent_id,
            "text": snip.get("textOriginal") or snip.get("textDisplay"),
            "published_at": snip.get("publishedAt"),
            "updated_at": snip.get("updatedAt"),
            "like_count": snip.get("likeCount"),
            "author_channel_id": (snip.get("authorChannelId") or {}).get("value"),
        }

    # ──────────────────────────────────────────────────────────────────────
    # acquire
    # ──────────────────────────────────────────────────────────────────────

    @staticmethod
    def parts_dir(cache_path: Path) -> Path:
        """where a payload's parts live: beside it, under its own name, so two
        pulls (a capped pilot, the corpus) never share a part. ~"""
        cache_path = Path(cache_path)
        return cache_path.parent / cache_path.stem

    @staticmethod
    def _reusable(part: dict | None) -> bool:
        """a part is reused only when it is settled: whole AND uncapped, or
        refused for a reason that is a fact about the video (comments off, the
        video gone). a capped pilot slice says ok about the slice it took,
        never about the section. ~"""
        if not part or part.get("max_threads") is not None:
            return False
        return part.get("status") == "ok" or (
            part.get("status") == "refused" and part.get("reason") in SETTLED_REFUSALS)

    def acquire(self, source_config, cache_path, dataset_name, **kwargs):
        import requests

        key = _api_key(source_config, kwargs)
        if not key:
            return _needs_key(dataset_name)

        candidates = 0
        if source_config.get("frame"):
            rows, refusal = _frame_for(source_config, kwargs, dataset_name)
            if refusal:
                return refusal
            video_ids = included_ids(rows)
            candidates = sum(1 for r in rows if r["decision"] == "candidate")
            if not video_ids:
                return AcquisitionResult(
                    dataset_name=dataset_name, success=False,
                    message="the video frame includes no video yet")
        else:
            # the pilot's door (tests/pilot_pull.py): ids named directly.
            video_ids = source_config.get("video_ids") or (
                [source_config["video_id"]] if source_config.get("video_id") else [])
            if not video_ids:
                return AcquisitionResult(
                    dataset_name=dataset_name, success=False,
                    message="YouTube source names no frame, 'video_ids' or 'video_id'.")

        cache_path = Path(cache_path)
        parts = self.parts_dir(cache_path)
        max_threads = source_config.get("max_threads_per_video")
        started = time.time()

        reused, fetched, not_attempted = [], [], []
        api_calls, quota_hit = 0, False
        try:
            for vid in video_ids:
                part_path = parts / f"{vid}.json"
                part = json.loads(part_path.read_text()) if part_path.is_file() else None
                if self._reusable(part) and max_threads is None:
                    reused.append(vid)
                    continue
                if quota_hit:
                    # every further call would be refused the same way; asking
                    # anyway spends nothing useful and clutters the record.
                    not_attempted.append(vid)
                    continue
                logger.info(f"  YouTube: commentThreads for {vid}")
                res = self._fetch_video(requests, vid, key, max_threads)
                api_calls += res["api_calls"]
                res["fetched_at"] = datetime.now(timezone.utc).isoformat()
                res["max_threads"] = max_threads
                _write_json(part_path, res)
                fetched.append(vid)
                if res["reason"] == "quotaExceeded" or any(
                        f["reason"] == "quotaExceeded" for f in res["reply_failures"]):
                    quota_hit = True
        except Exception as e:
            return AcquisitionResult(
                dataset_name=dataset_name,
                success=False,
                message=f"YouTube fetch failed: {e} (parts already written are kept)",
            )

        # the payload is rebuilt from the parts of the videos this pull names,
        # every time, so a part from a video since excluded can never leak in.
        sections, records = [], []
        for vid in video_ids:
            part_path = parts / f"{vid}.json"
            if not part_path.is_file():
                sections.append({"video_id": vid, "status": "not_attempted",
                                 "reason": "quotaExceeded", "comment_count": 0,
                                 "fetched_at": None})
                continue
            part = json.loads(part_path.read_text())
            records.extend(part.get("records") or [])
            sections.append({k: part.get(k) for k in (
                "video_id", "status", "reason", "comment_count", "thread_count",
                "fetched_at", "max_threads")} | {"reply_failures": len(part.get("reply_failures") or [])})

        refused = [s for s in sections if s["status"] == "refused"]
        partial = [s for s in sections if s["status"] == "partial"]
        missing = [s for s in sections if s["status"] == "not_attempted"]
        complete = [s["video_id"] for s in sections
                    if s["status"] == "ok" and s.get("max_threads") is None]
        settled = complete + [s["video_id"] for s in refused
                              if s["reason"] in SETTLED_REFUSALS and s.get("max_threads") is None]

        # Every video refusing is not a thin corpus, it is no corpus. Writing
        # an empty file here would let a case enter the registry looking
        # acquired.
        if not records:
            return AcquisitionResult(
                dataset_name=dataset_name,
                success=False,
                message=("no comments returned for any declared video "
                         f"({len(refused)} refused, {len(missing)} not attempted)"),
                provenance={"sections": sections},
                warnings=[{
                    "level": "critical",
                    "primitive": "youtube_provider",
                    "message": f"'{dataset_name}' acquired nothing.",
                }],
            )

        payload = {
            "dataset": dataset_name,
            "source": "youtube_data_api_v3",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "case_id": source_config.get("case_id"),
            "videos": list(video_ids),
            # each section's own snapshot date: what moderators removed before
            # it was pulled is invisible, so when it was pulled is a variable.
            "sections": sections,
            "comments": records,
        }
        _write_json(cache_path, payload)
        size = cache_path.stat().st_size

        warnings = []
        if candidates:
            warnings.append({
                "level": "info", "primitive": "youtube_provider",
                "message": (f"the frame still holds {candidates} candidate(s); "
                            f"they are not pulled until decided"),
            })
        if refused:
            warnings.append({
                "level": "warning", "primitive": "youtube_provider",
                "message": (f"{len(refused)} of {len(video_ids)} sections returned "
                            f"nothing: " + "; ".join(
                                f"{r['video_id']} ({r['reason'] or 'empty'})" for r in refused)),
            })
        if partial:
            warnings.append({
                "level": "warning", "primitive": "youtube_provider",
                "message": (f"{len(partial)} of {len(video_ids)} sections are "
                            f"INCOMPLETE: " + "; ".join(
                                f"{p['video_id']} ({p['comment_count']} comments"
                                + (f", stopped: {p['reason']}" if p['reason'] else "")
                                + (f", {p['reply_failures']} reply chain(s) failed"
                                   if p['reply_failures'] else "")
                                + ")" for p in partial)),
            })
        if missing:
            warnings.append({
                "level": "warning", "primitive": "youtube_provider",
                "message": (f"the quota ran out: {len(missing)} section(s) not yet "
                            f"pulled. run again with --fetch after the quota resets; "
                            f"whole parts are kept and not pulled twice"),
            })

        return AcquisitionResult(
            dataset_name=dataset_name,
            success=True,
            path=str(cache_path),
            size_bytes=size,
            message=(f"{len(records)} comments across {len(video_ids)} section(s): "
                     f"{len(fetched)} pulled now, {len(reused)} kept from earlier, "
                     f"{len(complete)} whole; {api_calls} API call(s) this run "
                     f"~ {size / 1024 / 1024:.1f} MB"),
            warnings=warnings,
            # the request, never the credential
            provenance={
                "api": "youtube/v3/commentThreads",
                "fetched_at": payload["fetched_at"],
                "case_id": source_config.get("case_id"),
                "frame": source_config.get("frame"),
                "videos_requested": list(video_ids),
                "videos_complete": complete,
                # what staleness reads (D-443): a video the frame includes and
                # this list lacks is a holding that cannot answer its declaration.
                # a section with comments off is settled, recorded, not dropped.
                "videos_settled": settled,
                "videos_pulled_now": fetched,
                "videos_reused": reused,
                "sections": sections,
                "comment_count": len(records),
                "top_level_count": sum(1 for r in records if r["parent_id"] is None),
                "reply_count": sum(1 for r in records if r["parent_id"] is not None),
                "api_calls": api_calls,
                "quota_units_estimate": api_calls,
                "page_size": PAGE_SIZE,
                "max_threads_per_video": max_threads,
                "duration_seconds": round(time.time() - started, 1),
            },
        )

    # ──────────────────────────────────────────────────────────────────────
    # discover
    # ──────────────────────────────────────────────────────────────────────

    def discover(self, bbox, semantic_types=None, **kwargs):
        """Not offered.

        Discovery here answers 'what is available for this bounding box',
        and a comment corpus has no bounding box. Which videos constitute a
        case is a research judgment recorded in the case registry, not
        something a provider should guess from a search ranking.
        """
        return []


class YouTubeVideoFactsProvider(Provider):
    """The facts of every video in a frame, from videos.list (D-444).

    One read does three jobs: the comment counts plan the quota before the
    pull spends any; the publish dates and channels are the sections'
    covariates (X_j); and a missing count or a missing video is evidence for
    an exclusion. Every row of the frame is read, candidates and exclusions
    too, at 1 unit per 50 videos.

    A missing commentCount usually means comments are off, but only the
    comment pull's own refusal (commentsDisabled) is the record of it: here
    it is a hint, written as comment_count_shown = no. ~
    """

    COLUMNS = ["video_id", "found", "title", "channel_id", "channel_title",
               "published_at", "comment_count", "comment_count_shown",
               "view_count", "duration_seconds", "fetched_at"]

    @property
    def name(self) -> str:
        return "YouTube Data API (video facts)"

    def can_handle(self, source_config: dict) -> bool:
        return (source_config.get("type") == "api"
                and source_config.get("provider") == "youtube_video_facts")

    def acquire(self, source_config, cache_path, dataset_name, **kwargs):
        import requests

        key = _api_key(source_config, kwargs)
        if not key:
            return _needs_key(dataset_name)
        if not source_config.get("frame"):
            return AcquisitionResult(dataset_name=dataset_name, success=False,
                                     message="the facts source names no frame")
        rows, refusal = _frame_for(source_config, kwargs, dataset_name)
        if refusal:
            return refusal
        ids = [r["video_id"] for r in rows]
        if not ids:
            return AcquisitionResult(dataset_name=dataset_name, success=False,
                                     message="the video frame has no rows yet")

        fetched_at = datetime.now(timezone.utc).isoformat()
        found, calls = {}, 0
        for i in range(0, len(ids), FACTS_BATCH):
            batch = ids[i:i + FACTS_BATCH]
            resp = requests.get(f"{API_ROOT}/videos", timeout=60, params={
                "part": "snippet,statistics,contentDetails", "id": ",".join(batch),
                "maxResults": FACTS_BATCH, "key": key})
            calls += 1
            if resp.status_code == 403:
                try:
                    reason = resp.json()["error"]["errors"][0].get("reason", "forbidden")
                except Exception:
                    reason = "forbidden"
                return AcquisitionResult(dataset_name=dataset_name, success=False,
                                         message=f"videos.list refused: {reason}")
            resp.raise_for_status()
            for item in resp.json().get("items") or []:
                found[item["id"]] = item

        out = []
        for vid in ids:
            item = found.get(vid)
            if item is None:
                # deleted, private, or a mistyped id: absence is the fact.
                out.append({"video_id": vid, "found": "no", "fetched_at": fetched_at})
                continue
            snip, stats = item.get("snippet") or {}, item.get("statistics") or {}
            seconds = iso_duration_seconds((item.get("contentDetails") or {}).get("duration"))
            shown = "commentCount" in stats
            out.append({
                "video_id": vid, "found": "yes",
                "title": snip.get("title"),
                "channel_id": snip.get("channelId"),
                "channel_title": snip.get("channelTitle"),
                "published_at": snip.get("publishedAt"),
                "comment_count": stats.get("commentCount", "") if shown else "",
                "comment_count_shown": "yes" if shown else "no",
                "view_count": stats.get("viewCount", ""),
                "duration_seconds": "" if seconds is None else seconds,
                "fetched_at": fetched_at,
            })

        cache_path = Path(cache_path)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=self.COLUMNS, restval="")
            writer.writeheader()
            writer.writerows(out)

        include = set(included_ids(rows))
        planned = sum(int(r["comment_count"]) for r in out
                      if r["video_id"] in include and r.get("comment_count"))
        # a floor, not a forecast: a page holds up to 100 threads, and replies
        # beyond the five that come inline cost their own pages on top.
        floor_units = sum(-(-int(r["comment_count"]) // PAGE_SIZE) for r in out
                          if r["video_id"] in include and r.get("comment_count"))
        missing = [r["video_id"] for r in out if r["found"] == "no"]
        hidden = [r["video_id"] for r in out if r["found"] == "yes"
                  and r["comment_count_shown"] == "no"]

        warnings = []
        if missing:
            warnings.append({"level": "warning", "primitive": "youtube_provider",
                             "message": f"{len(missing)} video(s) not found: {', '.join(missing)}"})
        if hidden:
            warnings.append({"level": "info", "primitive": "youtube_provider",
                             "message": (f"{len(hidden)} video(s) show no comment count, "
                                         f"usually because comments are off: {', '.join(hidden)}")})

        return AcquisitionResult(
            dataset_name=dataset_name,
            success=True,
            path=str(cache_path),
            size_bytes=cache_path.stat().st_size,
            message=(f"facts for {len(ids)} video(s) in {calls} call(s); the "
                     f"{len(include)} included hold about {planned:,} comments, "
                     f"so the pull needs at least {floor_units:,} units"),
            warnings=warnings,
            provenance={
                "api": "youtube/v3/videos",
                "fetched_at": fetched_at,
                "frame": source_config["frame"],
                "videos_requested": ids,
                "videos_found": len(ids) - len(missing),
                "videos_not_found": missing,
                "count_hidden": hidden,
                "api_calls": calls,
                "included_comment_count": planned,
                "pull_units_floor": floor_units,
            },
        )
