"""
soil/classify/annotate_comments.py
Kalli A. Hale | November 2026 | rewildingCities

Prompts -> the reader's judgments, one record per comment per run.

The reader is a language model. This step asks it, stores every raw answer,
and checks each answer against the output schema the prompts carry. What it
cannot read is recorded as what it is (a parse failure, a refusal, an HTTP
error), never as a zero. A judgment with no quoted span, or with a value the
codebook does not list, is kept but marked, so derive can count it apart.

Backends (one function each, so a new one is one function):
  openrouter         the hosted API the pilot used; key from OPENROUTER_API_KEY
  openai_compatible  any server that speaks /v1/chat/completions, such as
                     vLLM serving an open-weight model on Explorer; base_url
                     in params, key (if any) from the env var named in params
  replay             answers read from a file of earlier raw answers, keyed by
                     comment_row, so a run can be re-derived without asking
                     again, and tests run offline

Repeated runs (runs > 1) ask the same prompt again; derive turns them into
soft labels. Temperature and the model are recorded on every record.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"prompts": <annotation_prompts .json>}
  output : comment_labels (.json)
  params : {"backend": "openrouter", "model": "<id>", "temperature": 0,
            "runs": 1, "max_tokens": 1500, "base_url": null,
            "api_key_env": "OPENROUTER_API_KEY", "replay_file": null,
            "request_delay": 0, "limit": null}
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

PRIMITIVE = "annotate_comments"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
AXES = {"credibility": {"believed", "discredited"},
        "concern": {"present", "dismissed"},
        "punishment": {"deserved", "opposed"},
        "power": {"agent", "threat", "victim", "erased"}}
REFUSAL = re.compile(r"\b(I can(?:'|’)t help|I cannot assist|I won(?:'|’)t be able|as an AI)\b", re.I)


# ── backends ────────────────────────────────────────────────────────────────
def _post(url, body, key=None, timeout=180):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode())
        return data["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as e:
        return None, f"http_{e.code}: {e.read().decode(errors='replace')[:200]}"
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
        return None, f"request_error: {str(e)[:200]}"


def ask_chat(url, key, model, system, user, temperature, max_tokens, seed):
    body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    if seed is not None:
        body["seed"] = seed
    return _post(url, body, key)


def make_backend(p):
    backend = get_param(p, "backend", "openrouter")
    if backend == "replay":
        path = require_param(p, "replay_file")
        with open(path, encoding="utf-8") as fh:
            answers = json.load(fh)

        def replay(system, user, row, run):
            got = answers.get(row)
            if isinstance(got, list):
                got = got[run] if run < len(got) else None
            return (got, None) if got is not None else (None, "replay_missing")
        return backend, replay
    if backend in ("openrouter", "openai_compatible"):
        url = OPENROUTER_URL if backend == "openrouter" else \
            require_param(p, "base_url").rstrip("/") + "/chat/completions"
        env = get_param(p, "api_key_env", "OPENROUTER_API_KEY" if backend == "openrouter" else None)
        key = os.environ.get(env) if env else None
        if backend == "openrouter" and not key:
            primitive_failure("Missing key", f"{env} is not set in this shell")
        model = require_param(p, "model")
        temp = float(get_param(p, "temperature", 0))
        max_tokens = int(get_param(p, "max_tokens", 1500))

        def live(system, user, row, run):
            return ask_chat(url, key, model, system, user, temp, max_tokens, seed=run)
        return backend, live
    primitive_failure("Unknown backend", f"backend must be openrouter, openai_compatible or replay; got {backend!r}")


# ── reading an answer ───────────────────────────────────────────────────────
def parse_object(text):
    """the first JSON object in an answer, or None. ~"""
    if not text:
        return None
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        obj = json.loads(t[start:end + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def check(obj, vocab, token_map):
    """an answer checked against the codebook: persons back to their neutral
    tokens, unknown values set aside and named. returns (labels, notes). ~"""
    notes = []
    persons = {"PERSON_A", "PERSON_B", "RECORD"}
    tm = {k.strip("[]").lower(): v for k, v in (token_map or {}).items()}
    labels = {k: (1 if str(obj.get(k, 0)).strip() in ("1", "true", "True") else 0)
              for k in ("not_discourse", "case_reference", "counter_speech", "uncertain")}
    judgments = []
    for j in obj.get("judgments") or []:
        if not isinstance(j, dict):
            notes.append("a judgment that is not an object")
            continue
        about = str(j.get("about", "")).strip().strip("[]")
        about = tm.get(about.lower(), about.upper() if about.upper() in persons else about)
        axis, direction = j.get("axis"), j.get("direction")
        if about not in persons or axis not in AXES or direction not in AXES[axis]:
            notes.append(f"unreadable judgment: {about}/{axis}/{direction}")
            continue
        if about == "RECORD" and axis != "credibility":
            notes.append(f"the record judged on {axis}")
            continue
        flags = []
        structures = [s for s in (j.get("structures") or []) if s in vocab["structures"]]
        if len(structures) != len(j.get("structures") or []):
            flags.append("unknown_structure")
        move = j.get("move") if j.get("move") in vocab["moves"] else None
        if j.get("move") and not move:
            flags.append("unknown_move")
        stereo = j.get("stereotype") if j.get("stereotype") in vocab["stereotypes"] else None
        if j.get("stereotype") and not stereo:
            flags.append("unknown_stereotype")
        parties = [x for x in (j.get("requires_wrong") or []) if x in vocab["record_parties"]]
        evidence = str(j.get("evidence") or "").strip()
        if not evidence:
            flags.append("span_failure")
        judgments.append({"about": about, "axis": axis, "direction": direction,
                          "structures": structures, "move": move, "stereotype": stereo,
                          "requires_wrong": parties, "evidence": evidence, "flags": flags})
    labels["judgments"] = judgments
    return labels, notes


def annotate(doc, ask, runs=1, delay=0.0, limit=None):
    records = []
    for pr in doc["prompts"][: limit or None]:
        for run in range(runs):
            raw, err = ask(doc["system"], pr["user"], pr["comment_row"], run)
            rec = {"comment_row": pr["comment_row"], "run": run, "raw": raw, "meta": pr.get("meta", {})}
            if err:
                rec.update(status="request_failure", error=err, labels=None)
            else:
                obj = parse_object(raw)
                if obj is None:
                    rec.update(status="refusal" if REFUSAL.search(raw or "") else "parse_failure",
                               labels=None)
                else:
                    labels, notes = check(obj, doc["vocab"], doc.get("token_map"))
                    rec.update(status="ok", labels=labels, notes=notes)
            records.append(rec)
            if delay:
                time.sleep(delay)
    return records


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        with open(get_input(args["inputs"], "prompts"), encoding="utf-8") as fh:
            doc = json.load(fh)
        backend, ask = make_backend(p)
        runs = int(get_param(p, "runs", 1))
        # a replay asks no server, so it waits for none
        delay = 0.0 if backend == "replay" else float(get_param(p, "request_delay", 0) or 0)
        records = annotate(doc, ask, runs=runs, delay=delay, limit=get_param(p, "limit"))
        counts = {}
        for r in records:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        failed = sum(v for k, v in counts.items() if k != "ok")
        if failed:
            w.warn(f"{failed} of {len(records)} answer(s) could not be read: {counts}")
        out = {"condition": doc["condition"], "system_hash": doc["system_hash"],
               "module_hashes": doc["module_hashes"], "reporter": doc["reporter"],
               "vocab": doc["vocab"], "backend": backend,
               "model": get_param(p, "model", None), "temperature": get_param(p, "temperature", 0),
               "runs": runs, "run_at": datetime.now(timezone.utc).isoformat(),
               "records": records}
        with open(args["output"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        primitive_success({"output_path": args["output"], "semantic_type": "comment_labels",
                           "data_category": "tabular", "backend": backend, "model": out["model"],
                           "runs": runs, "n_records": len(records), "statuses": counts,
                           "system_hash": doc["system_hash"]}, warnings=w)


if __name__ == "__main__":
    main()
