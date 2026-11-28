"""
tests/llm_experiment.py

Discourse Sprint 01.6, experiment E1: does the codebook's set of examples
make the annotator more stable? Three subcommands:

  build   print each condition's prompt size and hash, and the development
          rows its prompt quotes (nothing is sent)
  run     every condition, every run, every comment through both stages,
          in interleaved rounds, so a stopped run still leaves whole rounds
  score   Fleiss' kappa across runs: per item, pooled over every item
          (primary) and over the advocacy family (secondary); the paired
          bootstrap difference C1 minus C2; every failure counted

Conditions (the pre-registration is field-guide/docs/progress/discourse/sprint-01.6.md):
  C0  codebook v1.0, prompted exactly as in the pilot (hash 46dac0fa8227)
  C1  codebook v1.1, every section written for the model
  C2  C1 without its examples: anchors, near-misses and hard cases
      (ablation components 2 and 3)

Held fixed: the model, temperature 0, batches of 10 drawn once with a fixed
seed (the same comments share a batch in every condition, stage and run),
and every comment goes through stage 2, so routing cannot pass for
instability.

The anchors quote development comments, so C1's prompt contains some of
the comments it is scored on. Those rows are scored apart (the
contamination split); the primary analysis uses only the comments no
prompt quotes. Comments reach the model under per-batch ids (c01, c02,
...), because the codebook names development rows by key (r0001) and a
shared key would point the model at its own answer.

Run from the repo root. Needs:  pip install requests pyyaml
OpenRouter key:                 export OPENROUTER_API_KEY="..."
"""

import argparse
import csv
import hashlib
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import yaml
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import importlib.util                                               # noqa: E402

_spec = importlib.util.spec_from_file_location("llm_pilot", ROOT / "tests" / "llm_pilot.py")
lp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lp)

CODEBOOK_V1_1 = "seeds/codebooks/power_inversion_v1_1.yml"
SHEET = "plots/internet/megan_2022/.data/pilot_small/coding_sheet_masked.csv"
OUT_DIR = "plots/internet/megan_2022/.data/pilot_small/e1"
MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

EXAMPLE_KEYS = ("anchors", "near_misses", "hard_cases")
BOOKKEEPING = ("status", "replaces_v1")        # item fields that only the decisions log needs
CONDITIONS = {
    "C0": {"codebook": lp.CODEBOOK_V1_0, "drop": ()},
    "C1": {"codebook": CODEBOOK_V1_1, "drop": ()},
    "C2": {"codebook": CODEBOOK_V1_1, "drop": EXAMPLE_KEYS},
}
FAMILY = {                                     # the pre-registered secondary endpoint
    "C0": ["accused_advocacy", "reverse_victim", "himpathy"],
    "C1": ["credibility_accused_affirmed", "punishment_accused_opposed", "power_accused_victim"],
    "C2": ["credibility_accused_affirmed", "punishment_accused_opposed", "power_accused_victim"],
}
BATCH_SIZE = 10
BATCH_SEED = 5500
BOOT_SEED = 5500
BOOT_N = 2000

INSTRUCTIONS_V1_1 = """You are an annotator applying the codebook below to YouTube comments.
Read the primer, the axes, the base-rate card, the case module, the identity
module and the global rules before coding. Apply them exactly.

You will receive a JSON array of comments, each with "comment_row" and "text".
Return ONLY a JSON array, with one object per comment, in the same order, with
exactly the fields listed under output_schema.{stage}. Every flag is 0 or 1.
For every item you code 1, give its span in the evidence object, keyed by the
item's field name. No prose, no markdown fences, nothing before or after the array.

CODEBOOK:
"""


# ── the prompt builder ─────────────────────────────────────────────────────
def _strip(obj, drop):
    """A copy of obj with every key in drop removed, at any depth. ~"""
    if isinstance(obj, dict):
        return {k: _strip(v, drop) for k, v in obj.items() if k not in drop}
    if isinstance(obj, list):
        return [_strip(v, drop) for v in obj]
    return obj


