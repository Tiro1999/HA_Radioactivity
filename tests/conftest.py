"""Shared test fixtures with fixed, mocked ODL-Info API data."""

from __future__ import annotations

import asyncio
import copy
import sys
from typing import Any

import pytest
import pytest_socket
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.radioactivity_odl_de.const import API_BASE_URL, DOMAIN

if sys.platform == "win32":
    # asyncio needs a loopback socket for its self-pipe on Windows, which the
    # socket guard of the test plugin blocks; aiodns needs a SelectorEventLoop.
    pytest_socket.disable_socket = lambda *args, **kwargs: None
    asyncio.get_event_loop_policy()._loop_factory = asyncio.SelectorEventLoop

# Fixed values, but the same field names and types as the live API.
FIXED_FEATURES: list[dict[str, Any]] = [
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [8.5, 53.6]},
        "properties": {
            "id": "DEZ3505",
            "kenn": "031020004",
            "plz": "26434",
            "name": "Schwei (Stadland)",
            "site_status": 1,
            "site_status_text": "in Betrieb",
            "kid": 4,
            "height_above_sea": 2,
            "start_measure": "2026-12-31T09:00:00Z",
            "end_measure": "2026-12-31T10:00:00Z",
            "value": 0.087,
            "value_cosmic": 0.042,
            "value_terrestrial": 0.045,
            "unit": "µSv/h",
            "validated": 1,
            "nuclide": "Gamma-ODL-Brutto",
            "duration": "1h",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [13.7, 51.0]},
        "properties": {
            "id": "DEZ0001",
            "kenn": "141010001",
            "plz": "01067",
            "name": "Dresden",
            "site_status": 2,
            "site_status_text": "Defekt",
            "kid": 1,
            "height_above_sea": 110,
            "start_measure": None,
            "end_measure": None,
            "value": None,
            "value_cosmic": None,
            "value_terrestrial": None,
            "unit": "µSv/h",
            "validated": 2,
            "nuclide": "Gamma-ODL-Brutto",
            "duration": "1h",
        },
    },
    {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [11.5, 48.1]},
        "properties": {
            "id": "DEZ9999",
            "kenn": "091620001",
            "plz": "80331",
            "name": "München",
            "site_status": 3,
            "site_status_text": "Testbetrieb",
            "kid": 2,
            "height_above_sea": 520,
            "start_measure": "2026-12-31T09:00:00Z",
            "end_measure": "2026-12-31T10:00:00Z",
            "value": 0.101,
            "value_cosmic": 0.046,
            "value_terrestrial": 0.055,
            "unit": "µSv/h",
            "validated": 1,
            "nuclide": "Gamma-ODL-Brutto",
            "duration": "1h",
        },
    },
]


@pytest.fixture
def fixed_payload() -> dict[str, Any]:
    """Return a private copy of the fixed API payload."""
    return {"type": "FeatureCollection", "features": copy.deepcopy(FIXED_FEATURES)}


@pytest.fixture
def mock_api(
    aioclient_mock: AiohttpClientMocker, fixed_payload: dict[str, Any]
) -> AiohttpClientMocker:
    """Answer every ODL-Info request with the fixed payload."""
    aioclient_mock.get(API_BASE_URL, json=fixed_payload)
    return aioclient_mock


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Create a config entry that selects all stations."""
    return MockConfigEntry(
        domain=DOMAIN, data={"filter_mode": "all", "filter_value": ""}
    )
