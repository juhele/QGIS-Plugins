# QGIS-Plugins

Here you will find various plugins for the QGIS 3.x (did not tested it in QGIS4 yet). The plugins were created in good faith, primarily to make the work of users in the field of citizen radioactivity measurements more comfortable.

The functionality of the plugins was tested on QGIS 3.44 Solothurn (LTR release) on Windows and Kubuntu GNU/Linux.

## Installation:

Just download the ZIP file from here - click the provided link and then the Download raw file icon:

<img src="images/download_raw.png" alt="Download raw file icon">

and unpack the file to the scripts subfolder in your QGIS user profile - the path is usually like this:

Windows: %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins

Linux: ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins

macOS: ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins

Or just go to the main QGIS menu toolbar and choose *Settings / User Profiles / Open Active Profile Folder* - the profile folder will open in the default file manager.

If you have QGIS running, close it and restart it. If you do not see a new icon in QGIS toolbar, then check the plugin manager.

## RMN Data Loader (Radiation Monitoring Networks Data Loader – downloads live dose-rate station data from national early warning networks)

Downloads radiation monitoring station data across Europe (Czechia, Slovakia, Poland, Ukraine, Germany, Austria, Hungary etc.) into unified vector layers.

**Download:** [rmn_data_loader_v1.1.6.zip](https://github.com/juhele/QGIS-Plugins/blob/main/rmn_data_loader_v1.1.6.zip) (both QGIS 3 and 4 supported)

<img src="images/RMN_Loader.png" alt="screenshot of QGIS RMN Loader plugin panel" width="800"/>


## Supported Radiation Monitoring Networks

The plugin currently integrates automated data download and symbology unification for stationary early warning networks across 7 European countries:

| Country | Operator / Service | Data Source / Protocol | Original Unit | Available Styles |
| :--- | :--- | :--- | :---: | :--- |
| **Czechia** | **SÚJB / MonRas**<br>State Office for Nuclear Safety | WFS (GeoServer) / GeoJSON | nSv/h | • CzechRad colors (10 classes)<br>• SVZ 3-color (Service default) |
| **Slovakia** | **SHMÚ**<br>Slovak Hydrometeorological Institute | Web GeoJSON endpoint + HTML timestamps | nSv/h | • CzechRad colors (10 classes) |
| **Poland** | **PAA**<br>National Atomic Energy Agency | WFS (GeoServer) / GeoJSON<br>(PMS + IMGW automatic stations) | µSv/h | • CzechRad colors (10 classes)<br>• PAA default colors (Service default) |
| **Germany** | **BfS / ODL-Info**<br>Federal Office for Radiation Protection | WFS (GeoServer) / GeoJSON<br>(~1,700 stations, 1h mean values) | µSv/h | • CzechRad colors (10 classes)<br>• BfS default colors (Service default) |
| **Austria** | **BMLUK**<br>Federal Ministry / Strahlenfrühwarnsystem | HTML table parsing (`mb.strahlenschutz.gv.at`)<br>+ bundled stationary coordinate database | nSv/h | • CzechRad colors (10 classes) |
| **Hungary** | **BM OKF / Katasztrófavédelem**<br>National Directorate General for Disaster Management | JSON data feed (`RAD.json`)<br>(~160 automatic monitoring stations) | nSv/h | • CzechRad colors (10 classes) |
| **Ukraine** | **SaveEcoBot / SaveDnipro**<br>Citizen science & institutional sensor network | JSON map storage feed + metadata cache (`stations.csv`) | nSv/h / µSv/h | • CzechRad colors (10 classes)<br>• SaveEcoBot default colors (Service default) |

---

### Key Data Normalization Features

* **Unified CRS:** All stations are created as point vector layers in standard WGS 84 (`EPSG:4326`).
* **Unified Attribute Standards:**
  * All measurements are converted to dose rate in **microsieverts per hour** (`doserate_uSvh`, µSv/h).
  * Measurement times are normalized to ISO 8601 UTC strings (`YYYY-MM-DDTHH:MM:SSZ`).
* **Symbology Standards:**
  * Consistent **triangle markers** across all networks.
  * **CzechRad (Default):** 10-class detailed color scale designed for background radiation fluctuation monitoring (0.05–0.30 µSv/h) up to emergency thresholds (> 10 µSv/h), including a dedicated gray class (`#808080`) for stations with missing/offline data (`No data`).
  * **Service Default Styles:** Optional native scales available for Czechia (SVZ 3-color), Poland (PAA), Germany (BfS 8-class), and Ukraine (SaveEcoBot).


### Changelog
* code updated to support both QGIS 3 and QGIS 4.x
* version 1.1.4: added proxy support (switched from urllib to QgsNetworkAccessManager)
* version 1.1.5: fixed some Qt6 issues and some SSL exeptions
* version 1.1.6: fixed additional Qt6 issues


### Todo:
* upgrade for QGIS 4.x
* implementing French TELERAY data from ASNR - I was told there should be an data API till the end of 2026
* adding more countries - possibly Belgium, USA

## Data Disclaimer & Terms of Use

> [!IMPORTANT]
> **Fair Use Notice:**  
> The **RMN Data Loader** plugin retrieves publicly accessible ambient radiation monitoring data published by various national authorities and monitoring networks. The retrieval and visualization of these datasets within QGIS for non-commercial informational, educational, and research purposes are considered **fair use**.

### Intellectual Property & Data Ownership
* All rights, titles, and interests in the underlying measurements, databases, station metadata, and organizational trademarks remain the exclusive property of the respective national radiation monitoring operators and public authorities:
  * **Czechia:** State Office for Nuclear Safety (SÚJB / MonRas)
  * **Slovakia:** Slovak Hydrometeorological Institute (SHMÚ)
  * **Poland:** National Atomic Energy Agency (PAA)
  * **Germany:** Federal Office for Radiation Protection (BfS / ODL-Info)
  * **Austria:** Federal Ministry for Climate Action, Environment, Energy, Mobility, Innovation and Technology (BMK / BMLUK)
  * **Hungary:** National Directorate General for Disaster Management (BM OKF / Katasztrófavédelem)
  * **Ukraine:** SaveDnipro NGO / SaveEcoBot citizen monitoring platform

### Requirements for Subsequent Data Use
* **Local QGIS Visualization Only:** Retrieval via this plugin does not convey, transfer, or imply any license, redistribution, publication, or commercial exploitation rights to the end user.
* **Consultation Required:** If you intend to use, republish, redistribute, mirror, aggregate, or analyze these data **beyond local visualization within QGIS** (including academic publications, public web dashboards, automated data pipelines, or commercial services), you are **required to consult and obtain prior explicit permission from the respective service operators** in compliance with their official terms of service and licensing conditions.

### Warranty & Liability Disclaimer
Neither the plugin authors nor the contributing monitoring organizations guarantee the completeness, accuracy, real-time availability, or uninterrupted operation of the remote endpoints. The plugin is provided "as is", without warranty of any kind. Users rely on the provided data at their own risk, and the authors assume no liability for any direct, indirect, or consequential damages resulting from decisions made based on these measurements.

## CzechRad cleaner

Interactive tool to clean Safecast / CzechRad log points (HDOP & low speed).

**Download:** [czechrad_cleaner.zip](https://github.com/juhele/QGIS-Plugins/blob/main/czechrad_cleaner.zip)

<img src="images/czechrad_cleaner.png" alt="screenshot of QGIS Czechrad cleaner plugin panel" width="800"/>

* Support for CzechRad / Safecast data imported using RadiationToolbox QGIS plugin
* Detecting data with "wrong GPS" - eg. high HDOP outliers
* Detecting low speed clusters (stops, user forgot to switch off the detector at home etc.)
* Implemented changes to avoid from crashing QGIS when no valid Safecast/CzechRad layer is selected
* Embedded default symbology (dose rate classes)
* Known bugs: current version still unable to delete the points - you need to use RadiationToolbox button for this task

Todo:
* enable deleting data
* implement zooming to selected features after going to next step
