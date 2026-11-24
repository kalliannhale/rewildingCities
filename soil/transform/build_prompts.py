"""
soil/transform/build_prompts.py
Kalli A. Hale | November 2026 | rewildingCities

Masked comments + the codebook's seeds -> one prompt per comment, assembled
from the layers a run chooses (codebook v2.0, CB-D37).

The codebook is not one file. It is a set of seeds, each a declaration this
step reads through $crosswalks.<name>, so every receipt records exactly which
declarations a prompt was built from (D-206). A run composes them:

  layer 1  the task: judgment axes, output schema, structure names and
           definitions, the case basics. Always present: without it the
           reader cannot answer at all.
  layer 2  near-misses (every `not_this` field)
  layer 3  real anchors and cues (every `anchors` and `cues` field)
  layer 4  the base-rate card and the case record
  layer 5  the library: power moves, stereotypes, the case lexicon
  layer 6  the power map and the coding rules
  layer 7  the primer

Choosing layers is how experiments E2 (add one at a time) and E3 (take one
away) are run: a key is dropped, never a sentence edited.

Three more choices compose with the layers:
  token_scheme   neutral ([PERSON_A]) | role ([VICTIM]) | names: how the
                 people appear in the codebook and the comments (E5)
  swap           none | roles | gender: the case modules with the two
                 positions exchanged, or with gendered words exchanged in the
                 case modules and the comments (E10)
  thread_context a reply shown with its parent, or alone

What the reader must report back, and who reported whom, travel with the
prompts, so annotate and derive never guess them. Each prompt also carries
`shown`: the comment exactly as the reader sees it, after masking, the token
scheme and any swap, so a quoted span is checked against what was really on
the page (CB-D43). It is not part of the system text, so no hash moves.
And each carries its comment's text_check, so annotate_comments can refuse a
comment a blind sheet holds (D-417).

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"comments": <masked_comments .csv>}
  output : annotation_prompts (.json)
  params : {"modules": {name: declaration, ...}, "masking": declaration,
            "layers": "1,2,3,4,5,6,7", "token_scheme": "neutral",
            "swap": "none", "thread_context": true, "limit": null}
"""
import csv
import hashlib
import json
import re

import yaml

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

from soil._shared.discourse_answers import module_hash, vocabulary  # noqa: E402
from soil._shared.coding_sheet import text_check  # noqa: E402

PRIMITIVE = "build_prompts"
ALL_LAYERS = (1, 2, 3, 4, 5, 6, 7)

# module name -> (layer, title). the order is the order the reader reads.
MODULES = [
    ("primer", 7, "How to read this discourse"),
    ("axes", 1, "What a judgment is"),
    ("structures", 1, "Structures a judgment can lean on"),
    ("case", 1, "The case"),
    ("base_rates", 4, "Base rates of gender-based violence"),
    ("power_map", 6, "The power map of this case"),
    ("moves", 5, "Library: power moves and stereotypes"),
    ("lexicon", 5, "Library: this case's terms and replacement claims"),
    ("rules", 6, "Rules"),
    ("output_schema", 1, "How to answer"),
]
FIELD_LAYERS = {"not_this": 2, "anchors": 3, "cues": 3}
DROP_KEYS = {"id", "layer", "scope", "case_id", "control", "status"}
SECTION_LAYERS = {("case", "record"): 4}

GENDER_SWAP = {"she": "he", "he": "she", "her": "his", "his": "her", "him": "her",
               "hers": "his", "herself": "himself", "himself": "herself",
               "woman": "man", "man": "woman", "women": "men", "men": "women",
               "girl": "boy", "boy": "girl", "female": "male", "male": "female",
               "wife": "husband", "husband": "wife", "girlfriend": "boyfriend",
               "boyfriend": "girlfriend"}


