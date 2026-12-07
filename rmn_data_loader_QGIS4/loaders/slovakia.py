# -*- coding: utf-8 -*-
import json
import time
import urllib.request
import urllib.parse
from qgis.core import QgsVectorLayer, QgsField, QgsFeature, QgsGeometry, QgsPointXY
from qgis.PyQt.QtCore import QVariant
from .base_loader import BaseStationLoader, safe_urlopen
from ..symbology import apply_czechrad_style

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

class SlovakiaLoader(BaseStationLoader):
    country_name = "Slovakia"
    source_name = "SHMÚ (shmu.sk)"
    description = (
        "Radiation monitoring network operated by the Slovak "
        "Hydrometeorological Institute (Slovenský hydrometeorologický ústav)."
    )
    has_custom_service_style = False

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        headers = {'User-Agent': 'Mozilla/5.0 (QGIS-RMN-Loader)'}
        station_dates = {}

        if HAS_BS4:
            try:
                req = urllib.request.Request("https://www.shmu.sk/sk/?page=1&id=radioaktivita", headers=headers)
                with safe_urlopen(req, timeout=15) as r:
                    soup = BeautifulSoup(r.read().decode('utf-8'), 'html.parser')
                    for row in soup.find_all('tr'):
                        cols = row.find_all(['td', 'th'])
                        if len(cols) >= 2:
                            st = cols[0].get_text(strip=True)
                            dt = cols[1].get_text(strip=True)
                            if st and dt:
                                station_dates[st] = dt
            except (urllib.error.URLError, TimeoutError, OSError, ValueError):
                station_dates = {}

        epoch = int(time.time())
        url = f"https://www.shmu.sk/popups/meteo/radiacia_get_stations_geojson.php?ac={epoch}"
        req = urllib.request.Request(url, headers=headers)
        with safe_urlopen(req, timeout=25) as r:
            data = json.loads(r.read().decode('utf-8'))

        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Slovakia - SHMU", "memory")
        pr = layer.dataProvider()
        pr.addAttributes([
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("value_nSvh", QVariant.Int),
            QgsField("datetime", QVariant.String),
            QgsField("source", QVariant.String),
        ])
        layer.updateFields()

        features = []
        for feat in data.get('features', []):
            coords = feat.get('geometry', {}).get('coordinates', [])
            if len(coords) < 2:
                continue
            props = feat.get('properties', {})
            raw_v = props.get('value')
            doserate = None
            if raw_v is not None:
                try:
                    doserate = round(float(raw_v) / 1000.0, 4)
                except (ValueError, TypeError):
                    doserate = None

            name = props.get('name', '')

            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(coords[0], coords[1])))
            f.setAttributes([
                name,
                doserate,
                raw_v,
                station_dates.get(name, "N/A"),
                "SHMU.sk"
            ])
            features.append(f)

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        apply_czechrad_style(layer, "doserate_uSvh")