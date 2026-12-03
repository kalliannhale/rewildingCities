"""
canopy/providers/__init__.py

Data acquisition providers. Each knows one protocol.
The registry dispatches to the right provider based on source config.
"""

from .base import (
    Provider,
    ProviderRegistry,
    AcquisitionResult,
    DiscoveryResult,
    LocalProvider,
    URLProvider,
    ManualProvider,
)
from .socrata import SocrataProvider
from .arcgis import ArcGISProvider
from .stac import STACProvider
from .s3 import S3Provider
from .earthengine import EarthEngineProvider
from .census_acs import CensusACSProvider
from .maine_legislature import MaineLegislatureProvider
from .youtube import YouTubeCommentsProvider, YouTubeVideoFactsProvider
from .youtube_search import YouTubeSearchProvider


def create_default_registry() -> ProviderRegistry:
    """Create a registry with all built-in providers."""
    registry = ProviderRegistry()
    registry.register(LocalProvider())
    registry.register(URLProvider())
    registry.register(ManualProvider())
    registry.register(SocrataProvider())
    registry.register(ArcGISProvider())
    registry.register(STACProvider())
    registry.register(S3Provider())
    registry.register(EarthEngineProvider())
    registry.register(CensusACSProvider())
    registry.register(MaineLegislatureProvider())
    registry.register(YouTubeCommentsProvider())
    registry.register(YouTubeVideoFactsProvider())
    registry.register(YouTubeSearchProvider())
    return registry


__all__ = [
    "Provider",
    "ProviderRegistry",
    "AcquisitionResult",
    "DiscoveryResult",
    "LocalProvider",
    "URLProvider",
    "ManualProvider",
    "SocrataProvider",
    "ArcGISProvider",
    "STACProvider",
    "S3Provider",
    "EarthEngineProvider",
    "CensusACSProvider",
    "MaineLegislatureProvider",
    "YouTubeCommentsProvider",
    "YouTubeVideoFactsProvider",
    "YouTubeSearchProvider",
    "create_default_registry",
]
