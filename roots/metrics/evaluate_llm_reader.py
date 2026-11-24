"""
roots/metrics/evaluate_llm_reader.py
Kalli A. Hale | November 2026 | rewildingCities

The full report on a reader against a reference (D-416): every indicator,
every group, every metric with its interval, and how the reading itself
went. It calls the same functions as the atomized primitives (cohen_kappa,
brennan_prediger_kappa, classification_metrics, count_agreement,
bootstrap_interval, soft_label_agreement), never runs them, and a test holds
that its numbers equal theirs.

What it refuses, or says:
  ~ a blind reference whose sheet no seal matches is refused (D-417): an
    edit after sealing changes the hash, and so does an unsealed sheet
  ~ a reference that is constructed, or partly drafted, is scored and said
    to be: the report says what it is scored against
  ~ an indicator under the minimum positives is untestable, never failed
  ~ unreadable answers and span flags are reported, as the (reading) rows

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"predicted": <judgment_grid>, "reference": <judgment_grid>,
            "holds": <blind_holds .yml> (needed for a blind reference)}
  output : agreement_scores (.csv), the long table
  params : {"groups": ["register"], "bootstrap": 1000, "seed": 7,
            "cluster": "auto", "min_positives": 5}
"""
from roots._shared import agreement as ag
from roots._shared.stats_primitive import (parse_primitive_args, get_input, WarningsCollector,
                                           primitive_failure, primitive_error_handling,
                                           common_params, read_pair, finish)
from soil._shared import blind_holds  # noqa: E402


def reference_kind(ref):
    first = ref[0]
    kind = first.get("meta_reader_kind", "")
    drafted = sum(1 for r in ref if r.get("meta_coding_status") == "drafted")
    blind = str(first.get("meta_reader_blind", "")).strip() in ("True", "true", "1", "yes")
    return kind, drafted, blind, first.get("meta_reader_sheet_hash", "")


if __name__ == "__main__":
    w = WarningsCollector("evaluate_llm_reader")
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        c = common_params(args["params"])
        pred, ref = read_pair(args)
        kind, drafted, blind, sheet_hash = reference_kind(ref)
        if blind:
            holds_path = get_input(args["inputs"], "holds", required=False)
            if not holds_path:
                primitive_failure("Blind reference unchecked", "a blind reference needs the holds file, to check its seal")
            if sheet_hash not in blind_holds.sealed_hashes(blind_holds.load(holds_path)):
                primitive_failure("Blind reference not sealed",
                                  f"the reference's sheet ({sheet_hash or 'no hash'}) matches no seal: seal it "
                                  f"with canopy.tools.discourse_holds before it is scored, and never edit it after")
        if kind in ("constructed", "mixed") or drafted:
            w.warn(f"the reference is {kind or 'unknown'}: {drafted} comment(s) are drafted, not yet the coder's own")
        metrics = ag.BINARY_METRICS + ag.COUNT_METRICS
        rows = ag.reading_rows(pred)
        rows += ag.evaluate(pred, ref, metrics=metrics, groups=c["groups"], n_boot=c["n_boot"], seed=c["seed"],
                            min_pos=c["min_pos"], cluster=c["cluster"], columns=args["params"].get("columns"))
        if any(k.startswith("p_") for k in pred[0]):
            rows += ag.soft_evaluate(pred, ref, groups=c["groups"], n_boot=c["n_boot"], seed=c["seed"],
                                     cluster=c["cluster"], min_pos=c["min_pos"])
        for r in rows:
            r.setdefault("note", "")
        rows.insert(0, {"indicator": "(reference)", "group": "all", "group_value": "all", "metric": "kind",
                        "value": kind or "unknown", "n": len(ref), "note": f"{drafted} drafted; blind: {blind}"})
        finish(args, rows, w, metrics)
