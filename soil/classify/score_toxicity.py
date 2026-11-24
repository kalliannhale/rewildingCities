"""
soil/classify/score_toxicity.py
Kalli A. Hale | November 2026 | rewildingCities

Masked comments -> an open-weight toxicity classifier's scores, one row per
comment (D-422), for discriminant_validity: power inversion should not
reduce to toxicity, and roots/metrics/compare_toxicity.py tests whether it
does.

LOCAL, ON PURPOSE. The classifier runs where the comments are, so no masked
text leaves for a hosted service, and its weights are pinned, so anyone can
rerun it. The field's hosted default, Perspective API, took its last usage
requests in February 2026 and closes after December 31, 2026, and its model
changed without versions while it ran: a baseline nobody can rerun cannot
anchor a claim.

What the classifier reads is the comment as masked, tokens and all, so it
sees what the reader sees. A comment held for a blind sheet is refused
(D-417): a classifier's score is a model's answer too.

Backends (one function each, imported only when asked for, so the suite
runs without them):
  detoxify      the Detoxify package; model is original, unbiased or
                multilingual. Needs pip install detoxify, and downloads its
                weights once.
  transformers  any Hugging Face text classifier, by model id and a pinned
                revision; every label's score is kept
  replay        scores read from a file, {comment_row: {attribute: score}},
                so tests run offline

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"comments": <masked_comments .csv>, "holds": <blind_holds .yml> (optional)}
  output : toxicity_scores (.csv): comment_row, tox_<attribute>, ...
  params : {"backend": "detoxify", "model": "unbiased", "revision": null,
            "batch_size": 16, "replay_file": null, "limit": null}
"""
import csv
import json

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from soil._shared import blind_holds  # noqa: E402
from soil._shared.coding_sheet import text_check  # noqa: E402

PRIMITIVE = "score_toxicity"


def detoxify_backend(p):
    try:
        import detoxify
    except ImportError:
        primitive_failure("Missing package", "the detoxify backend needs pip install detoxify")
    model = detoxify.Detoxify(get_param(p, "model", "unbiased"))
    version = getattr(detoxify, "__version__", "unknown")

    def score(texts):
        got = model.predict(list(texts))
        return [{k: float(v[i]) for k, v in got.items()} for i in range(len(texts))]
    return score, {"package": "detoxify", "package_version": version, "model": get_param(p, "model", "unbiased")}


def transformers_backend(p):
    try:
        import transformers
    except ImportError:
        primitive_failure("Missing package", "the transformers backend needs pip install transformers")
    model, revision = require_param(p, "model"), require_param(p, "revision")
    clf = transformers.pipeline("text-classification", model=model, revision=revision, top_k=None,
                                truncation=True)

    def score(texts):
        return [{d["label"].lower().replace(" ", "_"): float(d["score"]) for d in out} for out in clf(list(texts))]
    return score, {"package": "transformers", "package_version": transformers.__version__, "model": model,
                   "revision": revision}


def replay_backend(p):
    with open(require_param(p, "replay_file"), encoding="utf-8") as fh:
        stored = json.load(fh)

    def score(texts, keys=None):
        return [stored.get(k) for k in keys]
    return score, {"package": "replay", "model": get_param(p, "model", "replay")}


def score_all(rows, score, batch, keyed=False):
    out = []
    for i in range(0, len(rows), batch):
        part = rows[i:i + batch]
        got = score([r["text"] for r in part], [r["comment_row"] for r in part]) if keyed else \
            score([r["text"] for r in part])
        out += [(r["comment_row"], g) for r, g in zip(part, got)]
    return out


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        with open(get_input(args["inputs"], "comments"), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            primitive_failure("Empty input", "the comments hold no rows")
        rows = rows[: get_param(p, "limit") or None]
        holds_path = get_input(args["inputs"], "holds", required=False)
        if holds_path:
            held = blind_holds.held_checks(blind_holds.load(holds_path))
            hit = [r["comment_row"] for r in rows if text_check(r["text"]) in held]
            if hit:
                primitive_failure("Held for a blind sheet", f"{len(hit)} comment(s) are held for a blind sheet "
                                  f"that is not sealed (first: {', '.join(hit[:5])}); no model reads them until it is")
        else:
            w.warn("no holds file was given, so no comment was checked against a blind sheet")
        backend = get_param(p, "backend", "detoxify")
        makers = {"detoxify": detoxify_backend, "transformers": transformers_backend, "replay": replay_backend}
        if backend not in makers:
            primitive_failure("Unknown backend", f"backend must be one of {', '.join(makers)}; got {backend!r}")
        score, about = makers[backend](p)
        scored = score_all(rows, score, int(get_param(p, "batch_size", 16)), keyed=backend == "replay")
        attrs = []
        for _, g in scored:
            attrs += [a for a in (g or {}) if a not in attrs]
        missing = [k for k, g in scored if not g]
        if missing:
            w.warn(f"{len(missing)} comment(s) got no score; their cells are empty, never zero")
        fields = ["comment_row"] + [f"tox_{a}" for a in attrs]
        with open(args["output"], "w", newline="", encoding="utf-8") as fh:
            wr = csv.DictWriter(fh, fieldnames=fields, restval="")
            wr.writeheader()
            for k, g in scored:
                wr.writerow({"comment_row": k, **{f"tox_{a}": round(v, 5) for a, v in (g or {}).items()}})
        primitive_success({"output_path": args["output"], "semantic_type": "toxicity_scores",
                           "data_category": "tabular", "n_comments": len(scored), "n_unscored": len(missing),
                           "attributes": attrs, "classifier": about}, warnings=w)


if __name__ == "__main__":
    main()
