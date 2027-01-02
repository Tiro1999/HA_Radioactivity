"""Tests for the config flow."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.loader import async_get_integration_descriptions
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.radioactivity_odl_de.const import API_BASE_URL, DOMAIN


async def _submit(hass: HomeAssistant, user_input: dict[str, Any]) -> ConfigFlowResult:
    """Open the user step and submit it once."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=user_input
    )
    await hass.async_block_till_done()
    return result


async def test_listed_in_add_integration_dialog(hass: HomeAssistant) -> None:
    descriptions = await async_get_integration_descriptions(hass)
    assert DOMAIN in descriptions["custom"]["integration"]


@pytest.mark.parametrize(
    ("user_input", "expected_data"),
    [
        ({"filter_mode": "all"}, {"filter_mode": "all", "filter_value": ""}),
        (
            {"filter_mode": "plz_prefix", "filter_value": " 0 "},
            {"filter_mode": "plz_prefix", "filter_value": "0"},
        ),
        (
            {"filter_mode": "name_search", "filter_value": "dresden"},
            {"filter_mode": "name_search", "filter_value": "dresden"},
        ),
        pytest.param(
            {"filter_value": "dresden"},
            {"filter_mode": "name_search", "filter_value": "dresden"},
            id="searches_by_name_by_default",
        ),
    ],
)
async def test_creates_entry(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    user_input: dict[str, Any],
    expected_data: dict[str, str],
) -> None:
    result = await _submit(hass, user_input)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == expected_data


@pytest.mark.parametrize(
    ("user_input", "expected_errors"),
    [
        ({"filter_mode": "plz_prefix"}, {"filter_value": "filter_value_required"}),
        (
            {"filter_mode": "name_search", "filter_value": "  "},
            {"filter_value": "filter_value_required"},
        ),
        (
            {"filter_mode": "plz_prefix", "filter_value": "abc"},
            {"filter_value": "no_stations_found"},
        ),
    ],
)
async def test_rejects_unusable_filter_and_recovers(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    user_input: dict[str, Any],
    expected_errors: dict[str, str],
) -> None:
    result = await _submit(hass, user_input)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == expected_errors

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={"filter_mode": "plz_prefix", "filter_value": "8"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_reports_unreachable_api(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(API_BASE_URL, status=500)

    result = await _submit(hass, {"filter_mode": "all"})

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_allows_only_one_entry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