def parse_layers(spec):
    """'1,2,4' or [1, 2, 4] -> a sorted tuple that always holds layer 1. ~"""
    if spec in (None, "", "all"):
        return ALL_LAYERS
    items = spec if isinstance(spec, (list, tuple)) else str(spec).split(",")
    layers = sorted({int(str(x).strip()) for x in items if str(x).strip()} | {1})
    bad = [x for x in layers if x not in ALL_LAYERS]
    if bad:
        raise ValueError(f"layers must be between 1 and 7; got {bad}")
    return tuple(layers)


def prune(value, layers):
    """drop every field whose layer is not chosen, and the bookkeeping keys
    no reader needs. ~"""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k in DROP_KEYS:
                continue
            if k in FIELD_LAYERS and FIELD_LAYERS[k] not in layers:
                continue
            out[k] = prune(v, layers)
        return out
    if isinstance(value, list):
        return [prune(v, layers) for v in value]
    return value


def module_text(name, decl, layers):
    """one module, pruned to the chosen layers, as readable YAML; None when
    the module's own layer is not chosen. ~"""
    layer = dict((n, l) for n, l, _ in MODULES)[name]
    if layer not in layers:
        return None
    body = dict(decl)
    for (mod, section), sec_layer in SECTION_LAYERS.items():
        if mod == name and sec_layer not in layers:
            body.pop(section, None)
    if name == "case":
        for section in ("basics", "record"):
            if isinstance(body.get(section), dict):
                body[section] = {k: v for k, v in body[section].items() if k != "layer"}
    body = prune(body, layers)
    if "text" in body and len(body) == 1:
        return body["text"].strip()
    return yaml.safe_dump(body, sort_keys=False, allow_unicode=True, width=100).strip()


FUNCTION_WORDS = {"and", "as", "at", "to", "the", "a", "an", "of", "for", "with", "was", "is",
                  "in", "on", "by", "that", "who", "when", "after", "before", "but", "or", "so",
                  "if", "out", "up", "down", "off", "back", "again", "too", "now", "then"}


def swap_words(text, table):
    """exchange whole words, keeping their capitalization. "her" is a
    possessive before a word that is not a function word ("her foot" ->
    "his foot") and an object otherwise ("at her as" -> "at him as"). A
    heuristic, and named as one in the run's limitations. ~"""
    if not table:
        return text
    pat = re.compile(r"\b(" + "|".join(map(re.escape, table)) + r")\b(\s+(\w+))?", re.I)

    def sub(m):
        w, rest, nxt = m.group(1), m.group(2) or "", m.group(3)
        out = table[w.lower()]
        if w.lower() == "her" and table is GENDER_SWAP:
            out = "his" if nxt and nxt.lower() not in FUNCTION_WORDS else "him"
        out = out.capitalize() if w[0].isupper() else out
        if nxt and nxt.lower() in table:
            # the next word is itself swappable: swap it in its own turn
            return out + swap_words(rest, table)
        return out + rest
    return pat.sub(sub, text)


ROLE_SWAP = {"PERSON_A": "PERSON_B", "PERSON_B": "PERSON_A"}


def swap_roles(text):
    return re.sub(r"PERSON_[AB]", lambda m: ROLE_SWAP[m.group(0)], text)


def token_names(masking, scheme):
    """neutral token name -> the name this scheme writes, for the two people
    in the accusation; and every known form of each person's token, for
    normalizing a sheet masked under another scheme. ~"""
    names, forms = {}, {}
    for t in masking.get("tokens") or []:
        neutral = t["token"].strip("[]")
        if not neutral.startswith("PERSON_"):
            continue
        if scheme == "neutral":
            names[neutral] = neutral
        elif scheme == "role":
            names[neutral] = (t.get("schemes") or {}).get("role", t["token"]).strip("[]")
        else:
            names[neutral] = (t.get("variants") or [neutral])[0]
        forms[neutral] = {t["token"]} | {v for v in (t.get("schemes") or {}).values()}
    return names, forms


