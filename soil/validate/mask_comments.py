"""
soil/validate/mask_comments.py
Kalli A. Hale | November 2026 | rewildingCities

A comment sample -> what the annotator reads: masked text under a shuffled
row key, each reply carrying the row of the comment it answers.

WHY THIS IS A PRIMITIVE. Masking is an interpretive act: it decides who
counts as a person in the case and what role each is given. Done inside a
test script it left no record of which names were masked, so it lives here,
reads its declaration from a crosswalk, and its receipt records that
declaration (D-206).

What it does, in order:
  ~ protected phrases ("Megan's Law") are set aside first, so a statute is
    never read as a person
  ~ @handles become the declared handle token
  ~ every variant of every token is matched whole-word and case-insensitive,
    longest first across all tokens, keeping a possessive as written
  ~ rows are shuffled with a declared seed, so a row key never reveals the
    order comments were posted in, and keyed r0001, r0002, ...
  ~ a reply's parent_row is its parent's key when the parent is in the
    output, "absent" when it is not; a top-level comment's is empty

The keymap (row -> comment_id) is written beside the output, never inside
it, because it is the one file that links a masked row back to a comment.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"comments": <comment_sample or comment_corpus .csv>}
  output : masked_comments (.csv): comment_row, text, is_reply, parent_row
  sibling: <output stem>_keymap.csv (comment_keymap): comment_row, comment_id
  params : {"masking": <the crosswalk's declaration, via $crosswalks.<name>>,
            "token_scheme": "neutral" (default) | "role" | "names",
            "seed": 7,
            "n": null (else keep the first n shuffled rows)}

TOKEN SCHEMES (CB-D39). neutral writes each person's own token, a position
in the accusation ([PERSON_A], [PERSON_B]). role writes the token the
crosswalk lists under schemes.role ([VICTIM], [ACCUSED]). names masks no
person at all, only handles, so experiment E5 can measure what a label, or a
name the model may remember, does to its reading.
"""
import csv
import random
import re
from pathlib import Path

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param,
                              require_param, WarningsCollector,
                              primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param,
                       require_param, WarningsCollector,
                       primitive_success, primitive_failure,
                       primitive_error_handling)

PRIMITIVE = "mask_comments"
OUT_COLUMNS = ["comment_row", "text", "is_reply", "parent_row"]
KEYMAP_COLUMNS = ["comment_row", "comment_id"]


SCHEMES = ("neutral", "role", "names")


def token_for(entry, scheme):
    """the token one person is written as under a scheme. ~"""
    if scheme == "neutral":
        return entry["token"]
    return (entry.get("schemes") or {}).get(scheme, entry["token"])


def compile_masking(decl, scheme="neutral"):
    """The declaration -> (protected, handle pattern, handle token, rules).

    rules are (compiled pattern, token), longest variant first across every
    token, so a long name is never half-replaced by a short one. A variant
    claimed by two tokens is refused: which person it means is a choice the
    declaration has to make. ~"""
    if not isinstance(decl, dict) or not decl.get("tokens"):
        raise ValueError("the masking declaration names no tokens")
    if scheme not in SCHEMES:
        raise ValueError(f"token_scheme must be one of {', '.join(SCHEMES)}; got {scheme!r}")
    seen, pairs = {}, []
    for t in decl["tokens"]:
        token = t.get("token")
        if not token:
            raise ValueError("a masking entry has no token")
        for v in t.get("variants") or []:
            key = v.casefold()
            if key in seen and seen[key] != token:
                raise ValueError(f"variant {v!r} is claimed by {seen[key]} and {token}")
            seen[key] = token
            if scheme != "names":
                pairs.append((v, token_for(t, scheme)))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    rules = [(re.compile(rf"(?<!\w){re.escape(v)}((?:['\u2019]s|s)?)(?!\w)", re.I), tok)
             for v, tok in pairs]
    handles = decl.get("handles") or {}
    hpat = re.compile(handles["pattern"]) if handles.get("pattern") else None
    return list(decl.get("protected") or []), hpat, handles.get("token", "[USER]"), rules


def mask_text(text, compiled):
    """Mask one text. Tokens already in the text are left alone, so masking
    twice gives the same text as masking once. ~"""
    protected, hpat, htok, rules = compiled
    t = text or ""
    held = {}
    for i, phrase in enumerate(protected):
        mark = f"\x00P{i}\x00"
        t, n = re.subn(re.escape(phrase), mark, t, flags=re.I)
        if n:
            held[mark] = phrase
    if hpat is not None:
        t = hpat.sub(htok, t)
    for pat, tok in rules:
        t = pat.sub(lambda m: tok + m.group(1), t)
    for mark, phrase in held.items():
        t = t.replace(mark, phrase)
    return t


def mask_rows(rows, decl, seed=7, n=None, scheme="neutral"):
    """rows with comment_id, text, parent_id -> (masked rows, keymap rows)."""
    compiled = compile_masking(decl, scheme)
    rows = [r for r in rows if (r.get("text") or "").strip()]
    random.Random(seed).shuffle(rows)
    if n:
        rows = rows[:n]
    key = {r["comment_id"]: f"r{i:04d}" for i, r in enumerate(rows, 1)}
    out, keymap = [], []
    for r in rows:
        parent = (r.get("parent_id") or "").strip()
        out.append({
            "comment_row": key[r["comment_id"]],
            "text": mask_text(r["text"], compiled),
            "is_reply": 1 if parent else 0,
            "parent_row": (key.get(parent, "absent") if parent else ""),
        })
        keymap.append({"comment_row": key[r["comment_id"]], "comment_id": r["comment_id"]})
    return out, keymap


def keymap_path(output):
    p = Path(output)
    return p.with_name(f"{p.stem}_keymap.csv")


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        src = get_input(args["inputs"], "comments")
        p = args["params"]
        decl = require_param(p, "masking")
        seed = int(get_param(p, "seed", 7))
        scheme = get_param(p, "token_scheme", "neutral")
        n = get_param(p, "n")

        with open(src, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            primitive_failure("Empty input", f"{src} holds no comments")
        missing = {"comment_id", "text"} - set(rows[0].keys())
        if missing:
            primitive_failure("Missing columns", f"{src} lacks {sorted(missing)}")
        if "parent_id" not in rows[0]:
            w.warn("the input carries no parent_id; every row reads as top-level")

        out_rows, keymap = mask_rows(rows, decl, seed=seed, n=int(n) if n else None, scheme=scheme)
        absent = sum(1 for r in out_rows if r["parent_row"] == "absent")
        if absent:
            w.info(f"{absent} repl(ies) answer a comment outside this output; "
                   f"their parent_row reads absent")

        out = args["output"]
        with open(out, "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=OUT_COLUMNS)
            wr.writeheader()
            wr.writerows(out_rows)
        km = keymap_path(out)
        with open(km, "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=KEYMAP_COLUMNS)
            wr.writeheader()
            wr.writerows(keymap)

        primitive_success({
            "output_path": out,
            "semantic_type": "masked_comments",
            "data_category": "tabular",
            "case_id": decl.get("case_id"),
            "keymap_path": str(km),
            "keymap_semantic_type": "comment_keymap",
            "n_rows": len(out_rows),
            "n_replies": sum(r["is_reply"] for r in out_rows),
            "n_parent_absent": absent,
            "n_tokens_declared": len(decl.get("tokens") or []),
            "seed": seed,
            "token_scheme": scheme,
        }, warnings=w)


if __name__ == "__main__":
    main()
