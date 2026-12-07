# -*- coding: utf-8 -*-
"""
Austria Radiation Station Loader
Loads current public dose-rate measurements from the Austrian Early Warning System
(Strahlenfrühwarnsystem - mb.strahlenschutz.gv.at / BMLUK).
Pairs table data parsed from web HTML with offline station coordinates from CSV.
"""

import os
import csv
import re
import urllib.request
import urllib.parse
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

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


class AustriaLoader(BaseStationLoader):
    country_name = "Austria"
    source_name = "BMLUK (mb.strahlenschutz.gv.at)"
    description = (
        "Austrian early warning system for radiation protection "
        "(Strahlenfrühwarnsystem) operated by the Federal Ministry (BMLUK)."
    )
    has_custom_service_style = False  # Uses unified CzechRad colors by default

    URL = "https://mb.strahlenschutz.gv.at/"

    def _get_csv_path(self) -> str:
        """
        Locates AT_online_stations_positions.csv in either the plugin resources/
        directory or directly in loaders/.
        """
        current_dir = os.path.dirname(os.path.abspath(__file__))
        plugin_root = os.path.abspath(os.path.join(current_dir, ".."))

        candidate_paths = [
            os.path.join(plugin_root, "resources", "AT_online_stations_positions.csv"),
            os.path.join(current_dir, "AT_online_stations_positions.csv"),
            os.path.join(plugin_root, "AT_online_stations_positions.csv")
        ]

        for path in candidate_paths:
            if os.path.isfile(path):
                return path

        return candidate_paths[0]

    def _load_stations_metadata(self) -> dict:
        """
        Reads station locations and identifiers from AT_online_stations_positions.csv.
        Returns a dict keyed by station_code:
        { 'AT0012': {'name': '...', 'lon': 13.039, 'lat': 48.2538, 'country': 'AT'} }
        """
        csv_path = self._get_csv_path()
        if not os.path.isfile(csv_path):
            raise QgsProcessingException(
                f"Station coordinate file not found: {csv_path}. "
                "Please place 'AT_online_stations_positions.csv' into the plugin 'resources/' folder."
            )

        stations = {}
        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = row.get("station_code", "").strip()
                if not code:
                    continue
                try:
                    lon = float(row.get("longitude", 0.0))
                    lat = float(row.get("latitude", 0.0))
                    stations[code] = {
                        "name": row.get("station_name", "").strip(),
                        "lon": lon,
                        "lat": lat,
                        "country": row.get("country", "AT").strip()
                    }
                except (ValueError, TypeError):
                    continue

        return stations

    def _parse_timestamp(self, text: str) -> str:
        """
        Parses German date format e.g. 'Stand: 04.12.2026 10:00 UTC' or '04.12.2026 10:00'
        and converts it into standard ISO 8601 UTC format '2026-12-04T10:00:00Z'.
        """
        match = re.search(r"(\d{2})\.(\d{2})\.(\d{4})\s+(\d{2}):(\d{2})", text)
        if match:
            day, month, year, hour, minute = match.groups()
            try:
                dt = datetime(int(year), int(month), int(day), int(hour), int(minute), tzinfo=timezone.utc)
                return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                pass
        return ""

    def _fetch_html_table(self, html_content: str) -> tuple:
        """
        Extracts current measurements and global/local timestamp from web page HTML.
        Supports BeautifulSoup with regex fallback for table rows.
        Returns: (measurements_dict, timestamp_iso)
        """
        measurements = {}
        page_datetime_iso = self._parse_timestamp(html_content)

        if HAS_BS4:
            soup = BeautifulSoup(html_content, "html.parser")

            # Look for specific timestamp header container if present
            header_text = soup.find(string=re.compile(r"Stand:", re.IGNORECASE))
            if header_text:
                ts = self._parse_timestamp(str(header_text))
                if ts:
                    page_datetime_iso = ts

            # Parse all table rows with station measurements
            for row in soup.find_all("tr"):
                cols = row.find_all(["td", "th"])
                if len(cols) >= 3:
                    c0 = cols[0].get_text(strip=True)
                    c1 = cols[1].get_text(strip=True)
                    c2 = cols[2].get_text(strip=True)

                    code_match = re.search(r"\b(AT\d{4})\b", c0) or re.search(r"\b(AT\d{4})\b", c1)
                    if code_match:
                        code = code_match.group(1)
                        val_match = re.search(r"(\d+(?:[.,]\d+)?)", c2)
                        if val_match:
                            try:
                                val_nSvh = float(val_match.group(1).replace(",", "."))
                                measurements[code] = {
                                    "value_nSvh": val_nSvh,
                                    "datetime": page_datetime_iso
                                }
                            except ValueError:
                                pass
        else:
            # Fallback regex handling both <td> and <th> cells when bs4 is missing
            row_pattern = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
            cell_pattern = re.compile(r"<(?:td|th)[^>]*>(.*?)</(?:td|th)>", re.DOTALL | re.IGNORECASE)
            tag_cleaner = re.compile(r"<[^>]+>")

            for row_match in row_pattern.finditer(html_content):
                row_html = row_match.group(1)
                cells = [tag_cleaner.sub("", c).strip() for c in cell_pattern.findall(row_html)]
                if len(cells) >= 3:
                    c0, c1, c2 = cells[0], cells[1], cells[2]
                    code_match = re.search(r"\b(AT\d{4})\b", c0) or re.search(r"\b(AT\d{4})\b", c1)
                    if code_match:
                        code = code_match.group(1)
                        val_match = re.search(r"(\d+(?:[.,]\d+)?)", c2)
                        if val_match:
                            try:
                                val_nSvh = float(val_match.group(1).replace(",", "."))
                                measurements[code] = {
                                    "value_nSvh": val_nSvh,
                                    "datetime": page_datetime_iso
                                }
                            except ValueError:
                                pass

        return measurements, page_datetime_iso

    def fetch_layer(self, feedback=None) -> QgsVectorLayer:
        """
        Fetches web page from mb.strahlenschutz.gv.at, parses readings,
        joins them with AT_online_stations_positions.csv, and builds a QGIS memory layer.
        """
        # 1. Load stationary coordinate cache
        station_positions = self._load_stations_metadata()

        # 2. Download HTML from mb.strahlenschutz.gv.at
        headers = {
            "User-Agent": "Mozilla/5.0 (QGIS-RMN-Loader; AustriaLoader/1.0)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7"
        }
        req = urllib.request.Request(self.URL, headers=headers)
        try:
            parsed_url = urllib.parse.urlparse(req.full_url if isinstance(req, urllib.request.Request) else req)
            if parsed_url.scheme.lower() not in ("http", "https"):
                raise ValueError(f"Forbidden URL scheme: {parsed_url.scheme}")
            with urllib.request.urlopen(req, timeout=30) as resp:  # nosec B310
                html_content = resp.read().decode("utf-8", errors="replace")
        except Exception as e:
            raise QgsProcessingException(f"Failed to fetch data from {self.URL}: {e}")

        # 3. Parse measurements table
        measurements, global_dt = self._fetch_html_table(html_content)

        # 4. Construct QGIS vector layer in EPSG:4326
        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Austria - BMLUK (Strahlenfrühwarnsystem)", "memory")
        pr = layer.dataProvider()

        pr.addAttributes([
            QgsField("station_id", QVariant.String),
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("value_nSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
            QgsField("country", QVariant.String),
        ])
        layer.updateFields()

        # 5. Populate features using offline coordinates and online readings
        features = []
        for code, pos in station_positions.items():
            reading = measurements.get(code)

            val_nSvh = None
            doserate_uSvh = None
            dt_iso = global_dt

            if reading:
                val_nSvh = reading.get("value_nSvh")
                if val_nSvh is not None:
                    # Conversion from nSv/h to µSv/h
                    doserate_uSvh = round(val_nSvh / 1000.0, 4)
                if reading.get("datetime"):
                    dt_iso = reading.get("datetime")

            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(pos["lon"], pos["lat"])))
            f.setAttributes([
                code,
                pos["name"],
                doserate_uSvh,
                val_nSvh,
                dt_iso,
                pos["country"]
            ])
            features.append(f)

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        """Austria loader uses the unified CzechRad symbology scale."""
        apply_czechrad_style(layer, "doserate_uSvh")
