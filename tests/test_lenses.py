"""
tests/test_lenses.py ~ the lenses (zip 9b2, D-383 to D-386, D-390)

the lanes are read from the repo's own seeds, so a seed that breaks a rule
fails here: a CII indicator joins a pillar only through the chain (D-383);
carriers are never in a pillar (D-384); every member of a lane of ours is
named with its reason, declares a direction, and is a share or a rate, never a
count (D-385). a lens is read from a fake bucket of joined copies and written
to the door's fake portal: one group per level, the first visible, only its
first measure on; a copy still to draw is named with its command and stops the
write (LENS-1); an empty lane holds the orientation copy and says so; the door
owns the whole lens, records it by hash, and `--check` reads it so (D-380).
every member of a lane is listed with the levels it is drawn at, or why it
is not drawn, in the item and the dry run alike (D-406). Maine draws county
broadband from its experiment's own values (D-407), and every pillar's
counties from CII's published file (D-409).

the bucket, the portal and the gate are the door's fakes (test_publish_door.py),
loaded by path so its tests are not collected twice. ~
"""

from __future__ import annotations

import html
import importlib.util
import json
import shutil
from pathlib import Path

import pytest
import yaml

from canopy.aws import display, s3
from canopy.expose import lenses
from canopy.expose import publish as door
from canopy.expose.targets import PublishRefusal, registered
from canopy.expose.targets.arcgis_places import map_sha256
from canopy.expose.targets.arcgis_webmap import DIRECTIONS

_spec = importlib.util.spec_from_file_location(
    "_door_fakes", Path(__file__).with_name("test_publish_door.py"))
fakes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fakes)

REPO = Path(__file__).resolve().parents[1]
DOMAIN, PLOT = fakes.DOMAIN, "demo"
BASE = f"https://{DOMAIN}"
NOTE = {"census_note": "the boundary is the Census Bureau's"}
TOWNS, COUNTIES = "outline_towns_outline", "outline_counties_outline"
T_LANG, C_LANG = "cousub_language_derive_values", "county_language_derive_values"


# ── the seeds, as the repo holds them ────────────────────────────────────
def test_the_chain_places_ciis_own_three_where_cii_does():
    chain = lenses.pillar_chain(REPO, "cii_2026_equal_chips")
    assert chain["cii_broadband"] == "news_information"
    assert chain["cii_rent_burden"] == "health_opportunity"
    assert chain["cii_no_vehicle"] == "health_opportunity"
    weights = yaml.safe_load((REPO / "seeds/weights/cii_2026_equal_chips.yml").read_text())
    assert set(chain.values()) <= set(weights["pillars"])


def test_every_lane_keeps_the_seeds_rules():
    lanes = lenses.load_lanes(REPO)
    indicators = lenses.load_indicators(REPO)
    chain = lenses.pillar_chain(REPO, "cii_2026_equal_chips", indicators)
    weights = yaml.safe_load((REPO / "seeds/weights/cii_2026_equal_chips.yml").read_text())
    assert {k for k, v in lanes.items() if v["kind"] == "pillar"} == set(weights["pillars"])
    seen = {}
    for lane, the in lanes.items():
        for ind, m in the["members"].items():
            assert ind not in seen, f"{ind} is in {seen.get(ind)} and {lane}"
            seen[ind] = lane
            body = indicators[ind]
            assert body.get("direction") in DIRECTIONS, ind
            assert m["reason"].strip(), ind
            if the["kind"] == "ours":
                assert not lenses.is_count(body.get("unit")), f"{ind} is a count"
                assert m["placed_by"] == "rewildingcities"
                assert body.get("defined_by") == "rewildingcities", ind
                assert body.get("role") == the["role"], ind
                assert ind not in chain, f"{ind} replicates CII, so it is CII's to place"
            else:
                assert m["placed_by"] == "replicates" and chain[ind] == lane


