"""
roots/_shared/stats_primitive.py
Kalli A. Hale | November 2026 | rewildingCities

The one way a statistics primitive reads its grids and writes its rows, so
the primitives built on roots/_shared/agreement.py differ only in which
metrics they ask for (D-416). Each primitive's own file names its metrics,
its contract and why it exists.
"""
try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                              primitive_success, primitive_failure, primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, WarningsCollector,
                       primitive_success, primitive_failure, primitive_error_handling)

from roots._shared import agreement as ag  # noqa: E402


def common_params(p):
    groups = get_param(p, "groups", ["register"]) or []
    if isinstance(groups, str):
        groups = [g.strip() for g in groups.split(",") if g.strip()]
    return {"groups": tuple(groups), "n_boot": int(get_param(p, "bootstrap", 1000)),
            "seed": int(get_param(p, "seed", 7)), "min_pos": int(get_param(p, "min_positives", 5)),
            "cluster": get_param(p, "cluster", "auto")}


def read_pair(args):
    pred = ag.read_grid(get_input(args["inputs"], "predicted"))
    ref = ag.read_grid(get_input(args["inputs"], "reference"))
    if not pred or not ref:
        primitive_failure("Empty input", "a grid holds no rows")
    return pred, ref


def run_metrics(name, metrics, intervals):
    """main() for a primitive that scores a predicted grid against a
    reference with a fixed set of metrics. ~"""
    w = WarningsCollector(name)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        c = common_params(args["params"])
        pred, ref = read_pair(args)
        rows = ag.evaluate(pred, ref, metrics=metrics, groups=c["groups"],
                           n_boot=c["n_boot"] if intervals else 0, seed=c["seed"], min_pos=c["min_pos"],
                           cluster=c["cluster"], columns=args["params"].get("columns"), intervals=intervals)
        finish(args, rows, w, metrics)


def finish(args, rows, w, metrics):
    ag.write_rows(args["output"], rows)
    shown = [r for r in rows if r["group"] == "all" and r.get("ref_pos", "") != ""]
    primitive_success({"output_path": args["output"], "semantic_type": "agreement_scores",
                       "data_category": "tabular", "metrics": list(metrics), "n_rows": len(rows),
                       "n_indicators": len({r["indicator"] for r in rows if r["indicator"] != "(reading)"}),
                       "n_testable": len({r["indicator"] for r in shown if r.get("testable") == 1})},
                      warnings=w)


def require_metric(metric):
    if metric not in ag.BINARY_METRICS + ag.COUNT_METRICS:
        primitive_failure("Unknown metric", f"metric must be one of "
                          f"{', '.join(ag.BINARY_METRICS + ag.COUNT_METRICS)}; got {metric!r}")
    return metric


__all__ = ["parse_primitive_args", "get_input", "get_param", "WarningsCollector", "primitive_success",
           "primitive_failure", "primitive_error_handling", "common_params", "read_pair", "run_metrics",
           "finish", "require_metric"]
