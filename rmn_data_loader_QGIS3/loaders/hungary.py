# -*- coding: utf-8 -*-
"""
Hungary Radiation Station Loader
Loads current public ambient gamma dose-rate data from the Hungarian National Directorate
General for Disaster Management (Országos Katasztrófavédelmi Főigazgatóság - OKF / BM OKF).
Data feed: /application/uploads/cache/hattersugarzas/RAD.json
"""

import json
import urllib.request
from datetime import datetime, timezone

from qgis.core import (
    QgsVectorLayer,
    QgsField,
    QgsFeature,
    QgsGeometry,
    QgsPointXY,
    QgsProcessingException
)
from qgis.PyQt.QtCore import QVariant

from .base_loader import BaseStationLoader
from ..symbology import apply_czechrad_style


class HungaryLoader(BaseStationLoader):
    country_name = "Hungary"
    source_name = "Katasztrófavédelem (katasztrofavedelem.hu)"
    description = (
        "National Early Warning and Radiation Monitoring Network (Katasztrófavédelem / BM OKF) "
        "measuring ambient gamma background radiation at ~160 stations across Hungary."
    )
    has_custom_service_style = False  # Service style not required, uses CzechRad

    DATA_URL = "https://www.katasztrofavedelem.hu/application/uploads/cache/hattersugarzas/RAD.json"

    def _fetch_json(self) -> dict:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Referer": "https://www.katasztrofavedelem.hu/modules/hattersugarzas/terkep"
        }
        req = urllib.request.Request(self.DATA_URL, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw_data = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw_data)
        except Exception as e:
            raise QgsProcessingException(f"Failed to fetch RAD.json from Katasztrófavédelem: {e}")

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        json_data = self._fetch_json()
        items = json_data.get("data", [])

        if not items:
            raise QgsProcessingException("Katasztrófavédelem returned 0 station records.")

        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Hungary - Katasztrófavédelem (OKF)", "memory")
        pr = layer.dataProvider()

        pr.addAttributes([
            QgsField("station_code", QVariant.String),
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("value_nSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
            QgsField("county", QVariant.String),
            QgsField("operator", QVariant.String),
            QgsField("active", QVariant.String),
            QgsField("country", QVariant.String),
        ])
        layer.updateFields()

        features = []
        for item in items:
            if not isinstance(item, dict):
                continue

            raw_lat = item.get("lat")
            raw_lon = item.get("long") or item.get("lon") or item.get("lng")

            if not raw_lat or not raw_lon:
                continue

            try:
                # Handle comma decimal separator in Hungarian coordinates (e.g. "47,9241")
                lat = float(str(raw_lat).replace(",", ".").strip())
                lon = float(str(raw_lon).replace(",", ".").strip())
            except (ValueError, TypeError):
                continue

            # Radiation measurement in nSv/h (e.g. "109.82")
            val_raw = item.get("lastMeasurement") or item.get("value")
            value_nSvh = None
            doserate_uSvh = None

            if val_raw is not None and str(val_raw).strip() != "":
                try:
                    value_nSvh = float(str(val_raw).replace(",", ".").strip())
                    # Convert nSv/h to µSv/h
                    doserate_uSvh = round(value_nSvh / 1000.0, 4)
                except (ValueError, TypeError):
                    pass

            # Timestamp: "2026-12-04 15:20:01" -> "2026-12-04T15:20:01Z"
            raw_time = item.get("lastMeasurementTime", "")
            dt_iso = ""
            if raw_time:
                clean_time = str(raw_time).strip()
                try:
                    dt = datetime.strptime(clean_time, "%Y-%m-%d %H:%M:%S")
                    dt_iso = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
                except ValueError:
                    dt_iso = clean_time.replace(" ", "T")

            station_code = str(item.get("name") or item.get("id") or "")
            location_name = str(item.get("location") or station_code)
            county = str(item.get("countyCode") or "")
            operator = str(item.get("operator") or "BM OKF")
            active = str(item.get("active") or "")

            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(lon, lat)))
            f.setAttributes([
                station_code,
                location_name,
                doserate_uSvh,
                value_nSvh,
                dt_iso,
                county,
                operator,
                active,
                "HU"
            ])
            features.append(f)

        if not features:
            raise QgsProcessingException("No valid station points could be constructed from Hungarian data.")

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        """Applies unified CzechRad symbology scale (Triangles, µSv/h)."""
        apply_czechrad_style(layer, "doserate_uSvh")