def test_our_carriers_are_never_in_a_pillar():
    """D-384: our carriers are their own lane. CII's own carrier measures (library
    visits, journalist equivalents) stay in the pillar CII places them in."""
    lanes = lenses.load_lanes(REPO)
    carriers = {i for i, b in lenses.load_indicators(REPO).items()
                if b.get("role") == "carrier" and b.get("defined_by") == "rewildingcities"}
    in_pillars = {i for v in lanes.values() if v["kind"] == "pillar" for i in v["members"]}
    assert carriers and not carriers & in_pillars
    assert set(lanes["carriers"]["members"]) <= carriers


def test_an_indicator_declared_twice_is_refused(tmp_path):
    d = tmp_path / "seeds" / "indicators"
    d.mkdir(parents=True)
    for name in ("a.yml", "b.yml"):
        (d / name).write_text(yaml.safe_dump({"indicators": {"x": {"unit": "percent"}}}))
    with pytest.raises(PublishRefusal):
        lenses.load_indicators(tmp_path)


def test_counts_are_told_apart_from_what_a_lens_draws():
    for unit in ("count", "persons", "households", None):
        assert lenses.is_count(unit), unit
    for unit in ("percent_of_households", "per_1000_persons", "years", "score", "days"):
        assert not lenses.is_count(unit), unit


def test_a_pillars_count_is_named_and_never_drawn():
    lanes = lenses.load_lanes(REPO)
    indicators = lenses.load_indicators(REPO)
    assert "cii_pub_news_outlets" in lanes["news_information"]["members"]
    assert lenses.is_count(indicators["cii_pub_news_outlets"]["unit"])


# ── a garden and a bucket of joined copies ───────────────────────────────
def garden(tmp_path, tables=None, sharing="private"):
    root = fakes.garden(tmp_path, {"test": {
        "kind": "arcgis", "portal": fakes.PORTAL, "owner": "RDS_NU",
        "owner_kind": "institutional", "folder": "rc test", "sharing": sharing, "groups": []}})
    for rel in ("seeds/indicators", "seeds/weights", "seeds/crosswalks/pillars"):
        shutil.copytree(REPO / rel, root / rel)
    plan = {"extent": [-71.1, 42.9, -66.9, 47.5], "tolerance": 250, "levels": {
        "cousub": {"outline": TOWNS, "tables": tables if tables is not None else [T_LANG]},
        "county": {"outline": COUNTIES, "tables": [C_LANG]}}}
    (root / "plots" / PLOT / "publish" / "lenses.yml").write_text(yaml.safe_dump(plan))
    return root


def _square(x, y, d=0.01):
    return [[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]


def _outline(pages, harvest, sha, markers=False):
    v = f"{BASE}/{s3.version_prefix(PLOT, harvest, sha)}"
    pages[f"{BASE}/{s3.pointer_key(PLOT, harvest)}"] = json.dumps(
        {"sha256": sha, "allow": "a" * 64, "data": "data.parquet"})
    pages[f"{v}/allow/{'a' * 64}.json"] = json.dumps({"gate": {
        "context_text": NOTE, "license": [{"dataset": "faces", "term": "geo"}]}})
    pages[f"{v}/envelope.json"] = json.dumps({"metadata": {"data_category": "vector"}})
    if markers:
        dk = s3.display_keys(PLOT, harvest, sha, "markers")
        pages[f"{BASE}/{dk['envelope']}"] = json.dumps({
            "metadata": {"derived_from": sha, "bbox": [-71.0, 43.0, -67.0, 47.5]},
            "provenance": [{"publication": [{"step": "marked", "detail": "16 places"}]}],
            "warnings": []})
        pages[f"{BASE}/{dk['geojson']}"] = json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-70.2, 44.1]},
             "properties": {"authority": "us_census_geoid", "code": "23001",
                            "name": "Androscoggin County"}}]})


