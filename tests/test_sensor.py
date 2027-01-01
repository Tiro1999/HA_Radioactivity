"""Tests for the sensor platform using fixed, mocked API data."""

from __future__ import annotations

import re

from aioresponses import aioresponses
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.radioactivity_odl_de.const import DOMAIN

from .conftest import FIXED_PAYLOAD

API_URL_PATTERN = re.compile(r"^https://www\.imis\.bfs\.de/ogc/opendata/ows")


async def _setup_entry(
    hass: HomeAssistant,
    mock_config_entry,
    payload: dict | None = FIXED_PAYLOAD,
    status: int = 200,
) -> None:
    with aioresponses() as mocked:
        if payload is None:
            mocked.get(API_URL_PATTERN, status=status, body="Server error")
        else:
            mocked.get(API_URL_PATTERN, payload=payload)
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()


def _states_with_unique_id(hass: HomeAssistant, unique_id: str) -> list:
    ent_reg = er.async_get(hass)
    registry_entry = ent_reg.async_get_entity_id("sensor", DOMAIN, unique_id)
    assert registry_entry is not None, f"No entity registered for {unique_id}"
    return [hass.states.get(registry_entry)]


async def test_dose_rate_entities_created(hass: HomeAssistant, mock_config_entry) -> None:
    await _setup_entry(hass, mock_config_entry)

    for station_id in ("DEZ3505", "DEZ0001", "DEZ9999"):
        [state] = _states_with_unique_id(hass, f"{station_id}_dose_rate")
        assert state is not None


async def test_dose_rate_values_match_fixture(hass: HomeAssistant, mock_config_entry) -> None:
    await _setup_entry(hass, mock_config_entry)

    [state] = _states_with_unique_id(hass, "DEZ3505_dose_rate")
    assert float(state.state) == 0.087
    assert state.attributes.get("unit_of_measurement") == "µSv/h"

    [state] = _states_with_unique_id(hass, "DEZ9999_dose_rate")
    assert float(state.state) == 0.101

    # Station with a defect status has no value -> native_value is None,
    # which Home Assistant renders as state "unknown" (not "unavailable";
    # that state is reserved for entities that cannot provide data at all).
    [state] = _states_with_unique_id(hass, "DEZ0001_dose_rate")
    assert state.state == "unknown"


async def test_site_status_entities(hass: HomeAssistant, mock_config_entry) -> None:
    await _setup_entry(hass, mock_config_entry)

    [state] = _states_with_unique_id(hass, "DEZ3505_site_status")
    assert state.state == "in operation"

    [state] = _states_with_unique_id(hass, "DEZ0001_site_status")
    assert state.state == "defect"


async def test_last_measurement_time_entity(hass: HomeAssistant, mock_config_entry) -> None:
    with aioresponses() as mocked:
        # repeat=True: aioresponses matchers are one-shot by default (the
        # matcher is deleted after the first match). This test triggers two
        # fetches (initial setup + reload), so the mock must stay matchable.
        mocked.get(API_URL_PATTERN, payload=FIXED_PAYLOAD, repeat=True)
        mock_config_entry.add_to_hass(hass)
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # The timestamp entity is disabled by default (entity_registry_enabled_default=False);
        # enable it in the registry and reload the entry so a state object is created.
        ent_reg = er.async_get(hass)
        entity_id = ent_reg.async_get_entity_id(
            "sensor", DOMAIN, "DEZ3505_last_measurement_time"
        )
        assert entity_id is not None
        ent_reg.async_update_entity(entity_id, disabled_by=None)
        entry = hass.config_entries.async_get_entry(mock_config_entry.entry_id)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state.startswith("2026-12-31T10:00:00")


async def test_plz_prefix_filter_limits_entities(hass: HomeAssistant) -> None:
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"filter_mode": "plz_prefix", "filter_value": "8"},
        unique_id=DOMAIN,
    )
    await _setup_entry(hass, entry)

    [state] = _states_with_unique_id(hass, "DEZ9999_dose_rate")
    assert float(state.state) == 0.101

    ent_reg = er.async_get(hass)
    dose_rate_ids = [
        entry_id
        for entry_id, entry in ent_reg.entities.items()
        if entry.platform == DOMAIN and entry.unique_id.endswith("_dose_rate")
    ]
    assert dose_rate_ids == [
        ent_reg.async_get_entity_id("sensor", DOMAIN, "DEZ9999_dose_rate")
    ]


async def test_api_error_sets_entry_up_as_failed(hass: HomeAssistant, mock_config_entry) -> None:
    await _setup_entry(hass, mock_config_entry, payload=None, status=500)

    entry = hass.config_entries.async_get_entry(mock_config_entry.entry_id)
    # A failed first refresh raises UpdateFailed, which DataUpdateCoordinator
    # translates into ConfigEntryNotReady -> the entry is set up as SETUP_RETRY
    # so HA retries with backoff instead of giving up permanently.
    assert entry.state.value in ("setup_retry", "setup_error", "not_loaded")