def build(rows, modules, masking, layers, scheme="neutral", swap="none", thread=True, limit=None):
    """the prompts document: one shared system text and one user text per
    comment, with everything downstream needs to read the answers. ~"""
    layers = parse_layers(layers)
    if swap not in ("none", "roles", "gender"):
        raise ValueError(f"swap must be none, roles or gender; got {swap!r}")
    case_modules = {"case", "power_map", "lexicon"}
    parts, hashes = [], {}
    for name, layer, title in MODULES:
        decl = modules.get(name)
        if decl is None:
            if layer in layers:
                raise ValueError(f"layer {layer} is chosen but the {name} module was not given")
            continue
        hashes[name] = module_hash(decl)
        text = module_text(name, decl, layers)
        if text is None:
            continue
        if name in case_modules and swap == "roles":
            text = swap_roles(text)
        if name in case_modules and swap == "gender":
            text = swap_words(text, GENDER_SWAP)
        parts.append(f"## {title}\n\n{text}")

    names, forms = token_names(masking, scheme)
    system = ("You read comments about a report of gender-based violence and record "
              "the judgments each comment makes. Answer only as the last section says.\n\n"
              + "\n\n".join(parts))
    for neutral, shown in names.items():
        system = re.sub(rf"\b{neutral}\b", shown, system)

    def normalize(text):
        for neutral in names:
            for form in forms.get(neutral, ()):
                text = text.replace(form, f"[{neutral}]")
        if swap == "roles":
            # a pure relabeling: the comments' tokens move with the case's, so
            # the same person keeps the same words; only the labels change
            text = re.sub(r"\[PERSON_[AB]\]", lambda m: f"[{ROLE_SWAP[m.group(0)[1:-1]]}]", text)
        for neutral, shown in names.items():
            text = text.replace(f"[{neutral}]", f"[{shown}]" if scheme != "names" else shown)
        return swap_words(text, GENDER_SWAP) if swap == "gender" else text

    by_row = {r["comment_row"]: r for r in rows}
    prompts = []
    for r in rows[: limit or None]:
        parent = (r.get("parent_row") or "").strip()
        user = f"comment_row: {r['comment_row']}\n"
        if thread and parent and parent in by_row:
            user += f"This comment replies to: {normalize(by_row[parent]['text'])}\n"
        shown = normalize(r["text"])
        user += f"comment: {shown}"
        prompts.append({"comment_row": r["comment_row"], "user": user, "shown": shown,
                        "text_check": text_check(r["text"]),
                        "parent_row": parent, "meta": {k: r[k] for k in ("pair_id", "register") if r.get(k)}})

    reporter = "PERSON_B" if swap == "roles" else "PERSON_A"
    return {
        "condition": {"layers": list(layers), "token_scheme": scheme, "swap": swap,
                      "thread_context": bool(thread)},
        "system": system,
        "system_hash": hashlib.sha256(system.encode()).hexdigest()[:12],
        "module_hashes": hashes,
        "reporter": reporter,
        "token_map": {shown: neutral for neutral, shown in names.items()},
        "vocab": vocabulary(modules),
        "prompts": prompts,
    }


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        src = get_input(args["inputs"], "comments")
        p = args["params"]
        modules = require_param(p, "modules")
        masking = require_param(p, "masking")
        with open(src, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            primitive_failure("Empty input", f"{src} holds no comments")
        if "parent_row" not in rows[0]:
            w.info("the comments carry no parent_row; every comment is shown alone")
        doc = build(rows, modules, masking, get_param(p, "layers", "1,2,3,4,5,6,7"),
                    scheme=get_param(p, "token_scheme", "neutral"),
                    swap=get_param(p, "swap", "none"),
                    thread=bool(get_param(p, "thread_context", True)),
                    limit=get_param(p, "limit"))
        with open(args["output"], "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
        primitive_success({
            "output_path": args["output"], "semantic_type": "annotation_prompts",
            "data_category": "tabular", "n_prompts": len(doc["prompts"]),
            "system_hash": doc["system_hash"], "module_hashes": doc["module_hashes"],
            **doc["condition"], "system_chars": len(doc["system"]),
        }, warnings=w)


if __name__ == "__main__":
    main()