def _joined(pages, table, tsha, outline, osha, level, values, *, standing=False, slim=None):
    """a values table's version and its copy joined on the outline's version."""
    v = f"{BASE}/{s3.version_prefix(PLOT, table, tsha)}"
    pages[f"{BASE}/{s3.pointer_key(PLOT, table)}"] = json.dumps(
        {"sha256": tsha, "allow": "b" * 64, "data": "data.parquet"})
    pages[f"{v}/allow/{'b' * 64}.json"] = json.dumps({"gate": {
        "context_text": NOTE, "license": [{"dataset": "acs", "term": "geo"}]}})
    pages[f"{v}/envelope.json"] = json.dumps({"metadata": {"data_category": "tabular"}})
    inds = sorted({i for row in values for i in row})
    held = sorted(set(inds) | {"some_other_measure"})
    # the full copy, which a lens reads as the index of what the table holds
    full = s3.display_keys(PLOT, table, tsha, display.joined_name(outline, osha, tolerance_m=250))
    pages[f"{BASE}/{full['envelope']}"] = json.dumps({"metadata": {
        "derived_from": tsha, "join": {"indicators": held}}})
    if slim is False:
        return
    for only in ([inds] if slim is None else slim):
        columns = {i: [f"{i}__value"] + ([f"{i}__percentile"] if standing else []) for i in only}
        name = display.joined_name(outline, osha, tolerance_m=250, only=only)
        dk = s3.display_keys(PLOT, table, tsha, name)
        pages[f"{BASE}/{dk['envelope']}"] = json.dumps({
            "metadata": {"derived_from": tsha, "bbox": [-71.0, 43.0, -67.0, 47.5],
                         "display_kind": "outlines",
                         "joined_to": {"harvest": outline, "sha256": osha, "level": level},
                         "join": {"indicators": only, "columns": columns, "only": only,
                                  "directions": {i: "higher_is_worse" for i in only}}},
            "provenance": [{"publication": [{"step": "joined", "detail": f"{len(values)} places"}]}],
            "warnings": []})
        feats = []
        for k, row in enumerate(values):
            props = {"authority": "us_census_geoid", "code": f"23{k:03d}", "name": f"Place {k}"}
            props.update({f"{i}__value": x for i, x in row.items() if i in only})
            feats.append({"type": "Feature", "properties": props,
                          "geometry": {"type": "Polygon", "coordinates": [_square(-70 + k / 10, 44)]}})
        pages[f"{BASE}/{dk['geojson']}"] = json.dumps({"type": "FeatureCollection", "features": feats})


def bucket(*, towns_sha="t" * 64, table_sha="1" * 64, draw_towns=True, standing=False,
           slim_towns=None):
    pages = {}
    _outline(pages, TOWNS, towns_sha)
    _outline(pages, COUNTIES, "c" * 64, markers=True)
    both = [{"limited_english_persons_share": 2.5, "limited_english_households": 1.0},
            {"limited_english_persons_share": 7.5, "limited_english_households": 3.0}]
    if draw_towns:
        _joined(pages, T_LANG, table_sha, TOWNS, towns_sha, "cousub", both, standing=standing,
                slim=slim_towns)
    else:
        v = f"{BASE}/{s3.version_prefix(PLOT, T_LANG, table_sha)}"
        pages[f"{BASE}/{s3.pointer_key(PLOT, T_LANG)}"] = json.dumps(
            {"sha256": table_sha, "allow": "b" * 64, "data": "data.parquet"})
        pages[f"{v}/allow/{'b' * 64}.json"] = json.dumps({"gate": {"context_text": NOTE}})
        pages[f"{v}/envelope.json"] = json.dumps({"metadata": {"data_category": "tabular"}})
    _joined(pages, C_LANG, "2" * 64, COUNTIES, "c" * 64, "county", both)
    return pages


def judge(envelope, *, plot, target, sharing_level, plot_dir):
    return {"decision": "allow", "record": {"sharing_level": sharing_level,
                                            "gate_version": "test", "context_text": NOTE,
                                            "license": []}}


class StoringPortal(fakes.FakePortal):
    """stores a whole float as an integer, as ArcGIS does (D-362)."""

    def post(self, url, data=None, headers=None, timeout=None):
        from canopy.expose.targets.arcgis_places import door_form
        if data and "text" in data:
            data = dict(data, text=json.dumps(door_form(json.loads(data["text"]))))
        return super().post(url, data=data, headers=headers, timeout=timeout)


