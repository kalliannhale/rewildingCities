"""
tests/test_plot_checker.py ~ the plot checker's targets

nothing here reaches a network. the server is a dict of URLs, and the fetch
hands back what the dict holds as (status, seconds, body), the way the real
fetch does. ~
"""

from __future__ import annotations

import json

from canopy.api import plot_checker as checker

HOST = "http://plots.example.invalid"
PLOT = "demo"


# ── the server, by URL ───────────────────────────────────────────────────
def server(answers):
    """a fetch for a server holding one plot: /plots lists it, and each route in
    answers gives that status. any other URL is a mistake in the test."""
    pages = {f"{HOST}/plots": (200, json.dumps({"plots": [{"plot": PLOT}]}).encode())}
    for route, status in answers.items():
        pages[f"{HOST}/plots/{PLOT}/{route}"] = (status, b"")

    def fetch(url):
        status, body = pages[url]
        return status, 0.0, body
    return fetch


# ── one answer, two targets ──────────────────────────────────────────────
def test_a_missing_receipts_page_is_known_locally_and_a_failure_when_deployed(monkeypatch):
    # the routes are pinned here so a change to PLOT_ROUTES can't move this test
    monkeypatch.setattr(checker, "PLOT_ROUTES", ("receipts",))
    fetch = server({"receipts": 404})

    [local] = checker.check_all(HOST, fetch=fetch)
    [deployed] = checker.check_all(HOST, target="deployed", fetch=fetch)

    assert local["status"] == deployed["status"] == 404
    assert local["result"] == "known"
    assert deployed["result"] == "fail" and deployed["note"] == "HTTP 404"
