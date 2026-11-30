"""
canopy/api/public_routes.py

the routes the deployed API serves. every one is a GET, and none reads the
working garden on disk, which has not passed the exposure gate. the canonical
routes, reading gate-allowed objects at pinned versions, land here. ~
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["read"])
def public_health() -> dict:
    """is the service up? says nothing about the machine it runs on."""
    return {"ok": True}
