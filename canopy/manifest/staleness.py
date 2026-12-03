"""
canopy/manifest/staleness.py

ACQ-4 ~ a source declared differently than it was acquired is stale.

the manifest is the declaration; the changelog is the record of what was
fetched. an indicator source declares its indicators, the registry says which
variables those need (each value, its margin, and since Sprint 02 the count it
rests on), and the acquisition recorded `variables_requested`. when the
declaration now needs a variable the acquisition never asked for, the holding
on disk cannot answer what the manifest says it can, and "you already have
this" would be the wrong thing to say. this says which variables are missing.

only providers that record `variables_requested` can be judged; for any other
source this answers None, meaning "cannot tell", never "fresh". ~

the YouTube providers are judged the same way against the plot's video frame
(D-443). a frame grows while videos are chosen, and a holding already on disk
would otherwise be called present forever: the comments are stale while any
included video is not yet settled (`videos_settled`: whole, or refused for
a reason that is a fact about the video, such as comments being off), and the facts while any
row of the frame was never read (`videos_requested`). ~
"""

from __future__ import annotations

from pathlib import Path

import yaml


def last_acquisition(changelog_path: Path, dataset_name: str,
                     key: str = "variables_requested") -> dict | None:
    """the provenance of the most recent recorded acquisition of a dataset that
    records `key`."""
    if not changelog_path.is_file():
        return None
    entries = yaml.safe_load(changelog_path.read_text()) or []
    for entry in reversed(entries if isinstance(entries, list) else []):
        for change in reversed(entry.get("changes") or []):
            prov = change.get("provenance") or {}
            if change.get("dataset") == dataset_name and key in prov:
                return prov
    return None


def staleness(dataset, changelog_path: Path) -> dict | None:
    """None when staleness cannot be judged for this source. otherwise
    {"stale": bool, "missing": [...], "message": str}."""
    source = dataset.source or {}
    if source.get("provider") in ("youtube_comments", "youtube_video_facts"):
        return _youtube_staleness(dataset, source, changelog_path)
    if source.get("provider") == "youtube_search":
        return _search_staleness(dataset, source, changelog_path)
    if source.get("provider") != "census_acs":
        return None
    from canopy.providers.census_acs import CensusACSProvider
    needed, problems = CensusACSProvider.resolve_variables(source)
    if problems:
        return {"stale": True, "missing": [],
                "message": "the declaration cannot be resolved: " + "; ".join(problems)}
    acquired = last_acquisition(changelog_path, dataset.name)
    if acquired is None:
        return {"stale": True, "missing": list(needed),
                "message": ("no recorded acquisition says which variables were "
                            "fetched, so the holding cannot be shown to match its "
                            "declaration")}
    requested = set(acquired.get("variables_requested") or [])
    missing = [v for v in needed if v not in requested]
    if not missing:
        return {"stale": False, "missing": [], "message": "acquired as declared"}
    return {"stale": True, "missing": missing,
            "message": (f"declared differently than acquired: the declaration now "
                        f"needs {', '.join(missing)}, which the last acquisition "
                        f"({acquired.get('vintage_window', 'unknown vintage')}) did "
                        f"not request. re-acquire with --fetch")}


def _youtube_staleness(dataset, source: dict, changelog_path: Path) -> dict | None:
    """the frame's videos against the last acquisition's record of them."""
    if not source.get("frame"):
        return None             # the pilot's door names ids, not a frame
    from canopy.providers.youtube import channel_types, included_ids, read_frame
    rows, problems = read_frame(Path(changelog_path).parent / source["frame"],
                                channel_types())
    if problems:
        return {"stale": True, "missing": [],
                "message": "the video frame cannot be read: " + "; ".join(problems)}
    comments = source.get("provider") == "youtube_comments"
    needed = included_ids(rows) if comments else [r["video_id"] for r in rows]
    key = "videos_settled" if comments else "videos_requested"
    acquired = last_acquisition(changelog_path, dataset.name, key=key)
    if acquired is None:
        return {"stale": True, "missing": list(needed),
                "message": "no recorded acquisition says which videos were fetched"}
    have = set(acquired.get(key) or [])
    missing = [v for v in needed if v not in have]
    if not missing:
        return {"stale": False, "missing": [], "message": "acquired as declared"}
    what = "not yet settled" if comments else "never read"
    return {"stale": True, "missing": missing,
            "message": (f"{len(missing)} video(s) in the frame are {what}: "
                        f"{', '.join(missing[:5])}{' ...' if len(missing) > 5 else ''}. "
                        f"re-acquire with --fetch")}


def _search_staleness(dataset, source: dict, changelog_path: Path) -> dict | None:
    """the search seed's declaration against the last search's (D-448). a
    search is a snapshot, so the log is stale only when the declaration
    changed, never because time passed. ~"""
    if not source.get("seed"):
        return None
    from canopy.providers.youtube_search import search_declaration
    try:
        _, digest = search_declaration(source["seed"])
    except (ValueError, FileNotFoundError, KeyError) as e:
        return {"stale": True, "missing": [], "message": f"the search seed cannot be read: {e}"}
    acquired = last_acquisition(changelog_path, dataset.name, key="search_hash")
    if acquired is None:
        return {"stale": True, "missing": [], "message": "never searched"}
    if acquired.get("search_hash") == digest:
        return {"stale": False, "missing": [], "message": "searched as declared"}
    return {"stale": True, "missing": [],
            "message": (f"the search seed changed since the last snapshot "
                        f"({acquired.get('search_hash')} -> {digest}); re-acquire with "
                        f"--fetch to add a new snapshot")}