def model_sections(codebook, drop=()):
    """The parts of a v1.1 codebook written for the model, in file order.

    A top-level section is kept when its audience is model. A section with
    no audience of its own (case_module) keeps only the subsections whose
    audience is model, so masking never reaches the prompt. Items lose their
    bookkeeping fields. Every key in drop is removed at any depth: that is
    how an ablation removes a component without editing text. ~"""
    out = {}
    for name, sec in codebook.items():
        if not isinstance(sec, dict):
            continue
        if sec.get("audience") == "model":
            out[name] = sec
        elif sec.get("audience") is None:
            kept = {k: v for k, v in sec.items()
                    if isinstance(v, dict) and v.get("audience") == "model"}
            if kept:
                out[name] = kept
    if "items" in out:
        out["items"] = _strip(out["items"], BOOKKEEPING)
    return _strip(out, tuple(drop))


@lru_cache(maxsize=None)
def build_prompts(condition):
    """(stage 1 prompt, stage 2 prompt, prompt hash) for a condition.

    C0 is the pilot's prompt exactly: its instructions and the v1.0 file as
    written, so the pilot's hash reproduces. v1.1 conditions send the model
    sections as YAML. ~"""
    spec = CONDITIONS[condition]
    text = (ROOT / spec["codebook"]).read_text(encoding="utf-8")
    if spec["codebook"] == lp.CODEBOOK_V1_0:
        s1 = lp.INSTRUCTIONS.format(stage="stage1") + text
        s2 = lp.INSTRUCTIONS.format(stage="stage2") + text
    else:
        body = yaml.safe_dump(model_sections(yaml.safe_load(text), spec["drop"]),
                              sort_keys=False, allow_unicode=True, width=100)
        s1 = INSTRUCTIONS_V1_1.format(stage="stage1") + body
        s2 = INSTRUCTIONS_V1_1.format(stage="stage2") + body
    return s1, s2, hashlib.sha256((s1 + s2).encode()).hexdigest()[:12]


def _norm(text):
    import re
    return " ".join(re.findall(r"[a-z0-9_\[\]]+", str(text).lower()))


def _quoted_strings(prompt):
    """Every quoted string in a prompt, normalized: the example texts and
    the phrases quoted inside rules. ~"""
    import re
    found = re.findall(r'"([^"\n]{2,400})"', prompt) + re.findall(r"'([^'\n]{2,400})'", prompt)
    return [_norm(q) for q in found if _norm(q)]


def quoted_rows(prompt, rows, n=6):
    """Development rows whose text a prompt contains: the contamination test.

    A comment of n words or more counts as quoted when any run of n of its
    words appears in the prompt. A shorter comment counts only when it
    matches a quoted string in the prompt, whole (under three words) or as
    a contained phrase (three words or more), so "this" is not found in
    every sentence that uses the word. ~"""
    body = _norm(prompt)
    quotes = _quoted_strings(prompt)
    hit = set()
    for r in rows:
        words = _norm(r["text"]).split()
        if not words:
            continue
        if len(words) >= n:
            grams = (" ".join(words[i:i + n]) for i in range(len(words) - n + 1))
            if any(g in body for g in grams):
                hit.add(r["comment_row"])
        else:
            t = " ".join(words)
            if any(t == q or (len(words) >= 3 and f" {t} " in f" {q} ") for q in quotes):
                hit.add(r["comment_row"])
    return hit


@lru_cache(maxsize=None)
def fields_for(condition):
    cb = yaml.safe_load((ROOT / CONDITIONS[condition]["codebook"]).read_text(encoding="utf-8"))
    return lp.label_fields(cb)


# ── batches ────────────────────────────────────────────────────────────────
def fixed_batches(rows, seed=BATCH_SEED, size=BATCH_SIZE):
    """The rows shuffled once with a seed and cut into batches. Every
    condition, stage and run uses these same batches. ~"""
    order = sorted(rows, key=lambda r: r["comment_row"])
    random.Random(seed).shuffle(order)
    return [order[i:i + size] for i in range(0, len(order), size)]


# ── run ────────────────────────────────────────────────────────────────────
class Pacer:
    """At least `gap` seconds between the starts of any two requests, across
    every thread, so the run stays under OpenRouter's 20 a minute. ~"""
    def __init__(self, gap):
        self.gap, self.lock, self.last = gap, threading.Lock(), 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            pause = self.last + self.gap - now
            if pause > 0:
                time.sleep(pause)
            self.last = time.monotonic()


