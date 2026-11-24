"""
soil/_shared/discourse_answers.py
Kalli A. Hale | November 2026 | rewildingCities

One checker for every reader of the discourse codebook. A language model's
answer (annotate_comments) and Kalli's coding sheet (read_coding_sheet) are
checked by the same rules, so a human reading and a model reading of the
same answers can never differ because they were checked differently.

What is checked, for each judgment:
  about, axis, direction   must be the codebook's own words, or the judgment
                           is set aside as unreadable and named in the notes
  structures, move,        an unknown value is dropped and flagged
  stereotype, parties      (unknown_structure, unknown_move,
                           unknown_stereotype, unknown_party)
  evidence                 the quoted span (CB-D43):
                             span_failure     no span at all
                             span_not_found   the span is not in the comment
                                              as the reader saw it
                             span_too_long    more than 15 words, the limit
                                              the output schema's instruction
                                              sets

A flag never deletes a judgment. What counts toward the indicators is
derive_judgments' rule: a judgment with no span, or a span that is not in
the comment, does not count; a span that is too long still counts. Both are
counted apart, so parse_audit can report them.

The span is looked for in `shown`: the comment exactly as the reader saw it,
after masking, the token scheme and any swap. Case, runs of whitespace,
curly against straight quotes and the brackets around a token are forgiven.
A span must start and end on whole words ("lie" is not found in "believe").
An ellipsis may join pieces of one span, each found in order. A span quoted
from the parent comment is not found: the instruction asks for a span of the
comment itself.

The reader's vocabulary is built here too, from the same seeds the prompt is
built from, so the prompt and both readers name exactly the same values.
"""
import hashlib
import json
import re

AXES = {"credibility": ("believed", "discredited"),
        "concern": ("present", "dismissed"),
        "punishment": ("deserved", "opposed"),
        "power": ("agent", "threat", "victim", "erased")}
PERSONS = ("PERSON_A", "PERSON_B", "RECORD")
COMMENT_FLAGS = ("not_discourse", "case_reference", "counter_speech", "uncertain")
MAX_SPAN_WORDS = 15
NOT_COUNTED = {"span_failure", "span_not_found"}
ELLIPSIS = re.compile(r"\.\.\.+|\u2026")
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "})


def module_hash(decl):
    """a declaration's hash, the way build_prompts records it. ~"""
    return hashlib.sha256(json.dumps(decl, sort_keys=True).encode()).hexdigest()[:12]


def vocabulary(modules):
    """the values a judgment may name, from the seeds. ~"""
    moves = modules.get("moves") or {}
    return {
        "structures": [s["id"] for s in (modules.get("structures") or {}).get("structures", [])],
        "moves": [m["id"] for m in moves.get("moves", [])] + [m["id"] for m in moves.get("darvo", [])],
        "stereotypes": [s["id"] for s in moves.get("stereotypes", [])],
        "record_parties": (modules.get("output_schema") or {}).get("record_parties", []),
    }


def normalize(text):
    """text as a span is compared: straight quotes, no token brackets, one
    space between words, casefolded. ~"""
    t = str(text or "").translate(QUOTES).replace("[", "").replace("]", "")
    return re.sub(r"\s+", " ", t).strip().casefold()


def span_flags(evidence, shown):
    """the span flags one judgment's evidence earns against the comment. ~"""
    ev = str(evidence or "").strip()
    if not ev:
        return ["span_failure"]
    flags = []
    if shown is not None:
        hay = normalize(shown)
        at = 0
        for piece in (normalize(p) for p in ELLIPSIS.split(ev)):
            if not piece:
                continue
            edge_l = r"\b" if re.match(r"\w", piece) else ""
            edge_r = r"\b" if re.search(r"\w$", piece) else ""
            m = re.compile(edge_l + re.escape(piece) + edge_r).search(hay, at)
            if not m:
                flags.append("span_not_found")
                break
            at = m.end()
    words = [w for w in re.split(r"\s+", ELLIPSIS.sub(" ", ev)) if w.strip(".,;:!?\"'")]
    if len(words) > MAX_SPAN_WORDS:
        flags.append("span_too_long")
    return flags


def counts(judgment):
    """whether a checked judgment counts toward the indicators (CB-D43). ~"""
    return not (NOT_COUNTED & set(judgment.get("flags", [])))


def check_answer(obj, vocab, token_map=None, shown=None):
    """an answer checked against the codebook: persons back to their neutral
    tokens, unknown values set aside and named, spans checked against the
    comment the reader saw. returns (labels, notes). ~"""
    notes = []
    tm = {k.strip("[]").lower(): v for k, v in (token_map or {}).items()}
    labels = {k: (1 if str(obj.get(k, 0)).strip() in ("1", "true", "True") else 0) for k in COMMENT_FLAGS}
    judgments = []
    for j in obj.get("judgments") or []:
        if not isinstance(j, dict):
            notes.append("a judgment that is not an object")
            continue
        about = str(j.get("about", "")).strip().strip("[]")
        about = tm.get(about.lower(), about.upper() if about.upper() in PERSONS else about)
        axis, direction = j.get("axis"), j.get("direction")
        if about not in PERSONS or axis not in AXES or direction not in AXES[axis]:
            notes.append(f"unreadable judgment: {about}/{axis}/{direction}")
            continue
        if about == "RECORD" and axis != "credibility":
            notes.append(f"the record judged on {axis}")
            continue
        flags = []
        given = j.get("structures") or []
        structures = [s for s in given if s in vocab["structures"]]
        if len(structures) != len(given):
            flags.append("unknown_structure")
        move = j.get("move") if j.get("move") in vocab["moves"] else None
        if j.get("move") and not move:
            flags.append("unknown_move")
        stereo = j.get("stereotype") if j.get("stereotype") in vocab["stereotypes"] else None
        if j.get("stereotype") and not stereo:
            flags.append("unknown_stereotype")
        named = j.get("requires_wrong") or []
        parties = [x for x in named if x in vocab["record_parties"]]
        if len(parties) != len(named):
            flags.append("unknown_party")
        evidence = str(j.get("evidence") or "").strip()
        flags += span_flags(evidence, shown)
        judgments.append({"about": about, "axis": axis, "direction": direction,
                          "structures": structures, "move": move, "stereotype": stereo,
                          "requires_wrong": parties, "evidence": evidence, "flags": flags})
    labels["judgments"] = judgments
    return labels, notes
