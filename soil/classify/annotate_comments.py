"""
soil/classify/annotate_comments.py
Kalli A. Hale | November 2026 | rewildingCities

Prompts -> the reader's judgments, one record per comment per run.

The reader is a language model. This step asks it, stores every raw answer,
and checks each answer against the output schema the prompts carry. What it
cannot read is recorded as what it is (a parse failure, a refusal, an HTTP
error), never as a zero. A judgment with no quoted span, or with a value the
codebook does not list, is kept but marked, so derive can count it apart.
Every answer is checked by soil/_shared/discourse_answers.py, the same
checker read_coding_sheet uses for Kalli's coding, against the comment as
the reader saw it (the prompt's `shown`), so a quoted span that is not in
the comment is flagged (CB-D43).

A comment a blind coding sheet holds is never sent to a model until the
sheet is sealed (D-417): given the plot's holds file, this step refuses the
whole run if any prompt's text_check is held, before asking anything.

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

from soil._shared.discourse_answers import check_answer  # noqa: E402
from soil._shared import blind_holds  # noqa: E402

PRIMITIVE = "annotate_comments"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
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
                    labels, notes = check_answer(obj, doc["vocab"], doc.get("token_map"), pr.get("shown"))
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
        holds_path = get_input(args["inputs"], "holds", required=False)
        if holds_path:
            held = blind_holds.held_checks(blind_holds.load(holds_path))
            hit = [pr["comment_row"] for pr in doc["prompts"] if pr.get("text_check") in held]
            if hit:
                primitive_failure("Held for a blind sheet",
                                  f"{len(hit)} comment(s) are held for a blind coding sheet that is not sealed "
                                  f"(first: {', '.join(hit[:5])}); no model reads them until it is")
        else:
            w.warn("no holds file was given, so no comment was checked against a blind sheet")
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
               "reader": {"kind": "model", "backend": backend, "model": get_param(p, "model", None)},
               "records": records}
        with open(args["output"], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        primitive_success({"output_path": args["output"], "semantic_type": "comment_labels",
                           "data_category": "tabular", "backend": backend, "model": out["model"],
                           "runs": runs, "n_records": len(records), "statuses": counts,
                           "system_hash": doc["system_hash"]}, warnings=w)


if __name__ == "__main__":
    main()
