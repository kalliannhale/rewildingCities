"""
roots/metrics/profile_sections.py
Kalli A. Hale | November 2026 | rewildingCities

A reading of a corpus -> one profile per comment section (group 5, D-430):
the share of its discourse that follows the pattern, which structures it
runs through, its balances, and, when a converged fit is given, its theta
and its share of comments contributing (pi). This is the bottom rung of
the ladder (D-426): it needs no model, so it ships whatever the model does.

WHAT IS WEIGHTED. Every share is weighted back by the sample's weights
(stratify_comments), carried through mask_comments: a section's share is
sum(w * y) / sum(w) over its comments. Intervals resample comments, drawn
from the plan agreement.py seeds by each cell's name.

THE BALANCES (CB-D45, drafted for Kalli). Read from the labels through
derive_judgments.directions_of, so the grid is unchanged. Each is oriented
the way theta is: the weighted share of comments pointing an axis toward
the reported, minus the share pointing it toward the reporter. Positive
means the section leans the way DARVO points.
  concern      toward the reported: his concern present, hers dismissed
               toward the reporter: her concern present, his dismissed
  credibility  toward the reported: he is believed, she is discredited,
               the record is discredited
               toward the reporter: she is believed, he is discredited,
               the record is believed
  punishment   toward the reported: his punishment opposed, hers deserved
               toward the reporter: her punishment opposed, his deserved
               (carceral asymmetry, CB-D10, read on the punishment axis)
No balance enters the model: the fit reads cells only (sprint 05).

SMALL SECTIONS. A section with fewer than min_comments comments has its
count reported and every other number left out: with one comment, a
section's shares are that comment's labels. The floor cannot go below 5.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"grid": <judgment_grid>, "comments": <masked_comments>,
            "labels": <comment_labels> (for the balances),
            "draws": <posterior_draws> (for theta and pi)}
  output : section_profile (.csv), a long table: section_id, quantity,
           value, lo, hi, n, note
  params : {"indicators": null (the headline), "structures": null (every
            one in the grid), "joint": [["gender", "race"]],
            "min_comments": 10, "bootstrap": 1000, "seed": 7}
"""
import csv
import json

import numpy as np

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import agreement as ag
from roots._shared import audits
from roots._shared import measurement as ms

PRIMITIVE = "profile_sections"
FIELDS = ["section_id", "quantity", "value", "lo", "hi", "n", "note"]
FLOOR = 5
BALANCES = {
    "concern": (("reported__concern__present", "reporter__concern__dismissed"),
                ("reporter__concern__present", "reported__concern__dismissed")),
    "credibility": (("reported__credibility__believed", "reporter__credibility__discredited",
                     "record__credibility__discredited"),
                    ("reporter__credibility__believed", "reported__credibility__discredited",
                     "record__credibility__believed")),
    "punishment": (("reported__punishment__opposed", "reporter__punishment__deserved"),
                   ("reporter__punishment__opposed", "reported__punishment__deserved")),
}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def weight_of(r):
    return float(r["weight"]) if not ms.blank(r.get("weight")) else 1.0


def share_row(sec, quantity, rows, value_of, n_boot, seed, note=""):
    """a weighted share over the rows value_of can read, with its interval. ~"""
    units = [(r["comment_row"], v, 1, weight_of(r)) for r in rows for v in [value_of(r)] if v is not None]
    if not units:
        return None
    v, lo, hi, n = audits.ratio(units, lambda k: k, n_boot, seed, f"profile|{sec}|{quantity}")
    return {"section_id": sec, "quantity": quantity, "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi),
            "n": n, "note": note or "weighted share, 95% interval over resampled comments"}


def balance_row(sec, name, rows, directions, n_boot, seed):
    toward_reported, toward_reporter = BALANCES[name]
    units = {}
    for r in rows:
        d = directions.get(r["comment_row"])
        if d is None:
            continue
        units[r["comment_row"]] = (int(any(d.get(c) for c in toward_reported)) -
                                   int(any(d.get(c) for c in toward_reporter)), weight_of(r))
    if not units:
        return None
    order = sorted(units)
    members = {k: [k] for k in order}

    def stat(keys):
        wsum = sum(units[k][1] for k in keys)
        return sum(units[k][0] * units[k][1] for k in keys) / wsum if wsum else None
    v, lo, hi = audits.resampled(order, members, stat, n_boot, seed, f"profile|{sec}|balance__{name}")
    return {"section_id": sec, "quantity": f"balance__{name}", "value": ag.r3(v), "lo": ag.r3(lo), "hi": ag.r3(hi),
            "n": len(order), "note": "toward the reported minus toward the reporter, weighted (CB-D45, drafted)"}


def readable(r, col):
    return None if ms.blank(r.get(col)) else ag.as_bit(r[col])


