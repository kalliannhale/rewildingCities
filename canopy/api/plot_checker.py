"""
canopy/api/plot_checker.py

the plot checker's work: ask the API which plots exist, then check every read
route of every plot and say what came back. the plot list is asked for on every
call and never written down here, so a plot added to plots/ is checked the next
time without anyone editing this file.

one result per plot and route:

  {"plot": "maine", "route": "holdings", "status": 200, "seconds": 0.84,
   "result": "ok", "note": ""}

result is "ok" (200), "known" (an answer plot_checker_config.KNOWN_ANSWERS explains
for the target being checked, such as missing data on this machine) or "fail"
(anything else, including no answer at all, which is status 0). the "deployed"
target explains nothing, so there every answer but 200 is a failure.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from .plot_checker_config import DEFAULT_HOST, KNOWN_ANSWERS, PLOT_ROUTES, TIMEOUT_SECONDS


def fetch(url: str, timeout: float = TIMEOUT_SECONDS) -> tuple[int, float, bytes]:
    """one GET request: (status, seconds, body). no answer at all is status 0."""
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, time.perf_counter() - start, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, time.perf_counter() - start, b""
    except (urllib.error.URLError, OSError):
        return 0, time.perf_counter() - start, b""


def discover_plots(host: str = DEFAULT_HOST, fetch=fetch) -> list[str]:
    """every plot the server holds right now, as GET /plots lists them."""
    status, _, body = fetch(f"{host}/plots")
    if status != 200:
        raise RuntimeError(f"could not list plots from {host}/plots (status {status})")
    return [p["plot"] for p in json.loads(body)["plots"]]


def classify(route: str, status: int, known: dict) -> tuple[str, str]:
    """(result, note) for one answer. known is one target's KNOWN_ANSWERS."""
    if status == 200:
        return "ok", ""
    if (route, status) in known:
        return "known", known[(route, status)]
    if status == 0:
        return "fail", "no answer from the server"
    return "fail", f"HTTP {status}"


def check_all(host: str = DEFAULT_HOST, target: str = "local", fetch=fetch) -> list[dict]:
    """check every route of every plot, judging answers by the known answers for
    target ("local" or "deployed"). if the plot list itself can't be read, that
    one failure is the whole result, so a caller still gets a list."""
    # looked up before the try below, which catches KeyError: a mistyped target
    # must not come back looking like a plot list that couldn't be read
    if target not in KNOWN_ANSWERS:
        raise ValueError(f"unknown target {target!r}; expected one of {sorted(KNOWN_ANSWERS)}")
    known = KNOWN_ANSWERS[target]

    try:
        plots = discover_plots(host, fetch=fetch)
    except (RuntimeError, ValueError, KeyError) as e:
        return [{"plot": "(all)", "route": "plots", "status": 0, "seconds": 0.0,
                 "result": "fail", "note": str(e)}]

    results = []
    for plot in plots:
        for route in PLOT_ROUTES:
            status, seconds, _ = fetch(f"{host}/plots/{plot}/{route}")
            result, note = classify(route, status, known)
            results.append({"plot": plot, "route": route, "status": status,
                            "seconds": round(seconds, 3), "result": result, "note": note})
    return results


def report(results: list[dict]) -> int:
    """print the results as a table and return how many failed."""
    print(f"{'plot':14} {'route':12} {'status':>6} {'seconds':>8}  {'result':6}  note")
    for r in results:
        print(f"{r['plot']:14} {r['route']:12} {r['status']:>6} {r['seconds']:>8.2f}"
              f"  {r['result']:6}  {r['note']}")
    counts = {k: sum(1 for r in results if r["result"] == k) for k in ("ok", "known", "fail")}
    print(f"\n{counts['ok']} ok, {counts['known']} known, {counts['fail']} fail")
    return counts["fail"]