class Budget:
    def __init__(self, cap):
        self.cap, self.used, self.lock, self.stopped = cap, 0, threading.Lock(), None

    def take(self):
        with self.lock:
            if self.stopped or self.used >= self.cap:
                self.stopped = self.stopped or "budget"
                return False
            self.used += 1
            return True

    def stop(self, why):
        with self.lock:
            self.stopped = self.stopped or why


def span_failures(obj, pairs, stage):
    """Items coded 1 with no evidence span. Recorded, never zeroed. ~"""
    ev = obj.get(f"{stage}_evidence") or obj.get("evidence") or {}
    if not isinstance(ev, dict):
        ev = {}
    return [f for f, _ in pairs
            if obj.get(f) in (1, "1") and f not in ("not_discourse", "not_codeable")
            and not str(ev.get(f, "")).strip()]


def label_batch(stage, batch, pairs, system, model, key, pacer, budget, raw_f, lock, needs_spans):
    ids = {f"c{i + 1:02d}": r["comment_row"] for i, r in enumerate(batch)}
    user = json.dumps([{"comment_row": cid, "text": r["text"]} for cid, r in zip(ids, batch)],
                      ensure_ascii=False)
    parsed, err = None, None
    for attempt in (1, 2):                      # one retry on a parse failure, as in the pilot
        if not budget.take():
            return None
        pacer.wait()
        t0 = time.monotonic()
        content, err = lp.call_model(model, system, user, key)
        with lock:
            raw_f.write(json.dumps({"stage": stage, "attempt": attempt, "ids": ids, "error": err,
                                    "seconds": round(time.monotonic() - t0, 1),
                                    "content": content}) + "\n")
            raw_f.flush()
        if err == "daily_limit":
            budget.stop("daily_limit")
            return None
        if err and err.startswith("http_4"):      # a bad key or model id: stop everything
            budget.stop(err[:120])
            return None
        parsed = lp.parse_array(content) if not err else None
        if parsed is not None or (err and err.startswith(("http_4", "bad_response"))):
            break
    by_row = {ids.get(str(o.get("comment_row"))): o for o in (parsed or []) if isinstance(o, dict)}
    out = {}
    for r in batch:
        obj = by_row.get(r["comment_row"], {})
        rec = lp.validate(obj, pairs)
        status = "ok" if rec else ("refused_or_error" if err else "parse_failure")
        out[r["comment_row"]] = {**(rec or {}), "status": status,
                                 "spans_missing": ";".join(span_failures(obj, pairs, stage))
                                 if (rec and needs_spans) else "",
                                 "evidence": json.dumps(obj.get(f"{stage}_evidence", {}),
                                                        ensure_ascii=False) if rec else ""}
    return out


