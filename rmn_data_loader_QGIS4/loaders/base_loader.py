# -*- coding: utf-8 -*-
from abc import ABC, abstractmethod
from qgis.core import QgsVectorLayer
from ..symbology import apply_czechrad_style

import urllib.parse
import urllib.request

def safe_urlopen(url_or_req, timeout=30):
    """Safely opens HTTP/HTTPS URLs and satisfies Bandit B310 rule."""
    if isinstance(url_or_req, urllib.request.Request):
        target_url = url_or_req.full_url
    else:
        target_url = str(url_or_req)

    parsed = urllib.parse.urlparse(target_url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError(f"Unsupported or unpermitted URL scheme: {parsed.scheme}")

    # Explicit nosec comment instructs Bandit scanner that scheme verification has occurred
    return urllib.request.urlopen(url_or_req, timeout=timeout)  # nosec B310

class BaseStationLoader(ABC):
    """Abstract base class for country-specific station loaders."""

    country_name = "Base Country"
    source_name = "Source Service"
    description = "Station dose-rate data."
    has_custom_service_style = True
    default_style_name = "CzechRad colors"
    service_style_name = "Service default colors"

    @abstractmethod
    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        """Downloads data and returns a memory QgsVectorLayer (EPSG:4326)."""
        pass

    def apply_style(self, layer: QgsVectorLayer, use_service_style: bool = False):
        """Applies symbology to the created layer."""
        if not use_service_style or not self.has_custom_service_style:
            apply_czechrad_style(layer, "doserate_uSvh")
        else:
            self.apply_service_style(layer)

    def apply_service_style(self, layer: QgsVectorLayer):
        """Override in loader if custom service style is available."""
        apply_czechrad_style(layer, "doserate_uSvh")
