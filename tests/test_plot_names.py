"""
tests/test_plot_names.py

plot names are names, never paths; the read routes refuse them before reading.
"""

import asyncio
import json
from urllib.parse import unquote

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute

from canopy.api import indicators
from canopy.api.app import app
from canopy.api.plot_names import validate_plot_name


@pytest.mark.parametrize("name", ["maine", "nyc", "megan_2022", "a-1", "1_plot"])
def test_valid_plot_names_pass(name):
    validate_plot_name(name)


@pytest.mark.parametrize("bad", [
    "Maine", ".hidden", "maine.yml", "../maine", "", "a/b", "a%2Fb",
])
def test_a_plot_name_is_never_a_path(bad):
    with pytest.raises(HTTPException) as e:
        validate_plot_name(bad)
    assert e.value.status_code == 422


READ_ROUTES = sorted({
    route.path for route in [*app.routes, *indicators.router.routes]
    if isinstance(route, APIRoute) and "GET" in route.methods
    and "read" in route.tags and "{plot}" in route.path
})


async def get(raw_path):
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": "GET", "scheme": "http", "path": unquote(raw_path),
        "raw_path": raw_path.encode("ascii"),
        "query_string": b"method=unused&unit_authority=unused",
        "headers": [], "server": ("test", 80), "client": ("test", 1),
        "root_path": "",
    }
    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, json.loads(body)


@pytest.fixture
def refuse_reads(monkeypatch):
    from importlib import import_module
    api = import_module("canopy.api.app")

    def unexpected_read(*args, **kwargs):
        pytest.fail("a malformed plot name reached a read")

    monkeypatch.setattr(api, "_reading", unexpected_read)
    monkeypatch.setattr(api, "open_plot", unexpected_read)
    monkeypatch.setattr(api, "project_root", unexpected_read)
    monkeypatch.setattr(indicators.ip, "load_registry", unexpected_read)
    monkeypatch.setattr(indicators.ip, "preview", unexpected_read)


def test_plot_read_routes_are_discovered():
    assert READ_ROUTES


@pytest.mark.parametrize("route", READ_ROUTES)
def test_every_plot_read_route_refuses_a_bad_name(refuse_reads, route):
    path = (route.replace("{plot}", "Maine")
            .replace("{run_id}", "unused")
            .replace("{indicator_id}", "unused"))
    status, body = asyncio.run(get(path))
    assert status == 422
    assert "not a plot name" in body["detail"]


def test_an_encoded_slash_is_refused(refuse_reads):
    status, _body = asyncio.run(get("/plots/maine%2Fother/reading"))
    assert status == 404
