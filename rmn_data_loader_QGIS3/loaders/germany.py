# -*- coding: utf-8 -*-
"""
Germany Radiation Station Loader
Loads current public 1-hour gamma dose-rate measurements from the German
ODL Monitoring Network (ODL-Messnetz) operated by the Federal Office
for Radiation Protection (BfS - Bundesamt für Strahlenschutz).
Data are fetched via OGC WFS in GeoJSON format.
"""

import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

from qgis.core import (
    QgsVectorLayer,
    QgsField,
    QgsFeature,
    QgsGeometry,
    QgsPointXY,
    QgsCoordinateReferenceSystem,
    QgsProcessingException
)
from qgis.PyQt.QtCore import QVariant

from .base_loader import BaseStationLoader
from ..symbology import apply_czechrad_style, apply_bfs_style


class GermanyLoader(BaseStationLoader):
    country_name = "Germany"
    source_name = "ODL-Info, BfS (bfs.de)"
    description = (
        "German national automatic radiation early warning network (ODL-Messnetz) "
        "measuring gamma dose rate (1-hour mean values) at ~1,700 stations, operated by BfS."
    )
    has_custom_service_style = True  # Povolí checkbox v GUI
    service_style_name = "BfS default colors"

    # Base WFS URL for BfS Open Data OGC interface
    BASE_URL = "https://www.imis.bfs.de/ogc/opendata/ows"
    LAYER_NAME = "opendata:odlinfo_odl_1h_latest"

    def _build_wfs_url(self) -> str:
        """
        Builds a robust WFS 2.0.0 GetFeature query requesting GeoJSON output in EPSG:4326.
        """
        params = {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": self.LAYER_NAME,
            "outputFormat": "application/json",
            "srsName": "EPSG:4326"
        }
        return f"{self.BASE_URL}?{urllib.parse.urlencode(params)}"

    def _fetch_geojson(self) -> dict:
        """
        Downloads data from the WFS endpoint with fallback to WFS 1.1.0 if WFS 2.0.0 fails.
        """
        primary_url = self._build_wfs_url()
        fallback_params = {
            "service": "WFS",
            "version": "1.1.0",
            "request": "GetFeature",
            "typeName": self.LAYER_NAME,
            "outputFormat": "application/json",
            "srsName": "EPSG:4326"
        }
        fallback_url = f"{self.BASE_URL}?{urllib.parse.urlencode(fallback_params)}"

        headers = {
            "User-Agent": "Mozilla/5.0 (QGIS-RMN-Loader; GermanyLoader/1.0)",
            "Accept": "application/json, text/plain, */*"
        }

        for url in [primary_url, fallback_url]:
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=45) as resp:
                    raw_data = resp.read().decode("utf-8")
                    data = json.loads(raw_data)
                    if "features" in data:
                        return data
            except Exception:
                continue

        raise QgsProcessingException(
            f"Failed to retrieve valid GeoJSON from BfS ODL service.\nTried URL:\n{primary_url}"
        )

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        """
        Fetches live measurement points from BfS ODL-Info and constructs a QgsVectorLayer.
        """
        geojson = self._fetch_geojson()
        features_in = geojson.get("features", [])

        if not features_in:
            raise QgsProcessingException("BfS ODL service returned 0 features.")

        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Germany - BfS ODL (1h latest)", "memory")
        pr = layer.dataProvider()

        pr.addAttributes([
            QgsField("station_id", QVariant.String),
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
            QgsField("status", QVariant.String),
            QgsField("site_status", QVariant.String),
            QgsField("network", QVariant.String),
        ])
        layer.updateFields()

        out_features = []
        for feat in features_in:
            props = feat.get("properties", {})
            geom = feat.get("geometry", {})
            coords = geom.get("coordinates", [])

            if len(coords) < 2 or coords[0] is None or coords[1] is None:
                continue

            lon = float(coords[0])
            lat = float(coords[1])

            val_raw = props.get("value")
            doserate_uSvh = None
            if val_raw is not None:
                try:
                    doserate_uSvh = round(float(val_raw), 4)
                except (ValueError, TypeError):
                    doserate_uSvh = None

            raw_dt = props.get("end_measure") or props.get("start_measure") or ""
            dt_iso = ""
            if raw_dt:
                dt_iso = str(raw_dt).replace("+00:00", "Z")
                if not dt_iso.endswith("Z") and "T" in dt_iso:
                    dt_iso = f"{dt_iso}Z"

            station_id = str(props.get("kenn") or props.get("id") or feat.get("id", ""))
            station_name = str(props.get("name") or station_id)
            status = str(props.get("status") or "")
            site_status = str(props.get("site_status") or "")

            qgs_feat = QgsFeature(layer.fields())
            qgs_feat.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(lon, lat)))
            qgs_feat.setAttributes([
                station_id,
                station_name,
                doserate_uSvh,
                dt_iso,
                status,
                site_status,
                "ODL-Info (BfS)"
            ])
            out_features.append(qgs_feat)

        pr.addFeatures(out_features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        """Applies official German BfS 8-class symbology."""
        apply_bfs_style(layer, "doserate_uSvh")