"""Shared test fixtures with fixed, mocked ODL-Info API data."""

from __future__ import annotations

import asyncio
import sys
from typing import Any

import aiodns
import pytest
import pytest_socket
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.radioactivity_odl_de.const import DOMAIN


# Windows workaround: Home Assistant's aiohttp client session constructs an
# ``aiohttp.resolver.AsyncResolver`` (which instantiates ``aiodns.DNSResolver``
# backed by pycares).  aiodns refuses to run on a ProactorEventLoop on Windows,
# and pycares spawns a daemon thread for channel destruction that survives the
# test and trips phcc's lingering-thread check.  All HTTP traffic in these tests
# is mocked with aioresponses, so DNS resolution never actually happens; stub the
# resolver to avoid both problems deterministically.
class _StubDNSResolver:
    """DNS resolver stub: never resolves anything, never opens sockets."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    async def getaddrinfo(self, *args: Any, **kwargs: Any) -> Any:
        raise OSError("DNS resolution is disabled in tests (all HTTP is mocked)")

    async def query(self, *args: Any, **kwargs: Any) -> Any:
        raise OSError("DNS resolution is disabled in tests (all HTTP is mocked)")

    def close(self) -> None:
        pass


aiodns.DNSResolver = _StubDNSResolver  # type: ignore[misc,assignment]


# Windows workaround: pytest-homeassistant-custom-component's per-test
# ``pytest_runtest_setup`` hook calls ``pytest_socket.disable_socket()``, which
# replaces ``socket.socket`` with a guard that blocks every socket creation
# except AF_UNIX.  AF_UNIX does not exist on Windows, so asyncio's Proactor
# event loop cannot create its self-pipe via ``socket.socketpair()``
# (implemented as an AF_INET loopback connection on Windows) and every test
# would error with ``SocketBlockedError`` during fixture setup.
#
# Neutralize the guard: all HTTP traffic in these tests is mocked with
# aioresponses, so no real network access can happen anyway.
pytest_socket.disable_socket = lambda *args, **kwargs: None

# Windows workaround: Home Assistant's aiohttp client session installs an
# aiodns resolver, and aiodns refuses to run on a ProactorEventLoop
# ("aiodns needs a SelectorEventLoop on Windows").  phcc installs a
# HassEventLoopPolicy (a DefaultEventLoopPolicy, i.e. Proactor-based on
# Windows) globally and then no-ops asyncio.set_event_loop_policy, so the
# policy cannot be swapped.  Instead, patch the loop factory on the already
# installed policy instance so every test loop is a SelectorEventLoop.
if sys.platform == "win32":
    _policy = asyncio.get_event_loop_policy()
    _policy._loop_factory = asyncio.SelectorEventLoop

# --- Fixed fixture payload (deterministic; never taken from the live API) ---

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
            "site_status_text": "in operation",
            "kid": "10004",
            "height_above_sea": 2.0,
            "start_measure": "2026-12-31T09:00:00Z",
            "end_measure": "2026-12-31T10:00:00Z",
            "value": 0.087,
            "unit": "µSv/h",
            "validated": 1,
            "nuclide": None,
            "duration": 3600.0,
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
            "site_status_text": "defect",
            "kid": "10001",
            "height_above_sea": 110.0,
            "start_measure": None,
            "end_measure": None,
            "value": None,
            "unit": "µSv/h",
            "validated": 2,
            "nuclide": None,
            "duration": None,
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
            "site_status": 1,
            "site_status_text": "in operation",
            "kid": "10002",
            "height_above_sea": 520.0,
            "start_measure": "2026-12-31T09:00:00Z",
            "end_measure": "2026-12-31T10:00:00Z",
            "value": 0.101,
            "unit": "µSv/h",
            "validated": 1,
            "nuclide": None,
            "duration": 3600.0,
        },
    },
]

FIXED_PAYLOAD: dict[str, Any] = {
    "type": "FeatureCollection",
    "features": FIXED_FEATURES,
}


@pytest.fixture
def fixed_payload() -> dict[str, Any]:
    """Return the fixed fixture payload (deep copy to protect the fixture)."""
    import copy

    return copy.deepcopy(FIXED_PAYLOAD)


@pytest.fixture
def mock_config_entry():
    """Create a config entry that selects all stations."""
    return MockConfigEntry(
        domain=DOMAIN,
        data={"filter_mode": "all", "filter_value": ""},
        unique_id=DOMAIN,
    )


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom_components in every test."""
    yield