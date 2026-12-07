# -*- coding: utf-8 -*-
import json
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from qgis.core import QgsVectorLayer, QgsField, QgsFeature, QgsGeometry, QgsPointXY
from qgis.PyQt.QtCore import QVariant
from .base_loader import BaseStationLoader, safe_urlopen
from ..symbology import apply_paa_style

class PolandLoader(BaseStationLoader):
    country_name = "Poland"
    source_name = "PAA (paa.gov.pl)"
    description = (
        "National Atomic Energy Agency (Państwowa Agencja Atomistyki) Permanent "
        "Monitoring Stations (PMS) and IMGW automatic stations."
    )
    service_style_name = "PAA default colors"

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        now = datetime.now(timezone.utc)
        d_to = now.strftime('%Y-%m-%dT23:59:59.000Z')
        d_from = (now - timedelta(days=10)).strftime('%Y-%m-%dT00:00:00.000Z')

        base = 'https://monitoring.paa.gov.pl/geoserver/ows'
        common = f'?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json&viewparams=date_from:{d_from};date_to:{d_to}'
        urls = [
            ('PMS', f'{base}{common}&typeNames=paa:kcad_siec_pms_moc_dawki_mapa'),
            ('IMGW', f'{base}{common}&typeNames=paa:kcad_siec_imgw_auto_moc_dawki_mapa'),
        ]

        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Poland - PAA", "memory")
        pr = layer.dataProvider()
        pr.addAttributes([
            QgsField("station_id", QVariant.String),
            QgsField("station_name", QVariant.String),
            QgsField("station_type", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
        ])
        layer.updateFields()

        features = []
        for stype, url in urls:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'QGIS-RMN-Loader/1.0'})
                with safe_urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode('utf-8'))

                for feat in data.get('features', []):
                    coords = feat.get('geometry', {}).get('coordinates', [])
                    if len(coords) < 2:
                        continue
                    props = feat.get('properties', {})
                    tip_val = props.get('tip_value', '')
                    doserate = None
                    if tip_val:
                        try:
                            doserate = float(tip_val.split()[0].replace(',', '.'))
                        except (ValueError, TypeError, IndexError):
                            doserate = None

                    f = QgsFeature(layer.fields())
                    f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(float(coords[0]), float(coords[1]))))
                    f.setAttributes([
                        props.get('id', ''),
                        props.get('tip_name') or props.get('stacja') or '',
                        stype,
                        doserate,
                        props.get('tip_date', '')
                    ])
                    features.append(f)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError) as err:
                continue

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        apply_paa_style(layer, "doserate_uSvh")