"""Tests for the config flow of the Radioactivity ODL DE integration."""

from __future__ import annotations

import re

from aioresponses import aioresponses
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.radioactivity_odl_de.const import DOMAIN

from .conftest import FIXED_PAYLOAD

API_URL_PATTERN = re.compile(r"^https://www\.imis\.bfs\.de/ogc/opendata/ows")


async def test_user_flow_shows_form(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_user_flow_creates_entry_all_stations(hass: HomeAssistant) -> None:
    with aioresponses() as mocked:
        mocked.get(API_URL_PATTERN, payload=FIXED_PAYLOAD)
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={"filter_mode": "all", "filter_value": ""},
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"filter_mode": "all", "filter_value": ""}
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_user_flow_creates_entry_plz_prefix(hass: HomeAssistant) -> None:
    with aioresponses() as mocked:
        mocked.get(API_URL_PATTERN, payload=FIXED_PAYLOAD)
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={"filter_mode": "plz_prefix", "filter_value": "0"},
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["filter_value"] == "0"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1