def profile(sec, rows, indicators, structures, joint, directions, draws, n_boot, seed):
    out = []
    for col in indicators:
        row = share_row(sec, f"share__{col}", rows, lambda r, c=col: readable(r, c), n_boot, seed)
        if row:
            out.append(row)
    cells = ms.cell_columns(rows[0]) if rows else []
    for s in structures:
        mine = [c for c in cells if ms.structure_of(c) == s]
        if not mine:
            continue

        def on(r, mine=mine):
            vals = [readable(r, c) for c in mine]
            return None if None in vals else int(any(vals))
        row = share_row(sec, f"structure__{s}", rows, on, n_boot, seed,
                        "weighted share of comments whose reversal leans on this structure, on any axis")
        if row:
            out.append(row)
    for pair in joint:
        sets = [[c for c in cells if ms.structure_of(c) == s] for s in pair]
        if not all(sets):
            continue

        def both(r, sets=sets):
            vals = [[readable(r, c) for c in cs] for cs in sets]
            if any(None in v for v in vals):
                return None
            return int(all(any(v) for v in vals))
        row = share_row(sec, "joint__" + "__".join(pair), rows, both, n_boot, seed,
                        "weighted share leaning on all of these structures at once")
        if row:
            out.append(row)
    if directions is not None:
        for name in BALANCES:
            row = balance_row(sec, name, rows, directions, n_boot, seed)
            if row:
                out.append(row)
    if draws is not None:
        arrays, sections = draws
        if sec in sections:
            t = ms.flat(arrays["theta_section"])[:, sections.index(sec)]
            lo, hi = ms.interval(t)
            out.append({"section_id": sec, "quantity": "theta", "value": ag.r3(t.mean()), "lo": ag.r3(lo),
                        "hi": ag.r3(hi), "n": int((arrays["section_of"] == sec).sum()),
                        "note": "posterior mean, " + ms.INTERVAL_NOTE})
        members = np.arange(len(arrays["section_of"])) if sec == "all" else np.where(arrays["section_of"] == sec)[0]
        if len(members):
            share = ms.realized_share_draws(ms.flat(arrays["pi"]).astype(float), arrays["weight"], members, seed,
                                            f"profile|{sec}|pi_share")
            lo, hi = ms.interval(share)
            out.append({"section_id": sec, "quantity": "pi_share", "value": ag.r3(share.mean()), "lo": ag.r3(lo),
                        "hi": ag.r3(hi), "n": len(members),
                        "note": "weighted share of comments contributing at least one move, error rates and "
                                "each comment's own outcome carried (D-432); " + ms.INTERVAL_NOTE})
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"] or {}
        grid = read_csv(get_input(args["inputs"], "grid"))
        if not grid:
            primitive_failure("Empty input", "the grid holds no rows")
        if "meta_simulated" in grid[0]:
            primitive_failure("A simulated grid", "profiles describe readings of real sections, never simulations")
        try:
            rows = ms.join_comments(grid, read_csv(get_input(args["inputs"], "comments")))
        except ValueError as e:
            primitive_failure("Join refused", str(e))
        if "section_id" not in rows[0]:
            primitive_failure("No sections", "carry section_id through mask_comments: a profile is a section's")
        if "weight" not in rows[0]:
            w.warn("the masked comments carry no weight: every share is unweighted")
        min_n = int(get_param(p, "min_comments", 10))
        if min_n < FLOOR:
            primitive_failure("Floor too low", f"min_comments cannot go below {FLOOR}: a section that small is "
                                               f"its comments' own labels")
        indicators = [c for c in (get_param(p, "indicators") or audits.HEADLINE) if c in rows[0]]
        structures = get_param(p, "structures") or sorted({ms.structure_of(c) for c in ms.cell_columns(rows[0])})
        joint = get_param(p, "joint", [["gender", "race"]])
        n_boot, seed = int(get_param(p, "bootstrap", 1000)), int(get_param(p, "seed", 7))
        directions = None
        lpath = get_input(args["inputs"], "labels", required=False)
        if lpath:
            from soil.transform.derive_judgments import derive_directions
            with open(lpath, encoding="utf-8") as fh:
                directions, reporter = derive_directions(json.load(fh))
            unknown = sum(1 for r in rows if r["comment_row"] not in directions)
            if unknown:
                primitive_failure("Labels do not match", f"{unknown} grid row(s) have no labels: the labels and "
                                                         f"the grid come from one reading")
        draws = None
        dpath = get_input(args["inputs"], "draws", required=False)
        if dpath:
            arrays, meta = ms.load_draws(dpath)
            if meta.get("kind") == "simulated":
                primitive_failure("A simulated fit", "the draws are of a simulated grid")
            if not meta.get("converged"):
                w.critical("the fit did not converge: theta and pi are left out (the ladder's bottom rung)")
            elif set(arrays["comment_row"]) - {r["comment_row"] for r in rows}:
                primitive_failure("Draws do not match", "the fit holds comments this grid does not")
            else:
                draws = (arrays, list(arrays["sections"]))
                if meta.get("fitted_structure") != meta.get("asked_structure"):
                    w.warn(f"theta comes from the fallback ({meta.get('fitted_structure')}), "
                           f"not the structure asked ({meta.get('asked_structure')})")
        by = {}
        for r in rows:
            by.setdefault(str(r["section_id"]), []).append(r)
        out, suppressed = [], []
        for sec in ["all"] + sorted(by):
            members = rows if sec == "all" else by[sec]
            out.append({"section_id": sec, "quantity": "n_comments", "value": len(members), "n": len(members),
                        "note": "comments read in this section"})
            if len(members) < min_n:
                suppressed.append(sec)
                out[-1]["note"] = f"under {min_n} comments: every other number is left out"
                continue
            out += profile(sec, members, indicators, structures, joint, directions, draws, n_boot, seed)
        if suppressed:
            w.info(f"{len(suppressed)} section(s) under {min_n} comments: counts only")
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=FIELDS, restval="")
            wr.writeheader()
            wr.writerows(out)
        primitive_success({"output_path": args["output"], "semantic_type": "section_profile",
                           "data_category": "tabular", "n_sections": len(by), "n_suppressed": len(suppressed),
                           "min_comments": min_n, "balances": directions is not None,
                           "theta": draws is not None, "n_rows": len(out)}, warnings=w)


if __name__ == "__main__":
    main()
