"""Constants for the Radioactivity ODL DE integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN: str = "radioactivity_odl_de"

# --- ODL-Info open data interface (BfS) ---
API_BASE_URL: str = "https://www.imis.bfs.de/ogc/opendata/ows"
LAYER_LATEST: str = "opendata:odlinfo_odl_1h_latest"

REQUEST_TIMEOUT_SECONDS: int = 30

# Data is published hourly; polling more often provides no new information.
SCAN_INTERVAL: timedelta = timedelta(minutes=60)

# --- Config entry data ---
# Ids of the selected stations; None selects all stations.
CONF_STATION_IDS: str = "station_ids"

# --- Config flow fields ---
CONF_POSTAL_CODE: str = "postal_code"
CONF_STATIONS: str = "stations"

MIN_RADIUS_KM: int = 10
MAX_RADIUS_KM: int = 250
RADIUS_STEP_KM: int = 5
DEFAULT_RADIUS_KM: int = 25

# --- BfS site status codes mapped to translated sensor states ---
SITE_STATUS_STATES: dict[int, str] = {
    1: "in_operation",
    2: "defect",
    3: "test_operation",
}

# --- Unit used by all dose rate values ---
UNIT_DOSERATE: str = "µSv/h"

# --- Attribution (data license: dl-de-by-2.0) ---
DATA_SOURCE_NAME: str = "Bundesamt für Strahlenschutz (BfS) - ODL-Info"
DATA_SOURCE_URL: str = "https://odlinfo.bfs.de"
