# -*- coding: utf-8 -*-
import json
import urllib.request
from qgis.core import (
    QgsVectorLayer, QgsField, QgsFeature, QgsGeometry, QgsPointXY,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject
)
from qgis.PyQt.QtCore import QVariant
from .base_loader import BaseStationLoader, safe_urlopen
from ..symbology import apply_svz3_style

class CzechiaLoader(BaseStationLoader):
    country_name = "Czechia"
    source_name = "MonRas, SÚJB (sujb.gov.cz)"
    description = (
        "National radiation early warning network (SVZ - Síť včasného zjištění) "
        "operated by the State Office for Nuclear Safety (SÚJB)."
    )
    service_style_name = "SVZ 3-color"

    URL = (
        "https://sujb.gov.cz/geoserver/ows?"
        "service=WFS&version=1.0.0&request=GetFeature"
        "&typeName=nuvia_wps:nuvia_svz"
        "&outputFormat=application/json"
        "&srsname=EPSG:3857"
        "&bbox=1104362.18,5774358.86,2664900.55,6900734.91,EPSG:3857"
    )

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        req = urllib.request.Request(self.URL, headers={"User-Agent": "QGIS-RMN-Loader/1.0"})
        with safe_urlopen(req, timeout=45) as resp:
            text = resp.read().decode("utf-8").strip()

        if text.startswith("loadFeatures."):
            text = text[text.find("(") + 1 : text.rfind(")")]

        data = json.loads(text)
        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Czechia - MonRas SVZ", "memory")
        pr = layer.dataProvider()

        pr.addAttributes([
            QgsField("id", QVariant.String),
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
            QgsField("subjekt", QVariant.String),
        ])
        layer.updateFields()

        xform = QgsCoordinateTransform(
            QgsCoordinateReferenceSystem("EPSG:3857"),
            QgsCoordinateReferenceSystem("EPSG:4326"),
            QgsProject.instance()
        )

        features = []
        for feat in data.get("features", []):
            props = feat.get("properties", {})
            if props.get("velicina") != "SVZ":
                continue
            coords = feat.get("geometry", {}).get("coordinates", [])
            if len(coords) < 2:
                continue

            pt = xform.transform(QgsPointXY(coords[0], coords[1]))
            val_raw = props.get("values1", "")
            hodnota, jednotka = None, None
            if val_raw:
                try:
                    v1 = json.loads(val_raw) if isinstance(val_raw, str) else val_raw
                    if isinstance(v1, list) and v1:
                        hodnota = v1[0].get("hodnota")
                        jednotka = v1[0].get("jednotka")
                except (json.JSONDecodeError, TypeError, KeyError, IndexError):
                    hodnota, jednotka = None, None

            pfde = None
            if hodnota is not None:
                try:
                    num_val = float(hodnota)
                    pfde = num_val / 1000.0 if jednotka == "nSv/h" else num_val
                except (ValueError, TypeError):
                    pfde = None

            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(pt))
            f.setAttributes([
                str(feat.get("id", "")),
                props.get("lokace", ""),
                pfde,
                props.get("datumZac", ""),
                props.get("subjekt", "")
            ])
            features.append(f)

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        apply_svz3_style(layer, "doserate_uSvh")