def run(root, pages, portal, lane="our_barriers", *, write=True, **kw):
    return door.publish_lens(PLOT, lane, ["test"], root=root, write=write,
                             by="tester" if write else None, reason="a test" if write else None,
                             domain=DOMAIN, fetch=fakes.fetcher(pages), judge=judge,
                             kinds=registered(http=portal), ask=lambda p: "test-password",
                             now="2026-11-18T00:00:00+00:00", **kw)


def stored(portal):
    [item] = portal.items.values()
    return item, json.loads(item["text"])


# ── reading and building ─────────────────────────────────────────────────
def test_a_dry_run_names_each_level_and_signs_in_nowhere(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(), portal, write=False)
    said = "\n".join(o.lines)
    assert o.outcome == "would publish" and portal.calls == []
    assert "Towns: limited_english_persons_share, limited_english_households" in said
    assert "placed by rewildingCities" in said


def test_a_group_per_level_with_only_the_first_measure_on(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(), portal)
    assert o.outcome == "published"
    _, data = stored(portal)
    groups = data["operationalLayers"]
    assert [g["layerType"] for g in groups] == ["GroupLayer", "GroupLayer"]
    assert [g["visibility"] for g in groups] == [True, False]
    for g in groups:
        assert [l["visibility"] for l in g["layers"]] == [True, False]
        for l in g["layers"]:
            assert l["url"].startswith(BASE) and "featureCollection" not in l
            assert l["layerDefinition"]["drawingInfo"]["renderer"]["type"] == "classBreaks"


def test_the_lens_is_its_own_kind_recorded_by_its_hash(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(), portal)
    assert "SAME as sent" in "\n".join(o.lines)
    _, data = stored(portal)
    entry = door.read_record(root / "plots" / PLOT)["targets"]["test"]["lens/our_barriers"]
    assert entry["kind"] == "arcgis_lens_map" and entry["lane"] == "our_barriers"
    assert map_sha256(data) == entry["map_sha256"]
    assert set(entry["parents"]) == {f"cousub {T_LANG}", f"county {C_LANG}"}


