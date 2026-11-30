"""
canopy/api/production.py

the deployed app: `uvicorn canopy.api.production:app`. the garden routes are
not mounted, so no POST exists and nothing reads the working garden. ~
"""

from .app import create_app

app = create_app(include_local_routes=False)
