# -*- coding: utf-8 -*-
import os
import csv
import json
import re
import time
import urllib.request
from datetime import datetime, timezone

from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (
    QgsVectorLayer,
    QgsField,
    QgsFeature,
    QgsGeometry,
    QgsPointXY,
    QgsProcessingException
)

from .base_loader import BaseStationLoader
from ..symbology import apply_saveecobot_style, apply_czechrad_style


class UkraineLoader(BaseStationLoader):
    country_name = "Ukraine"
    source_name = "SaveDnipro / SaveEcoBot (saveecobot.com)"
    description = (
        "Radiation gamma-dose rate data aggregation across Ukraine from "
        "SaveEcoBot public sensors and institutional feeds."
    )
    has_custom_service_style = True
    service_style_name = "SaveEcoBot default colors"

    def _get_csv_path(self) -> str:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        plugin_root = os.path.abspath(os.path.join(current_dir, ".."))
        res_dir = os.path.join(plugin_root, "resources")
        os.makedirs(res_dir, exist_ok=True)
        return os.path.join(res_dir, "stations.csv")

    def _fetch_url_content(self, url: str) -> str:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'en-US,en;q=0.9',
            'Referer': 'https://www.saveecobot.com/maps',
            'X-Requested-With': 'XMLHttpRequest'
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as response:
            return response.read().decode('utf-8', errors='replace')

    def _parse_js_data(self, content: str):
        content_clean = content.strip()
        try:
            return json.loads(content_clean)
        except json.JSONDecodeError:
            pass

        match = re.search(r'=\s*(\[.*\]|\{.*\})\s*;?$', content_clean, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        array_match = re.search(r'\[.*\]', content_clean, re.DOTALL)
        if array_match:
            try:
                return json.loads(array_match.group(0))
            except json.JSONDecodeError:
                pass

        return None

    def _extract_items_list(self, raw_data):
        if isinstance(raw_data, list):
            return raw_data
        if isinstance(raw_data, dict):
            for key in ('devices', 'data', 'markers', 'items', 'payload', 'stations'):
                if key in raw_data:
                    val = raw_data[key]
                    if isinstance(val, list):
                        return val
                    elif isinstance(val, dict):
                        return list(val.values())
            dict_values = list(raw_data.values())
            if dict_values and isinstance(dict_values[0], dict):
                return dict_values
        return []

    def _extract_gamma_value(self, item):
        if not isinstance(item, dict):
            return None, None

        raw_gamma = item.get('gamma') or item.get('gamma_l') or item.get('gamma_usv_l') or item.get('gamma_ur_l') or item.get('g')
        raw_gamma_t = item.get('gamma_t') or item.get('gt') or item.get('t')

        if raw_gamma is None:
            for sub_key in ("p", "params", "metrics", "data", "values"):
                if sub_key in item and isinstance(item[sub_key], dict):
                    sub_dict = item[sub_key]
                    raw_gamma = sub_dict.get('gamma') or sub_dict.get('gamma_l') or sub_dict.get('gamma_usv_l') or sub_dict.get('g')
                    if raw_gamma_t is None:
                        raw_gamma_t = sub_dict.get('gamma_t') or sub_dict.get('gt') or sub_dict.get('t')
                    if raw_gamma is not None:
                        break

        return raw_gamma, raw_gamma_t

    def _get_coordinate(self, item, keys):
        for k in keys:
            if k in item and item[k] is not None:
                try:
                    return float(item[k])
                except (ValueError, TypeError):
                    pass
        return None

    def _fetch_single_station_metadata(self, station_id):
        url = f"https://www.saveecobot.com/maps/marker-popup-v2/en/device/{station_id}/gamma.json"
        try:
            content = self._fetch_url_content(url)
            data = json.loads(content)
            payload = data.get('payload', {}) if isinstance(data, dict) else {}
            device = payload.get('device', {}) if isinstance(payload.get('device'), dict) else {}
            location = payload.get('location', {}) if isinstance(payload.get('location'), dict) else {}
            platform = payload.get('platform', {}) if isinstance(payload.get('platform'), dict) else {}

            return {
                'station_name': device.get('display_name') or f"Station {station_id}",
                'description': str(device.get('description') or ''),
                'city_label': location.get('city_label') or '',
                'region_label': location.get('region_label') or '',
                'country_name': location.get('country_name') or device.get('country_name') or '',
                'datasource': platform.get('name') or '',
                'datasource_url': platform.get('url') or ''
            }
        except Exception:
            return {
                'station_name': f"Station {station_id}",
                'description': '',
                'city_label': '',
                'region_label': '',
                'country_name': '',
                'datasource': '',
                'datasource_url': ''
            }

    def _ensure_stations_csv(self, csv_path: str, items_list: list, force_refresh: bool = False, progress_fn=None):
        if os.path.exists(csv_path) and not force_refresh:
            if os.path.getsize(csv_path) > 50:
                return

        candidates = []
        for item in items_list:
            raw_gamma, _ = self._extract_gamma_value(item)
            if raw_gamma is not None:
                station_id = item.get("i") or item.get("id") or item.get("station_id")
                lat = self._get_coordinate(item, ("a", "lat", "latitude", "y"))
                lon = self._get_coordinate(item, ("n", "lng", "lon", "longitude", "x"))
                if station_id is not None and lat is not None and lon is not None:
                    candidates.append((int(station_id), lat, lon, item))

        total = len(candidates)
        full_stations = []

        for idx, (station_id, lat, lon, item) in enumerate(candidates, 1):
            if progress_fn:
                should_continue = progress_fn(idx, total, f"Fetching station {idx}/{total}: ID {station_id}")
                if should_continue is False:
                    break

            meta = self._fetch_single_station_metadata(station_id)
            time.sleep(0.10)  # Politeness delay against rate limiting
            full_stations.append({
                'station_ID': station_id,
                'latitude': lat,
                'longitude': lon,
                'station_name': str(meta['station_name']).strip(),
                'description': str(meta['description']).strip(),
                'city_label': str(meta['city_label']).strip(),
                'region_label': str(meta['region_label']).strip(),
                'country_name': str(meta['country_name']).strip(),
                'datasource': str(meta['datasource']).strip(),
                'datasource_url': str(meta['datasource_url']).strip()
            })
            # Keep Qt UI responsive
            QCoreApplication.processEvents()

        csv_headers = [
            'station_ID', 'latitude', 'longitude',
            'station_name', 'description', 'city_label',
            'region_label', 'country_name', 'datasource', 'datasource_url'
        ]

        with open(csv_path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=csv_headers)
            writer.writeheader()
            writer.writerows(full_stations)

    def _load_cached_stations(self, csv_path: str) -> dict:
        stations = {}
        if not os.path.exists(csv_path):
            return stations

        with open(csv_path, mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    st_id = int(row['station_ID'])
                    stations[st_id] = {
                        'latitude': float(row['latitude']),
                        'longitude': float(row['longitude']),
                        'station_name': row.get('station_name', ''),
                        'description': row.get('description', ''),
                        'city_label': row.get('city_label', ''),
                        'region_label': row.get('region_label', ''),
                        'country_name': row.get('country_name', ''),
                        'datasource': row.get('datasource', ''),
                        'datasource_url': row.get('datasource_url', '')
                    }
                except (ValueError, KeyError):
                    continue
        return stations

    def fetch_layer(self, feedback=None, force_refresh: bool = False, progress_fn=None) -> QgsVectorLayer:
        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        url = f"https://www.saveecobot.com/storage/maps_data.js?date={now_utc}"

        try:
            content = self._fetch_url_content(url)
            raw_live_data = self._parse_js_data(content)
            if raw_live_data is None:
                raise QgsProcessingException("Could not parse map data payload from SaveEcoBot.")
        except Exception as e:
            raise QgsProcessingException(f"Failed to download live data from SaveEcoBot: {e}")

        items_list = self._extract_items_list(raw_live_data)
        csv_path = self._get_csv_path()

        # Build or load stations.csv cache
        self._ensure_stations_csv(csv_path, items_list, force_refresh=force_refresh, progress_fn=progress_fn)
        cached_stations = self._load_cached_stations(csv_path)

        live_gamma_map = {}
        for item in items_list:
            if isinstance(item, dict):
                st_id = item.get("i") or item.get("id") or item.get("station_id")
                if st_id is not None:
                    try:
                        live_gamma_map[int(st_id)] = item
                    except (ValueError, TypeError):
                        pass

        layer = QgsVectorLayer("Point?crs=EPSG:4326", "Ukraine - SaveEcoBot", "memory")
        pr = layer.dataProvider()
        pr.addAttributes([
            QgsField("station_id", QVariant.Int),
            QgsField("station_name", QVariant.String),
            QgsField("doserate_uSvh", QVariant.Double),
            QgsField("datetime", QVariant.String),
            QgsField("gamma", QVariant.Double),
            QgsField("description", QVariant.String),
            QgsField("city_label", QVariant.String),
            QgsField("region_label", QVariant.String),
            QgsField("country_name", QVariant.String),
            QgsField("datasource", QVariant.String),
            QgsField("datasource_url", QVariant.String),
        ])
        layer.updateFields()

        features = []
        target_ids = set(cached_stations.keys()).union(set(live_gamma_map.keys()))

        for station_id in target_ids:
            item = live_gamma_map.get(station_id, {})
            info = cached_stations.get(station_id, {})

            raw_gamma, raw_gamma_t = self._extract_gamma_value(item)

            # Retain only valid radiation stations
            if raw_gamma is None and station_id not in cached_stations:
                continue

            lat = info.get('latitude') or self._get_coordinate(item, ("a", "lat", "latitude", "y"))
            lon = info.get('longitude') or self._get_coordinate(item, ("n", "lng", "lon", "longitude", "x"))

            if lat is None or lon is None:
                continue

            doserate_uSvh = (float(raw_gamma) / 1000.0) if raw_gamma is not None else None

            utc_timestamp = ""
            if raw_gamma_t is not None:
                try:
                    dt = datetime.fromtimestamp(int(raw_gamma_t), tz=timezone.utc)
                    utc_timestamp = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
                except (ValueError, OverflowError):
                    utc_timestamp = ""

            st_name = info.get('station_name') or f"Station {station_id}"

            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(float(lon), float(lat))))
            f.setAttributes([
                station_id,
                st_name,
                doserate_uSvh,
                utc_timestamp,
                float(raw_gamma) if raw_gamma is not None else None,
                info.get('description', ''),
                info.get('city_label', ''),
                info.get('region_label', ''),
                info.get('country_name', 'Ukraine'),
                info.get('datasource', ''),
                info.get('datasource_url', '')
            ])
            features.append(f)

        if not features:
            raise QgsProcessingException("No radiation stations found in SaveEcoBot data feed.")

        pr.addFeatures(features)
        layer.updateExtents()
        return layer

    def apply_service_style(self, layer: QgsVectorLayer):
        apply_saveecobot_style(layer, "doserate_uSvh")
