"""
canopy/tools/discourse_holds.py
Kalli A. Hale | November 2026 | rewildingCities

The coder's own two commands for the blindness rule (D-417). They write the
plot's holds file, which holds hashes and times, never text. A run never
calls them: holding and sealing are a person's deliberate act.

  python -m canopy.tools.discourse_holds hold <blind sheet .xlsx>
      Before any model reads these comments. Records every comment's
      text_check as held; from then on annotate_comments refuses them.
      Refused unless the sheet is a blind discourse coding sheet.

  python -m canopy.tools.discourse_holds seal <coded sheet .xlsx>
      When every comment is coded. Reads the sheet through read_coding_sheet
      (so a sheet with a typo cannot be sealed), records its exact hash and
      the time, and releases its comments to the models. Refused unless the
      sheet's comments are exactly one hold's, and every one is coded.

  python -m canopy.tools.discourse_holds status
      What is held, what is sealed.

The holds file defaults to plots/internet/megan_2022/blind_holds.yml; name
another with --holds.
"""
import argparse
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from canopy.orchestrator.references import load_crosswalk
from soil._shared import blind_holds
from soil._shared.coding_sheet import text_check
from soil.validate.read_coding_sheet import SheetRefused, read_workbook

DEFAULT = Path("plots/internet/megan_2022/blind_holds.yml")
SEEDS = {"axes": "discourse_judgment_axes", "structures": "kyriarchy_structures",
         "moves": "discourse_power_moves", "output_schema": "discourse_output_schema"}
HEADER = ("# written by canopy/tools/discourse_holds.py (D-417): hashes and times only, never text.\n"
          "# a held comment is never sent to a model until its sheet is sealed.\n")


def modules():
    return {k: load_crosswalk(v, Path("seeds") / "crosswalks") for k, v in SEEDS.items()}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HEADER + yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")


def read_sheet(path):
    try:
        rows, doc, info = read_workbook(path, modules())
    except SheetRefused as e:
        sys.exit(f"STOP: the sheet cannot be read: {e}")
    return rows, doc, info


def hold(sheet, holds_path):
    rows, _, info = read_sheet(sheet)
    if info.get("blind") != "yes":
        sys.exit("STOP: only a blind sheet is held; this one says blind: no")
    doc = blind_holds.load(holds_path)
    checks = sorted({text_check(r["text"]) for r in rows})
    for h in doc["holds"]:
        if set(h["text_checks"]) == set(checks):
            print(f"  ok    already held as {h['id']}")
            return
    hid = f"hold_{len(doc['holds']) + 1:02d}"
    doc["holds"].append({"id": hid, "held_at": now(), "coder": info.get("coder", ""),
                         "texts_hash": info.get("texts_hash", ""), "n_comments": len(rows),
                         "text_checks": checks})
    save(holds_path, doc)
    print(f"  done  {hid}: {len(rows)} comments held; no model reads them until the sheet is sealed")


def seal(sheet, holds_path):
    rows, labels, info = read_sheet(sheet)
    if info.get("blind") != "yes":
        sys.exit("STOP: only a blind sheet is sealed; this one says blind: no")
    doc = blind_holds.load(holds_path)
    checks = {text_check(r["text"]) for r in rows}
    match = [h for h in doc["holds"] if set(h["text_checks"]) == checks]
    if not match:
        sys.exit("STOP: no hold holds exactly these comments; hold the sheet before any model reads it")
    coded = {r["comment_row"] for r in labels["records"] if r["meta"].get("coding_status") == "coded"}
    left = [r["comment_row"] for r in rows if r["comment_row"] not in coded]
    if left:
        sys.exit(f"STOP: {len(left)} comment(s) are not coded yet (first: {', '.join(left[:5])}); "
                 f"sealing releases every one to the models")
    sheet_hash = hashlib.sha256(Path(sheet).read_bytes()).hexdigest()[:12]
    if sheet_hash in blind_holds.sealed_hashes(doc):
        print(f"  ok    already sealed as {sheet_hash}")
        return
    doc["seals"].append({"hold": match[0]["id"], "sheet_hash": sheet_hash, "sealed_at": now(),
                         "n_coded": len(coded)})
    save(holds_path, doc)
    print(f"  done  sealed {match[0]['id']} as {sheet_hash}; its comments are released, and only this exact "
          f"file is accepted as the blind reference")


def status(holds_path):
    doc = blind_holds.load(holds_path)
    sealed = {s["hold"]: s for s in doc["seals"]}
    if not doc["holds"]:
        print("  nothing is held")
    for h in doc["holds"]:
        s = sealed.get(h["id"])
        print(f"  {h['id']}: {h['n_comments']} comments, held {h['held_at']}"
              + (f", sealed {s['sealed_at']} as {s['sheet_hash']}" if s else ", not sealed"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="hold and seal blind coding sheets (D-417)")
    ap.add_argument("action", choices=["hold", "seal", "status"])
    ap.add_argument("sheet", nargs="?")
    ap.add_argument("--holds", default=str(DEFAULT))
    a = ap.parse_args(argv)
    path = Path(a.holds)
    if a.action != "status" and not a.sheet:
        sys.exit("STOP: name the sheet")
    {"hold": lambda: hold(a.sheet, path), "seal": lambda: seal(a.sheet, path),
     "status": lambda: status(path)}[a.action]()


if __name__ == "__main__":
    main()
