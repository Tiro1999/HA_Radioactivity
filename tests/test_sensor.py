"""Tests for the sensor platform."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.radioactivity_odl_de.const import API_BASE_URL, DOMAIN


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, unique_id: str) -> State:
    """Return the state of the sensor with the given unique id."""
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    assert entity_id is not None, f"No entity registered for {unique_id}"
    state = hass.states.get(entity_id)
    assert state is not None, f"No state for {entity_id}"
    return state


async def test_dose_rate(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)

    state = _state(hass, "DEZ3505_dose_rate")
    assert float(state.state) == 0.087
    # Home Assistant normalizes the micro sign (U+00B5) to the Greek mu (U+03BC).
    assert state.attributes["unit_of_measurement"] == "\u03bcSv/h"
    assert float(_state(hass, "DEZ9999_dose_rate").state) == 0.101

    # A defect station reports no value.
    assert _state(hass, "DEZ0001_dose_rate").state == "unknown"


async def test_dose_rate_shows_all_published_decimals(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)

    registry = er.async_get(hass)
    entry = registry.async_get(_state(hass, "DEZ3505_dose_rate").entity_id)
    assert entry is not None
    assert entry.options["sensor"]["suggested_display_precision"] == 3


@pytest.mark.parametrize(
    ("station_id", "expected"),
    [
        ("DEZ3505", "in_operation"),
        ("DEZ0001", "defect"),
        ("DEZ9999", "test_operation"),
    ],
)
async def test_site_status(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    station_id: str,
    expected: str,
) -> None:
    await _setup(hass, mock_config_entry)
    assert _state(hass, f"{station_id}_site_status").state == expected


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_last_measurement_time(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)

    state = _state(hass, "DEZ3505_last_measurement_time")
    assert state.state == "2026-12-31T10:00:00+00:00"


async def test_last_measurement_time_is_disabled_by_default(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, "DEZ3505_last_measurement_time"
    )
    assert entity_id is not None
    assert hass.states.get(entity_id) is None


async def test_only_selected_stations_get_entities(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    # DEZ0000 is selected, but no longer part of the data.
    entry = MockConfigEntry(domain=DOMAIN, data={"station_ids": ["DEZ9999", "DEZ0000"]})
    await _setup(hass, entry)

    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {entity.unique_id.split("_")[0] for entity in entities} == {"DEZ9999"}


async def test_api_failure_is_retried(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(API_BASE_URL, status=500)
    await _setup(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_station_missing_from_data_is_unavailable(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    fixed_payload: dict[str, Any],
) -> None:
    await _setup(hass, mock_config_entry)

    fixed_payload["features"] = [
        feature
        for feature in fixed_payload["features"]
        if feature["properties"]["id"] != "DEZ3505"
    ]
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_BASE_URL, json=fixed_payload)
    await mock_config_entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    assert _state(hass, "DEZ3505_dose_rate").state == "unavailable"
    assert _state(hass, "DEZ3505_site_status").state == "unavailable"
    # A listed station without a value stays available.
    assert _state(hass, "DEZ0001_dose_rate").state == "unknown"


async def test_unload(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await _setup(hass, mock_config_entry)

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
