"""
tests/test_api_route_surface.py ~ what each app mounts

no network, data or R:

  ~ the production app serves GET routes only, and none of the garden's
  ~ none of the garden routes appears in its route table or its /docs
  ~ its /health says nothing about the machine it runs on
  ~ a POST to it is never routed
  ~ the local app keeps every garden route, read and act, as before ~
"""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from canopy.api import app as local_app
from canopy.api.production import app as production_app

GARDEN_ROUTES = {
    ("GET", "/health"),
    ("GET", "/plots"),
    ("GET", "/plots/{plot}/reading"),
    ("GET", "/plots/{plot}/holdings"),
    ("GET", "/plots/{plot}/curiosities"),
    ("GET", "/curiosities"),
    ("GET", "/methods"),
    ("GET", "/plots/{plot}/acquire"),
    ("GET", "/plots/{plot}/receipts"),
    ("GET", "/plots/{plot}/trace"),
    ("POST", "/plots/{plot}/experiments"),
    ("POST", "/plots/{plot}/runs"),
    ("GET", "/plots/{plot}/runs/{run_id}"),
    ("GET", "/indicators"),
    ("GET", "/indicators/{indicator_id}"),
    ("GET", "/plots/{plot}/indicators"),
    ("GET", "/plots/{plot}/indicators/{indicator_id}"),
}

PUBLIC_ROUTES = {("GET", "/health")}

WRITING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def mounted_routes(app_or_router) -> set[tuple[str, str]]:
    found = set()
    for route in app_or_router.routes:
        # FastAPI 0.162 keeps an included router whole, wrapped, not copied into routes.
        included_router = getattr(route, "original_router", None)
        if included_router is not None:
            found |= mounted_routes(included_router)
        elif isinstance(route, APIRoute):
            found |= {(method, route.path) for method in route.methods}
    return found


def documented_routes(app) -> set[tuple[str, str]]:
    schema = TestClient(app).get("/openapi.json").json()
    return {(method.upper(), path)
            for path, operations in schema["paths"].items()
            for method in operations}


def test_production_mounts_the_public_routes_only():
    assert mounted_routes(production_app) == PUBLIC_ROUTES


def test_production_documents_the_public_routes_only():
    assert documented_routes(production_app) == PUBLIC_ROUTES


def test_production_has_no_route_that_writes():
    assert not {method for method, _path in mounted_routes(production_app)} & WRITING_METHODS


def test_no_garden_route_but_health_reaches_production():
    garden_only = GARDEN_ROUTES - PUBLIC_ROUTES
    assert not mounted_routes(production_app) & garden_only
    assert not documented_routes(production_app) & garden_only


def test_production_health_says_nothing_about_the_machine():
    response = TestClient(production_app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"ok": True}


@pytest.mark.parametrize("path", ["/plots/nyc/runs?experiment=x",
                                  "/plots/nyc/experiments?curiosity=x&method=y"])
def test_a_post_to_production_is_never_routed(path):
    assert TestClient(production_app).post(path).status_code in (404, 405)


def test_the_local_app_keeps_every_garden_route():
    assert mounted_routes(local_app) == GARDEN_ROUTES
    assert documented_routes(local_app) == GARDEN_ROUTES


def test_the_local_health_still_says_where_the_garden_is():
    body = TestClient(local_app).get("/health").json()
    assert body["ok"] is True
    assert set(body) == {"ok", "root", "plots"}