def test_the_same_copies_twice_change_nothing(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    pages = bucket()
    run(root, pages, portal)
    [o] = run(root, pages, portal)
    assert o.outcome == "unchanged"


def test_a_new_outline_version_moves_the_whole_lens(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    [o] = run(root, bucket(towns_sha="u" * 64), portal)
    assert o.outcome == "updated" and "the whole map" in "\n".join(o.lines)


def test_a_copy_still_to_draw_is_named_and_stops_the_write(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(draw_towns=False), portal)
    said = "\n".join(o.lines)
    assert o.outcome == "refused" and portal.items == {}
    assert f"canonical {PLOT} {T_LANG} --display --join {TOWNS} --tolerance 250 --write" in said
    assert "LENS-1" in said


def test_a_table_never_written_is_named_with_both_commands(tmp_path):
    root, portal = garden(tmp_path, tables=[T_LANG, "cousub_derive_values"]), StoringPortal()
    [o] = run(root, bucket(), portal, write=False)
    said = "\n".join(o.lines)
    assert "cousub_derive_values is not written" in said and o.outcome == "refused"


def test_a_standing_is_never_drawn_on_a_lens(tmp_path):
    root = garden(tmp_path)
    with pytest.raises(PublishRefusal) as e:
        run(root, bucket(standing=True), StoringPortal(), write=False)
    assert "D-365" in e.value.reason


def test_an_empty_lane_holds_no_layer_and_says_so(tmp_path):
    """D-400: a dot on a map reads as data, so an empty lens draws nothing."""
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(), portal, lane="civic_participation")
    assert o.outcome == "published"
    assert "nothing for the gate to judge" in "\n".join(o.lines)
    item, data = stored(portal)
    assert data["operationalLayers"] == []
    assert "No measure is placed in this lens yet" in item["description"]
    assert data["initialState"]["viewpoint"]["targetGeometry"]["xmin"] < 0


def test_every_layer_reads_its_lanes_slim_copy_at_the_plans_tolerance(tmp_path):
    """D-394, D-396: the places map's 250 m, and the lane's columns alone."""
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    _, data = stored(portal)
    key = display.only_key(["limited_english_households", "limited_english_persons_share"])
    urls = [l["url"] for g in data["operationalLayers"] for l in g["layers"]]
    assert urls and all(u.endswith(f"_web_250m_only_{key}.geojson") for u in urls)
    fields = {f["name"] for g in data["operationalLayers"] for l in g["layers"]
              for f in l["layerDefinition"]["fields"]}
    assert not any(f.startswith("some_other_measure") for f in fields)


def test_a_slim_copy_still_to_draw_is_named_with_its_only_command(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(slim_towns=False), portal, write=False)
    said = "\n".join(o.lines)
    assert o.outcome == "refused"
    assert (f"canonical {PLOT} {T_LANG} --display --join {TOWNS} --tolerance 250 --only "
            f"limited_english_households,limited_english_persons_share --write") in said


def test_an_unknown_lane_is_refused(tmp_path):
    root = garden(tmp_path)
    with pytest.raises(PublishRefusal):
        run(root, bucket(), StoringPortal(), lane="vibes", write=False)


def test_check_reads_a_lens_by_its_hash(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    kinds = registered(http=portal)
    [o] = door.check(PLOT, ["test"], root=root, kinds=kinds, ask=lambda p: "test-password")
    assert o.outcome == "as recorded", o.lines
    item, data = stored(portal)
    data["operationalLayers"][0]["title"] = "renamed by hand"
    item["text"] = json.dumps(data)
    [o] = door.check(PLOT, ["test"], root=root, kinds=kinds, ask=lambda p: "test-password")
    assert o.outcome == "differs" and "changed by hand" in "\n".join(o.lines)


def test_a_lens_changed_by_hand_is_refused_on_the_next_move(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    item, data = stored(portal)
    data["baseMap"] = {"title": "a person's basemap"}
    item["text"] = json.dumps(data)
    [o] = run(root, bucket(towns_sha="u" * 64), portal)
    assert o.outcome == "refused" and "lens was changed by hand" in "\n".join(o.lines)


# ── --restore (D-395) ───────────────────────────────────────────────────
def _saved_in_map_viewer(portal):
    """what session 6 found: a person saves the lens in Map Viewer, which adds a
    Sketch layer and renames it."""
    item, data = stored(portal)
    data["operationalLayers"].append({"id": "sketch", "title": "Sketch", "layerType": "GraphicsLayer"})
    item["text"] = json.dumps(data)
    item["title"] = "renamed in Map Viewer"


def test_restore_writes_the_whole_lens_back_into_the_same_item(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    [before] = portal.items
    _saved_in_map_viewer(portal)
    [o] = run(root, bucket(), portal, restore=True)
    said = "\n".join(o.lines)
    assert o.outcome == "updated" and "--restore, D-395" in said and "SAME as sent" in said
    assert list(portal.items) == [before]
    _, data = stored(portal)
    assert all(l.get("title") != "Sketch" for l in data["operationalLayers"])
    [c] = door.check(PLOT, ["test"], root=root, kinds=registered(http=portal),
                     ask=lambda p: "test-password")
    assert c.outcome == "as recorded", c.lines


def test_without_restore_a_hand_change_with_nothing_owed_is_left_and_said_by_check(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    _saved_in_map_viewer(portal)
    [o] = run(root, bucket(), portal)
    assert o.outcome == "unchanged"
    [c] = door.check(PLOT, ["test"], root=root, kinds=registered(http=portal),
                     ask=lambda p: "test-password")
    assert c.outcome == "differs" and "--restore" in "\n".join(c.lines)


def test_restore_on_an_item_as_recorded_writes_nothing(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    n = len(portal.posts("/update"))
    [o] = run(root, bucket(), portal, restore=True)
    assert o.outcome == "unchanged" and len(portal.posts("/update")) == n
    assert "stands as recorded" in "\n".join(o.lines)


def test_replace_remakes_a_deleted_lens_even_when_nothing_is_owed(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    portal.items.clear()
    [o] = run(root, bucket(), portal, replace=True)
    assert o.outcome == "published" and len(portal.items) == 1


def test_a_title_changed_by_hand_is_said_and_restored(tmp_path):
    """D-398: the door owns a whole map's title; session 6's rename survived a
    restore because nothing read it."""
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    item, _ = stored(portal)
    door_title = item["title"]
    item["title"] = "renamed in Map Viewer"
    kinds = registered(http=portal)
    [c] = door.check(PLOT, ["test"], root=root, kinds=kinds, ask=lambda p: "test-password")
    assert c.outcome == "differs" and "renamed in Map Viewer" in "\n".join(c.lines)
    [o] = run(root, bucket(), portal, restore=True)
    assert o.outcome == "updated" and item["title"] == door_title
    [c] = door.check(PLOT, ["test"], root=root, kinds=kinds, ask=lambda p: "test-password")
    assert c.outcome == "as recorded", c.lines


# ── carriers: markers at towns, rates at counties (D-399) ───────────────
CARRIER_T = "libraries_counts_values"


def _carriers(pages, *, towns_markers=True):
    """a carrier table: its full copies (the index), a towns markers copy with a
    count column, and a counties rate copy."""
    ind = "library_outlets_per_1000"
    tsha = "9" * 64
    v = f"{BASE}/{s3.version_prefix(PLOT, CARRIER_T, tsha)}"
    pages[f"{BASE}/{s3.pointer_key(PLOT, CARRIER_T)}"] = json.dumps(
        {"sha256": tsha, "allow": "b" * 64, "data": "data.parquet"})
    pages[f"{v}/allow/{'b' * 64}.json"] = json.dumps({"gate": {
        "context_text": NOTE, "license": [{"dataset": "imls", "term": "geo"}]}})
    pages[f"{v}/envelope.json"] = json.dumps({"metadata": {"data_category": "tabular"}})
    for outline, osha, level, markers in ((TOWNS, "t" * 64, "cousub", True),
                                          (COUNTIES, "c" * 64, "county", False)):
        full = s3.display_keys(PLOT, CARRIER_T, tsha, display.joined_name(outline, osha, tolerance_m=250))
        pages[f"{BASE}/{full['envelope']}"] = json.dumps({"metadata": {
            "derived_from": tsha, "join": {"indicators": [ind]}}})
        if markers and not towns_markers:
            continue
        name = display.joined_name(outline, osha, tolerance_m=250, only=[ind], markers=markers)
        dk = s3.display_keys(PLOT, CARRIER_T, tsha, name)
        cols = [f"{ind}__value"] + ([f"{ind}__count"] if markers else [])
        pages[f"{BASE}/{dk['envelope']}"] = json.dumps({
            "metadata": {"derived_from": tsha, "bbox": [-71.0, 43.0, -67.0, 47.5],
                         "display_kind": "markers" if markers else "outlines",
                         "joined_to": {"harvest": outline, "sha256": osha, "level": level},
                         "join": {"indicators": [ind], "columns": {ind: cols}, "only": [ind],
                                  "directions": {ind: "higher_is_better"}}},
            "provenance": [{"publication": [{"step": "joined", "detail": "2 places"}]}],
            "warnings": []})
        feats = []
        for k, (count, rate) in enumerate(((0, 0.0), (2, 4.5))):
            props = {"authority": "us_census_geoid", "code": f"23{k:03d}", "name": f"Place {k}",
                     f"{ind}__value": rate}
            if markers:
                props[f"{ind}__count"] = count
            geom = ({"type": "Point", "coordinates": [-70 + k / 10, 44.0]} if markers else
                    {"type": "Polygon", "coordinates": [_square(-70 + k / 10, 44)]})
            feats.append({"type": "Feature", "properties": props, "geometry": geom})
        pages[f"{BASE}/{dk['geojson']}"] = json.dumps({"type": "FeatureCollection", "features": feats})
    return pages


def _carrier_garden(tmp_path):
    root = garden(tmp_path)
    plan = yaml.safe_load((root / "plots" / PLOT / "publish" / "lenses.yml").read_text())
    plan["levels"]["cousub"]["tables"] = [{"table": CARRIER_T, "markers": True}]
    plan["levels"]["county"]["tables"] = [CARRIER_T]
    (root / "plots" / PLOT / "publish" / "lenses.yml").write_text(yaml.safe_dump(plan))
    return root


def test_town_carriers_are_markers_sized_by_count_and_counties_are_rates(tmp_path):
    root, portal = _carrier_garden(tmp_path), StoringPortal()
    [o] = run(root, _carriers(bucket()), portal, lane="carriers")
    assert o.outcome == "published", o.lines
    _, data = stored(portal)
    by = {g["id"].rsplit("-", 1)[-1]: g["layers"] for g in data["operationalLayers"]}
    [town], [county] = by["cousub"], by["county"]
    tr = town["layerDefinition"]["drawingInfo"]["renderer"]
    assert tr["field"] == "library_outlets_per_1000__count"
    assert tr["classBreakInfos"][0]["label"] == "none listed"
    assert town["url"].endswith("_markers_only_" + display.only_key(["library_outlets_per_1000"]) + ".geojson")
    cr = county["layerDefinition"]["drawingInfo"]["renderer"]
    assert cr["field"] == "library_outlets_per_1000__value"


def test_a_markers_copy_still_to_draw_is_named_with_its_markers_command(tmp_path):
    root = _carrier_garden(tmp_path)
    [o] = run(root, _carriers(bucket(), towns_markers=False), StoringPortal(), lane="carriers",
              write=False)
    said = "\n".join(o.lines)
    assert o.outcome == "refused"
    assert (f"canonical {PLOT} {CARRIER_T} --display --join {TOWNS} --markers --only "
            f"library_outlets_per_1000 --write") in said


def test_one_sign_in_serves_every_lens_of_a_run(tmp_path):
    """PASS-1: a run of several lenses asks for the password once."""
    root, portal = garden(tmp_path), StoringPortal()
    asked, sessions = [], {}
    for lane in ("our_barriers", "civic_participation"):
        door.publish_lens(PLOT, lane, ["test"], root=root, write=True, by="t", reason="r",
                          domain=DOMAIN, fetch=fakes.fetcher(bucket()), judge=judge,
                          kinds=registered(http=portal), ask=lambda p: asked.append(p) or "test-password",
                          now="2026-11-18T00:00:00+00:00", sessions=sessions)
    assert len(asked) == 1 and len(portal.items) == 2


# ── what a lens draws, and what it does not (D-406, D-407) ──────────────
def test_member_status_has_two_reasons_and_no_third():
    lens = {"members": {"a": {}, "b": {}, "c": {}},
            "levels": [{"label": "Towns", "layers": [{"indicator": "a"}]},
                       {"label": "Counties", "layers": [{"indicator": "a"}]}],
            "counts": ["b"]}
    s = lenses.member_status(lens)
    assert list(s) == ["a", "b", "c"]
    assert s["a"] == {"drawn": ["Towns", "Counties"], "reason": None}
    assert s["b"] == {"drawn": [], "reason": lenses.NOT_DRAWN_COUNT}
    assert s["c"] == {"drawn": [], "reason": lenses.NOT_DRAWN_UNHELD}


def test_a_drawn_member_names_the_levels_it_is_drawn_at(tmp_path):
    """the levels come in the plan's order, read from the lens, never typed: the
    demo garden's plan is written by yaml.safe_dump, which sorts its keys, so
    its counties come before its towns."""
    root, portal = garden(tmp_path), StoringPortal()
    run(root, bucket(), portal)
    item, _ = stored(portal)
    d = html.unescape(item["description"])
    lens = lenses.read_lens(PLOT, "our_barriers", domain=DOMAIN, root=root,
                            fetch=fakes.fetcher(bucket()))
    labels = [lv["label"] for lv in lens["levels"]]
    assert sorted(labels) == ["Counties", "Towns"]
    assert "2 of 2 measures placed in this lane are drawn here" in d
    assert d.count(f"Drawn for {', '.join(labels)}.") == 2
    assert "Not drawn" not in d


def test_a_pillar_with_nothing_drawn_says_why_for_every_member(tmp_path):
    """news_information in the demo garden: no table holds its members, so the
    lens is empty, and every member says why it is not drawn."""
    root, portal = garden(tmp_path), StoringPortal()
    [o] = run(root, bucket(), portal, lane="news_information")
    assert o.outcome == "published", o.lines
    item, _ = stored(portal)
    d = html.unescape(item["description"])
    members = lenses.load_lanes(root)["news_information"]["members"]
    assert f"0 of {len(members)} measures placed in this lane are drawn here" in d
    assert "Drawn for" not in d and d.count("Not drawn: ") == len(members)
    assert "<b>cii_pub_news_outlets</b>: placed by CII. " in d
    assert lenses.NOT_DRAWN_COUNT in d and lenses.NOT_DRAWN_UNHELD in d
    assert "No measure is placed in this lens yet" in d


def test_the_dry_run_and_the_description_say_the_same_of_each_member(tmp_path):
    root, portal = garden(tmp_path), StoringPortal()
    [dry] = run(root, bucket(), portal, lane="news_information", write=False)
    run(root, bucket(), portal, lane="news_information")
    item, _ = stored(portal)
    d = html.unescape(item["description"])
    lens = lenses.read_lens(PLOT, "news_information", domain=DOMAIN, root=root,
                            fetch=fakes.fetcher(bucket()))
    lines = {line.split(":", 2)[1].strip(): line for line in dry.lines
             if line.startswith("member: ")}
    for ind, status in lenses.member_status(lens).items():
        words = lenses.status_words(status)
        assert lines[ind].endswith(words), lines[ind]
        assert f"<b>{ind}</b>" in d and words in d


def test_maine_draws_county_broadband_from_its_experiments_values():
    """D-407: the broadband experiment's own derive step, as Health & Opportunity
    reads county_derive_values from its experiment; never its standings."""
    plan = lenses.load_plan(REPO / "plots" / "maine")
    tables = [lenses.table_entry(t)[0] for t in plan["levels"]["county"]["tables"]]
    assert "broadband_derive_values" in tables
    assert "broadband_standardize_standings" not in tables


def test_maine_derives_every_cii_published_measure_for_its_counties():
    """D-409: one preparation passes all 27 of CII's published measures through,
    so no pillar's county level is empty for want of a table."""
    seed = yaml.safe_load((REPO / "seeds/indicators/cii_2026_published.yml").read_text())
    run = yaml.safe_load((REPO / "plots/maine/preparations/maine_cii_published_values.yml")
                         .read_text())
    [step] = run["steps"]
    named = {i.removeprefix("$indicators.") for i in step["params"]["indicators"]}
    assert named == set(seed["indicators"]) and len(named) == 27
    assert step["inputs"]["source"] == "$manifest.cii_2026_published"
    plan = lenses.load_plan(REPO / "plots" / "maine")
    tables = [lenses.table_entry(t)[0] for t in plan["levels"]["county"]["tables"]]
    assert "cii_published_derive_values" in tables


def test_cii_published_data_leaves_under_a_declared_credited_term():
    """D-408: Kalli's reading, declared once in the license list, attribution
    required; the manifest names it."""
    terms = yaml.safe_load((REPO / "seeds/licenses/licenses.yml").read_text())["terms"]
    t = terms["openly_published_research_data"]
    assert "public" in t["permits"] and t["attribution"] == "required" and t["verified"]
    manifest = yaml.safe_load((REPO / "plots/maine/manifest.yml").read_text())
    assert manifest["datasets"]["cii_2026_published"]["license"] == \
        "openly_published_research_data"