def one_run(condition, run, rows, model, key, pacer, budget, out):
    tag = f"{condition}_run{run}"
    path = out / f"labels_{tag}.csv"
    if path.exists():
        return tag, "kept (already complete)"
    s1p, s2p, phash = build_prompts(condition)
    p1, p2 = fields_for(condition)
    spans = condition != "C0"
    batches = fixed_batches(rows)
    labels = {r["comment_row"]: {} for r in rows}
    lock = threading.Lock()
    with open(out / f"raw_{tag}.jsonl", "w", encoding="utf-8") as raw_f:
        for stage, pairs, system in (("s1", p1, s1p), ("s2", p2, s2p)):
            for b, batch in enumerate(batches):
                got = label_batch(stage, batch, pairs, system, model, key, pacer, budget,
                                  raw_f, lock, spans)
                if got is None:
                    return tag, f"stopped ({budget.stopped}); not written, will rerun"
                for k, v in got.items():
                    labels[k].update({c: v.get(c, "") for _, c in pairs})
                    labels[k][f"{stage}_status"] = v["status"]
                    labels[k][f"{stage}_batch"] = b
                    labels[k][f"{stage}_spans_missing"] = v["spans_missing"]
                    labels[k][f"{stage}_evidence"] = v["evidence"]
    cols = (["comment_row", "s1_status", "s2_status"] + [c for _, c in p1 + p2] +
            ["s1_batch", "s2_batch", "s1_spans_missing", "s2_spans_missing",
             "s1_evidence", "s2_evidence"])
    tmp = path.with_suffix(".part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=lp.unique_columns(cols))
        w.writeheader()
        for r in rows:
            w.writerow({"comment_row": r["comment_row"], **labels[r["comment_row"]]})
    tmp.rename(path)                             # a run exists only once it is whole
    json.dump({"condition": condition, "run": run, "model": model, "prompt_hash": phash,
               "codebook": CONDITIONS[condition]["codebook"],
               "dropped": list(CONDITIONS[condition]["drop"]),
               "batch_size": BATCH_SIZE, "batch_seed": BATCH_SEED, "temperature": 0,
               "rows": len(rows), "finished_at": datetime.now(timezone.utc).isoformat()},
              open(out / f"run_{tag}.json", "w"), indent=2)
    return tag, "written"


def cmd_run(a):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set in this shell.")
    with open(ROOT / a.sheet, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = ROOT / a.out_dir
    out.mkdir(parents=True, exist_ok=True)
    conds = a.conditions.split(",")
    tasks = [(c, r) for r in range(1, a.runs + 1) for c in conds]   # round by round
    pacer, budget = Pacer(a.gap), Budget(a.max_requests)
    print(f"{len(tasks)} runs ({', '.join(conds)} x {a.runs}), {len(rows)} comments, "
          f"{a.workers} at a time, request cap {a.max_requests}")
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = {pool.submit(one_run, c, r, rows, a.model, key, pacer, budget, out): (c, r)
                for c, r in tasks}
        for fut in as_completed(futs):
            tag, msg = fut.result()
            print(f"  {tag}: {msg}   (requests used: {budget.used})")
    print(f"\nrequests used: {budget.used}; stopped: {budget.stopped}")
    print(f"labels: {out}/labels_C*_run*.csv   score with: python tests/llm_experiment.py score")


# ── statistics ─────────────────────────────────────────────────────────────
def fleiss_binary(matrix):
    """Fleiss' kappa for binary codes. matrix: one list per subject, one
    0/1 per rater (here, per run). None when no rater ever said 1, or every
    rater always did: kappa is undefined there, and it is reported as
    untestable rather than as perfect. ~"""
    if not matrix or len(matrix[0]) < 2:
        return None
    n = len(matrix[0])
    ones = [sum(row) for row in matrix]
    p1 = sum(ones) / (len(matrix) * n)
    pe = p1 ** 2 + (1 - p1) ** 2
    if pe >= 1:
        return None
    pbar = sum((k * (k - 1) + (n - k) * (n - k - 1)) / (n * (n - 1)) for k in ones) / len(matrix)
    return (pbar - pe) / (1 - pe)


def positive_unanimity(matrix):
    """Of the subjects any run coded 1, the share every run coded 1. ~"""
    hit = [row for row in matrix if any(row)]
    return (sum(all(row) for row in hit) / len(hit)) if hit else None


def interval(values):
    v = sorted(x for x in values if x is not None)
    if len(v) < BOOT_N * 0.5:                    # undefined in most resamples
        return None, None
    return v[int(0.025 * len(v))], v[min(len(v) - 1, int(0.975 * len(v)))]


def items_of(condition):
    """Every binary item a condition codes, without the uncertainty flags. ~"""
    p1, p2 = fields_for(condition)
    return [c for _, c in p1 + p2 if not c.endswith("uncertain")]


def stage_of(col, condition):
    return "s1" if col in {c for _, c in fields_for(condition)[0]} else "s2"


def load_runs(out, condition):
    runs = []
    for p in sorted(out.glob(f"labels_{condition}_run*.csv")):
        with open(p, newline="", encoding="utf-8") as f:
            runs.append({r["comment_row"]: r for r in csv.DictReader(f)})
    return runs


def subject_matrix(runs, items, condition, keep):
    """(row, item) subjects ok in every run, each a list of 0/1 across runs.
    A row that failed in any run is left out of that item, never set to 0. ~"""
    subjects, failed = {}, 0
    for k in keep:
        for c in items:
            st = stage_of(c, condition)
            if all(run.get(k, {}).get(f"{st}_status") == "ok" for run in runs):
                subjects[(k, c)] = [int(run[k][c]) for run in runs]
            else:
                failed += 1
    return subjects, failed


def boot(subjects, rows, stat, seed=BOOT_SEED, n=BOOT_N):
    """Resample comments (not comment-item pairs), so every item of a
    comment travels together. ~"""
    rng = random.Random(seed)
    by_row = {}
    for (k, c), v in subjects.items():
        by_row.setdefault(k, []).append(v)
    rows = [k for k in rows if k in by_row]
    out = []
    for _ in range(n):
        pick = [rows[rng.randrange(len(rows))] for _ in rows]
        out.append(stat([v for k in pick for v in by_row[k]]))
    return out


def paired_difference(sa, sb, rows, seed=BOOT_SEED, n=BOOT_N):
    """Bootstrap of kappa(a) minus kappa(b) over the same resampled comments. ~"""
    rng = random.Random(seed)
    ra, rb = {}, {}
    for (k, _), v in sa.items():
        ra.setdefault(k, []).append(v)
    for (k, _), v in sb.items():
        rb.setdefault(k, []).append(v)
    rows = [k for k in rows if k in ra and k in rb]
    diffs = []
    for _ in range(n):
        pick = [rows[rng.randrange(len(rows))] for _ in rows]
        ka = fleiss_binary([v for k in pick for v in ra[k]])
        kb = fleiss_binary([v for k in pick for v in rb[k]])
        diffs.append(None if ka is None or kb is None else ka - kb)
    point_a = fleiss_binary([v for k in rows for v in ra[k]])
    point_b = fleiss_binary([v for k in rows for v in rb[k]])
    point = None if point_a is None or point_b is None else point_a - point_b
    return point, interval(diffs), len(rows)


def fmt(x):
    return "  n/a" if x is None else f"{x:5.2f}"


def cmd_score(a):
    out = ROOT / a.out_dir
    with open(ROOT / a.sheet, newline="", encoding="utf-8") as f:
        sheet = list(csv.DictReader(f))
    all_rows = [r["comment_row"] for r in sheet]
    quoted = set()
    for cond in CONDITIONS:
        quoted |= quoted_rows(build_prompts(cond)[1], sheet)
    held_out = [k for k in all_rows if k not in quoted]
    in_prompt = [k for k in all_rows if k in quoted]
    print(f"rows: {len(all_rows)}; quoted (some prompt contains the comment): {len(in_prompt)}; "
          f"held out: {len(held_out)}, the rows every conclusion rests on\n")

    table, runs_by, summary = [], {}, []
    for cond in CONDITIONS:
        runs = load_runs(out, cond)
        runs_by[cond] = runs
        if len(runs) < 2:
            print(f"{cond}: {len(runs)} complete run(s); needs 2 or more to score")
            continue
        assert len({json.load(open(p))["prompt_hash"] for p in out.glob(f"run_{cond}_run*.json")}) == 1, \
            f"{cond}'s runs were made with different prompts; score them apart"
        items = items_of(cond)
        fails = {s: sum(r.get(f"{s}_status") != "ok" for run in runs for r in run.values())
                 for s in ("s1", "s2")}
        spans = sum(1 for run in runs for r in run.values()
                    for s in ("s1", "s2") if r.get(f"{s}_spans_missing"))
        print(f"{cond}: {len(runs)} runs; failed rows s1 {fails['s1']}, s2 {fails['s2']}; "
              f"rows with a missing span {spans}")
        for c in items:
            subj, failed = subject_matrix(runs, [c], cond, held_out)
            m = list(subj.values())
            k = fleiss_binary(m)
            lo, hi = interval(boot(subj, held_out, fleiss_binary)) if k is not None else (None, None)
            table.append({"condition": cond, "item": c, "runs": len(runs), "subjects": len(m),
                          "failed": failed, "any_positive": sum(any(v) for v in m),
                          "fleiss_kappa": None if k is None else round(k, 3),
                          "ci_lo": None if lo is None else round(lo, 3),
                          "ci_hi": None if hi is None else round(hi, 3),
                          "positive_unanimity": (None if positive_unanimity(m) is None
                                                 else round(positive_unanimity(m), 3)),
                          "family": int(c in FAMILY[cond])})
    if not table:
        return
    with open(out / "e1_items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

    scopes = (("PRIMARY", "every item, pooled", lambda c: items_of(c)),
              ("SECONDARY", "the advocacy family", lambda c: FAMILY[c]))
    for label, name, pick in scopes:
        print(f"\n{label}: {name}, Fleiss' kappa across runs")
        pooled = {}
        for cond, runs in runs_by.items():
            if len(runs) < 2:
                continue
            for split, keep in (("held_out", held_out), ("quoted", in_prompt)):
                subj, _ = subject_matrix(runs, pick(cond), cond, keep)
                m = list(subj.values())
                k = fleiss_binary(m)
                ci = interval(boot(subj, keep, fleiss_binary)) if k is not None else (None, None)
                pooled[(cond, split)] = subj
                summary.append({"scope": name, "condition": cond, "rows": split, "subjects": len(m),
                                "positives": sum(any(v) for v in m),
                                "kappa": None if k is None else round(k, 3),
                                "ci_lo": None if ci[0] is None else round(ci[0], 3),
                                "ci_hi": None if ci[1] is None else round(ci[1], 3)})
                print(f"  {cond} {split:<9} kappa {fmt(k)}  95% [{fmt(ci[0])}, {fmt(ci[1])}]  "
                      f"subjects {len(m)}, with any 1: {sum(any(v) for v in m)}, "
                      f"positive unanimity {fmt(positive_unanimity(m))}")
        if ("C1", "held_out") in pooled and ("C2", "held_out") in pooled:
            d, (lo, hi), n = paired_difference(pooled[("C1", "held_out")],
                                               pooled[("C2", "held_out")], held_out)
            verdict = ("undefined (too few positives)" if lo is None else
                       "no difference detected" if lo <= 0 <= hi else
                       "the examples make it more stable" if lo > 0 else
                       "the examples make it less stable")
            summary.append({"scope": name, "condition": "C1-C2", "rows": "held_out", "subjects": n,
                            "positives": "", "kappa": None if d is None else round(d, 3),
                            "ci_lo": None if lo is None else round(lo, 3),
                            "ci_hi": None if hi is None else round(hi, 3)})
            print(f"  C1 - C2, paired over {n} held-out comments: {fmt(d)}  "
                  f"95% [{fmt(lo)}, {fmt(hi)}]  -> {verdict}")
    with open(out / "e1_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    print(f"\nwritten: {out}/e1_summary.csv")
    print(f"\nwritten: {out}/e1_items.csv")
    print("C0 is context, not a test: v1.0 and v1.1 items are different constructs.")


def cmd_build(a):
    with open(ROOT / a.sheet, newline="", encoding="utf-8") as f:
        sheet = list(csv.DictReader(f))
    union = set()
    for cond in CONDITIONS:
        s1, s2, h = build_prompts(cond)
        q = quoted_rows(s2, sheet)
        union |= q
        print(f"{cond}: hash {h}  prompt {len(s1):,} chars  quotes {len(q)} development comments")
    print(f"held out (quoted in no prompt): {len(sheet) - len(union)} of {len(sheet)}")
    print("comments reach the model under per-batch ids (c01, c02, ...), so a row key in the "
          "codebook cannot point at a comment")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pb = sub.add_parser("build")
    pb.add_argument("--sheet", default=SHEET)
    pr = sub.add_parser("run")
    pr.add_argument("--runs", type=int, default=5)
    pr.add_argument("--conditions", default="C1,C2,C0")
    pr.add_argument("--workers", type=int, default=6)
    pr.add_argument("--gap", type=float, default=3.2, help="seconds between request starts")
    pr.add_argument("--max-requests", type=int, default=400)
    pr.add_argument("--model", default=MODEL)
    pr.add_argument("--sheet", default=SHEET)
    pr.add_argument("--out-dir", default=OUT_DIR)
    ps = sub.add_parser("score")
    ps.add_argument("--sheet", default=SHEET)
    ps.add_argument("--out-dir", default=OUT_DIR)
    a = p.parse_args()
    {"build": cmd_build, "run": cmd_run, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
