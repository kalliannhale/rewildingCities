"""
canopy/api/app.py

one place builds both apps, so they cannot drift apart.

  canopy.api:app             the local app: every garden route, read and act
                             (canopy/api/local_routes.py), for the laptop and
                             the demo, bound to localhost
  canopy.api.production:app  the deployed app: the public routes only
                             (canopy/api/public_routes.py), every one a GET

the local app does not mount the public routes yet: both answer /health, and
the local one says where the garden is. ~
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import local_routes, public_routes


def create_app(include_local_routes: bool) -> FastAPI:
    app = FastAPI(
        title="rewildingCities",
        version="0.1.0",
        description=(
            "A pedagogical geospatial analysis platform. Read what a plot can ask, "
            "see what it would take to ask more, compose an experiment, run it."
        ),
    )

    # the demo page is served from a different origin (file:// or :8080), so the
    # read face needs CORS. read-only ~ nothing a browser sends here writes.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])

    app.include_router(local_routes.router if include_local_routes else public_routes.router)
    return app


app = create_app(include_local_routes=True)
