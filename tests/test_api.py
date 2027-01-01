"""Tests for the API client, parsing and filtering."""

from __future__ import annotations

from typing import Any

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.radioactivity_odl_de.api import (
    OdlInfoApiClient,
    OdlInfoApiError,
    filter_by_name,
    filter_by_postal_code,
    parse_measurements,
)
from custom_components.radioactivity_odl_de.const import API_BASE_URL


def test_parse_measurements_all_stations(fixed_payload) -> None:
    assert set(parse_measurements(fixed_payload)) == {"DEZ3505", "DEZ0001", "DEZ9999"}


def test_parse_measurements_values(fixed_payload) -> None:
    schwei = parse_measurements(fixed_payload)["DEZ3505"]

    assert schwei.name == "Schwei (Stadland)"
    assert schwei.postal_code == "26434"
    assert schwei.value == 0.087
    assert schwei.unit == "µSv/h"
    assert schwei.site_status == 1
    assert schwei.longitude == 8.5
    assert schwei.latitude == 53.6
    assert schwei.end_measure is not None
    assert schwei.end_measure.utcoffset() is not None  # timezone-aware


def test_parse_measurements_missing_value(fixed_payload) -> None:
    dresden = parse_measurements(fixed_payload)["DEZ0001"]

    assert dresden.value is None
    assert dresden.end_measure is None


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        ("0", {"DEZ0001"}),
        ("264", {"DEZ3505"}),
        ("", {"DEZ3505", "DEZ0001", "DEZ9999"}),
    ],
)
def test_filter_by_postal_code(fixed_payload, prefix: str, expected: set[str]) -> None:
    measurements = parse_measurements(fixed_payload)
    assert set(filter_by_postal_code(measurements, prefix)) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("münchen", {"DEZ9999"}),
        ("sCHWei", {"DEZ3505"}),
        ("there-is-no-such-station", set()),
    ],
)
def test_filter_by_name(fixed_payload, query: str, expected: set[str]) -> None:
    measurements = parse_measurements(fixed_payload)
    assert set(filter_by_name(measurements, query)) == expected


def test_parse_payload_without_features() -> None:
    assert parse_measurements({"type": "FeatureCollection", "features": []}) == {}


def test_parse_payload_ignores_feature_without_id() -> None:
    payload = {"features": [{"type": "Feature", "properties": {"name": "x"}}]}
    assert parse_measurements(payload) == {}


@pytest.mark.parametrize(
    "response",
    [
        {"status": 500, "text": "Server error"},
        {"exc": aiohttp.ClientConnectionError()},
        {"exc": TimeoutError()},
        # The WFS server reports its own errors as XML with HTTP 200.
        {"text": "<ServiceExceptionReport/>"},
        {"json": ["not", "a", "feature", "collection"]},
    ],
    ids=["http-500", "connection", "timeout", "xml", "wrong-json"],
)
async def test_client_maps_failures_to_api_error(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
) -> None:
    aioclient_mock.get(API_BASE_URL, **response)

    with pytest.raises(OdlInfoApiError):
        await OdlInfoApiClient(hass).async_get_latest_measurements()
