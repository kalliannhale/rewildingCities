"""
tests/test_discourse_garden.py

Group 6 (D-433 to D-438). The discourse study as garden files, held to
each other: every line of the case record has a decision in the criterion,
with a tier and a source; every curiosity is shaped and placed by its
domain and names only routed methods; every experiment file tags one study
id and answers that id's curiosity; ids are unique across the plot, because
freshness now finds a run at any depth; nothing still points at the retired
umbrella curiosity; and a truth found beside a simulated grid is refused
unless it is that grid's. ~
"""

import csv
import re
from pathlib import Path

import pytest
import yaml

from canopy.orchestrator.references import load_crosswalk

ROOT = Path(__file__).resolve().parents[1]
CW = ROOT / "seeds" / "crosswalks"
GARDEN = ROOT / "garden"
CURIOSITIES = sorted(p for d in ("discourse", "ai_evaluation")
                     for p in (GARDEN / "curiosity-space" / d).glob("*.yml"))
EXPERIMENTS = ROOT / "plots/internet/megan_2022/experiments"
RUNS = sorted(EXPERIMENTS.rglob("*.yml"))
IDS = yaml.safe_load((GARDEN / "experiments/discourse/experiment_ids.yml").read_text())["experiments"]
TIERS = {"adjudicated", "documentary", "testimony", "not_established"}


def flat(text):
    return " ".join(str(text or "").split())


def routes():
    index = yaml.safe_load((GARDEN / "methods/index.yml").read_text())["methods"]
    return {m["id"]: (domain, m["path"]) for domain, entries in index.items() for m in entries}


def curiosity_at(ref):
    domain, cid = ref.removeprefix("$curiosity-space/").split("/")
    return yaml.safe_load((GARDEN / "curiosity-space" / domain / f"{cid}.yml").read_text())


# -- the record and the criterion (D-433) ---------------------------------------

def test_every_record_line_has_one_decision_in_the_criterion():
    case, crit = load_crosswalk("megan_2022_case", CW), load_crosswalk("megan_2022_criterion", CW)
    record = [flat(x) for part in ("facts", "not_established") for x in case["record"][part]]
    decided = [flat(e["quote"]) for e in crit["entries"]] + [flat(n["quote"]) for n in crit["not_checked"]]
    assert sorted(record) == sorted(decided)


def test_every_decision_says_its_tier_and_its_source():
    crit = load_crosswalk("megan_2022_criterion", CW)
    for e in crit["entries"] + crit["not_checked"]:
        name = e.get("id") or flat(e["quote"])[:40]
        assert e.get("tier") in TIERS, name
        assert flat(e.get("source")), name
        assert e.get("source_status") in ("sourced", "to_verify"), name


def test_no_source_reaches_the_reader():
    case = load_crosswalk("megan_2022_case", CW)
    assert set(case["record"]) == {"layer", "dated", "facts", "not_established"}


# -- curiosities (D-434) --------------------------------------------------------

def test_the_two_families_are_all_here():
    assert len(CURIOSITIES) == 21


@pytest.mark.parametrize("path", CURIOSITIES, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_each_curiosity_is_placed_by_its_domain_and_names_only_routed_methods(path):
    doc = yaml.safe_load(path.read_text())
    assert doc["id"] == path.stem and doc["domain"] == path.parent.name
    assert doc["sub_questions"] and all(v.get("question") for v in doc["sub_questions"].values())
    routed = routes()
    for m in doc["compatible_methods"]:
        domain, mid = m["ref"].removeprefix("$methods/").split("/")
        assert mid in routed and routed[mid][0] == domain, m["ref"]
        assert set(m.get("sub_questions", [])) <= set(doc["sub_questions"]), m["ref"]


def test_the_curiosities_match_the_curiosity_schema():
    jsonschema = pytest.importorskip("jsonschema")
    schema = yaml.safe_load((ROOT / "seeds/schemas/curiosity.schema.yml").read_text())
    for path in CURIOSITIES:
        jsonschema.validate(yaml.safe_load(path.read_text()), schema)


def test_nothing_points_at_the_retired_umbrella():
    assert not (GARDEN / "curiosity-space/discourse/power_inversion_in_discourse.yml").exists()
    places = [ROOT / "canopy/tools/discourse_conditions.py", *RUNS, *CURIOSITIES]
    assert not [p for p in places if "power_inversion_in_discourse" in p.read_text()]


# -- the study's ids and its experiment files (D-436) ---------------------------

def test_the_ids_are_numbered_without_a_gap_and_place_only_real_files():
    assert list(IDS) == [f"E{i}" for i in range(1, len(IDS) + 1)]
    routed = routes()
    for eid, e in IDS.items():
        if e["curiosity"]:
            curiosity_at(e["curiosity"])
        assert set(e["methods"]) <= set(routed), eid


@pytest.mark.parametrize("path", RUNS, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_each_run_tags_one_id_and_answers_its_curiosity(path):
    exp = yaml.safe_load(path.read_text())
    tagged = [t for t in exp["tags"] if re.fullmatch(r"E\d+", t)]
    assert len(tagged) == 1, tagged
    entry = IDS[tagged[0]]
    assert exp["curiosity"]["ref"] == entry["curiosity"]
    assert exp["method"]["ref"] in entry["methods"]
    assert exp["curiosity"]["sub_question"] in curiosity_at(entry["curiosity"])["sub_questions"]


def test_run_ids_are_unique_across_the_plot():
    ids = [yaml.safe_load(p.read_text())["id"] for p in RUNS]
    assert len(ids) == len(set(ids))


# -- the truth beside a simulated grid (D-437) ----------------------------------

def write_grid(path, sections, cells):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=["comment_row", "section_id", *cells])
        wr.writeheader()
        for i, s in enumerate(sections):
            wr.writerow({"comment_row": f"c{i}", "section_id": s, **{c: 0 for c in cells}})


def test_a_truth_beside_its_grid_is_found_by_the_simulations_own_name(tmp_path):
    from roots.statistics.simulate_responses import truth_path
    assert truth_path(tmp_path / "x_grid.csv") == tmp_path / "x_grid_truth.json"


def test_a_truth_that_is_not_the_grids_is_refused(tmp_path):
    from roots.metrics.score_recovery import truth_problems
    grid = tmp_path / "g.csv"
    write_grid(grid, ["s1", "s1", "s2"], ["power__gender"])
    assert truth_problems(grid, {"sections": ["s1", "s2"], "cells": ["power__gender"]}) == []
    assert truth_problems(grid, {"sections": ["s1", "s3"], "cells": ["power__gender"]})
    assert truth_problems(grid, {"sections": ["s1", "s2"], "cells": ["power__race"]})
