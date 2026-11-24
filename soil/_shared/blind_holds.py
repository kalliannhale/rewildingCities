"""
soil/_shared/blind_holds.py
Kalli A. Hale | November 2026 | rewildingCities

Holds and seals: the blindness rule, enforced where it can be (D-417).

The rule is that every label in a blind reference is written before any
model's answer on that comment exists. A receipt cannot prove it, because no
file records when a cell was edited. So the rule is enforced at the source:

  hold   when a blind sheet is written, each of its comments' text_check is
         recorded as held. From then on annotate_comments refuses to send a
         held comment to any model.
  seal   when the coder has coded every comment, the sheet is sealed: its
         exact hash and the time. The held comments are released, and only a
         sheet whose hash matches a seal is accepted as a blind reference.

Holds and seals live in one plot file (blind_holds.yml), holding hashes and
times only, never text, so it lives in git. Both are made by the coder's
own command (python -m canopy.tools.discourse_holds), never by a run.

Identical text counts as the same comment: if a held comment says "lol",
no model reads any "lol" until the sheet is sealed, because the model's
answer to the same words would tell the coder something.

What this cannot see: a model run on these comments before the hold was
made. A blind sheet is written, and held, before any model reads them.
"""
from pathlib import Path

import yaml


def load(path):
    if not path or not Path(path).exists():
        return {"holds": [], "seals": []}
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    doc.setdefault("holds", [])
    doc.setdefault("seals", [])
    return doc


def held_checks(doc):
    """every text_check under a hold no seal has released. ~"""
    sealed = {s["hold"] for s in doc["seals"]}
    out = set()
    for h in doc["holds"]:
        if h["id"] not in sealed:
            out.update(h["text_checks"])
    return out


def sealed_hashes(doc):
    return {s["sheet_hash"] for s in doc["seals"]}
