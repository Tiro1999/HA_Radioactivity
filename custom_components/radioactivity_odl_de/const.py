"""Constants for the Radioactivity ODL DE integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN: str = "radioactivity_odl_de"

# --- ODL-Info open data interface (BfS) ---
API_BASE_URL: str = "https://www.imis.bfs.de/ogc/opendata/ows"
LAYER_LATEST: str = "opendata:odlinfo_odl_1h_latest"

REQUEST_TIMEOUT_SECONDS: int = 30
USER_AGENT: str = "HomeAssistant/radioactivity_odl_de"

# Data is published hourly; polling more often provides no new information.
SCAN_INTERVAL: timedelta = timedelta(minutes=60)

# --- Config entry data keys ---
CONF_FILTER_MODE: str = "filter_mode"
CONF_FILTER_VALUE: str = "filter_value"

# --- Filter modes ---
FILTER_MODE_ALL: str = "all"
FILTER_MODE_PLZ_PREFIX: str = "plz_prefix"
FILTER_MODE_NAME: str = "name_search"
FILTER_MODES: tuple[str, ...] = (
    FILTER_MODE_ALL,
    FILTER_MODE_PLZ_PREFIX,
    FILTER_MODE_NAME,
)

# --- BfS site status codes ---
SITE_STATUS_IN_OPERATION: int = 1
SITE_STATUS_DEFECT: int = 2
SITE_STATUS_TEST: int = 3
SITE_STATUS_TEXTS: dict[int, str] = {
    SITE_STATUS_IN_OPERATION: "in operation",
    SITE_STATUS_DEFECT: "defect",
    SITE_STATUS_TEST: "test operation",
}

# --- Unit used by all dose rate values ---
UNIT_DOSERATE: str = "µSv/h"

# --- Attribution (data license: dl-de-by-2.0) ---
DATA_SOURCE_NAME: str = "Bundesamt für Strahlenschutz (BfS) - ODL-Info"
DATA_SOURCE_URL: str = "https://ods.bfs.de/ODL/ODL-Info.htm"