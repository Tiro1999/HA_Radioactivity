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

# About 174 km from the station Dresden and 185 km from the station München.
BETWEEN_DRESDEN_AND_MUNICH = {"latitude": 49.6, "longitude": 12.6}


async def _open(hass: HomeAssistant, search: str) -> ConfigFlowResult:
    """Start the flow and choose a search in the menu."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    return await _submit(hass, result, {"next_step_id": search})


async def _submit(
    hass: HomeAssistant, result: ConfigFlowResult, user_input: dict[str, Any]
) -> ConfigFlowResult:
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=user_input
    )
    await hass.async_block_till_done()
    return result


def _field(result: ConfigFlowResult, name: str) -> tuple[Any, Any]:
    """Return the schema key and the selector of a form field."""
    schema = result["data_schema"].schema
    return next((key, value) for key, value in schema.items() if key == name)


def _options(result: ConfigFlowResult) -> dict[str, str]:
    """Return the offered stations as id -> label, in display order."""
    _, selector = _field(result, "stations")
    return {option["value"]: option["label"] for option in selector.config["options"]}


def _suggested(result: ConfigFlowResult, name: str) -> Any:
    key, _ = _field(result, name)
    return key.description["suggested_value"]


async def test_listed_in_add_integration_dialog(hass: HomeAssistant) -> None:
    descriptions = await async_get_integration_descriptions(hass)
    assert DOMAIN in descriptions["custom"]["integration"]


async def test_starts_with_a_choice_of_searches(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["radius", "name", "postal_code", "all"]


async def test_radius_starts_at_home(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await _open(hass, "radius")

    assert _suggested(result, "location") == {
        "latitude": hass.config.latitude,
        "longitude": hass.config.longitude,
    }
    assert _suggested(result, "radius") == 25


async def test_radius_preview_lists_stations_by_distance(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await _open(hass, "radius")
    result = await _submit(
        hass, result, {"location": BETWEEN_DRESDEN_AND_MUNICH, "radius": 250}
    )

    assert result["step_id"] == "radius_preview"
    assert result["description_placeholders"]["count"] == "2"
    assert _options(result) == {
        "DEZ0001": "Dresden · 174 km",
        "DEZ9999": "München · 185 km",
    }
    assert _suggested(result, "stations") == ["DEZ0001", "DEZ9999"]

    result = await _submit(hass, result, {"radius": 250, "stations": ["DEZ9999"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"station_ids": ["DEZ9999"]}


async def test_radius_change_in_preview_updates_the_list(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await _open(hass, "radius")
    result = await _submit(
        hass, result, {"location": BETWEEN_DRESDEN_AND_MUNICH, "radius": 180}
    )
    assert list(_options(result)) == ["DEZ0001"]

    result = await _submit(hass, result, {"radius": 250, "stations": ["DEZ0001"]})
    assert result["step_id"] == "radius_preview"
    assert not result["errors"]
    assert _suggested(result, "radius") == 250
    assert _suggested(result, "stations") == ["DEZ0001", "DEZ9999"]

    # Nothing within 10 km: the previous list stays.
    result = await _submit(hass, result, {"radius": 10, "stations": ["DEZ0001"]})
    assert result["step_id"] == "radius_preview"
    assert result["errors"] == {"radius": "no_stations_in_radius"}
    assert list(_options(result)) == ["DEZ0001", "DEZ9999"]

    result = await _submit(hass, result, {"radius": 250, "stations": ["DEZ0001"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"station_ids": ["DEZ0001"]}


async def test_radius_without_stations_names_the_nearest(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await _open(hass, "radius")
    result = await _submit(
        hass, result, {"location": BETWEEN_DRESDEN_AND_MUNICH, "radius": 10}
    )

    assert result["step_id"] == "radius"
    assert result["errors"] == {"radius": "no_stations_in_radius"}
    assert result["description_placeholders"]["nearest"] == "Dresden · 174 km"
    assert _suggested(result, "location") == BETWEEN_DRESDEN_AND_MUNICH


async def test_name_offers_all_stations_nearest_first(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    hass.config.latitude = BETWEEN_DRESDEN_AND_MUNICH["latitude"]
    hass.config.longitude = BETWEEN_DRESDEN_AND_MUNICH["longitude"]
    result = await _open(hass, "name")

    options = _options(result)
    assert list(options) == ["DEZ0001", "DEZ9999", "DEZ3505"]
    assert options["DEZ9999"] == "München · 80331 · 185 km"

    result = await _submit(hass, result, {"stations": ["DEZ3505", "DEZ9999"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"station_ids": ["DEZ3505", "DEZ9999"]}


async def test_station_without_coordinates_is_offered_last(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    fixed_payload: dict[str, Any],
) -> None:
    fixed_payload["features"][0]["geometry"] = None
    aioclient_mock.get(API_BASE_URL, json=fixed_payload)
    options = _options(await _open(hass, "name"))

    assert list(options)[-1] == "DEZ3505"
    assert options["DEZ3505"] == "Schwei (Stadland) · 26434"


@pytest.mark.parametrize(
    ("postal_code", "prefix"), [("80331", "80331"), (" 8 ", "8"), ("80999", "80")]
)
async def test_postal_code_falls_back_to_the_longest_match(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    postal_code: str,
    prefix: str,
) -> None:
    result = await _open(hass, "postal_code")
    result = await _submit(hass, result, {"postal_code": postal_code})

    assert result["step_id"] == "postal_code_preview"
    assert result["description_placeholders"] == {
        "postal_code": postal_code.strip(),
        "prefix": prefix,
        "count": "1",
    }
    assert _suggested(result, "stations") == ["DEZ9999"]

    result = await _submit(hass, result, {"stations": ["DEZ9999"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"station_ids": ["DEZ9999"]}


@pytest.mark.parametrize(
    ("postal_code", "error"),
    [
        ("", "invalid_postal_code"),
        ("abc", "invalid_postal_code"),
        ("8033a", "invalid_postal_code"),
        ("803311", "invalid_postal_code"),
        ("5", "no_stations_found"),
    ],
)
async def test_rejects_unusable_postal_code_and_recovers(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    postal_code: str,
    error: str,
) -> None:
    result = await _open(hass, "postal_code")
    result = await _submit(hass, result, {"postal_code": postal_code})
    assert result["step_id"] == "postal_code"
    assert result["errors"] == {"postal_code": error}

    result = await _submit(hass, result, {"postal_code": "80331"})
    assert result["step_id"] == "postal_code_preview"


@pytest.mark.parametrize(
    ("search", "to_preview", "empty_selection"),
    [
        (
            "radius",
            {"location": BETWEEN_DRESDEN_AND_MUNICH, "radius": 250},
            {"radius": 250, "stations": []},
        ),
        ("postal_code", {"postal_code": "8"}, {}),
        ("name", None, {}),
    ],
)
async def test_requires_a_station(
    hass: HomeAssistant,
    mock_api: AiohttpClientMocker,
    search: str,
    to_preview: dict[str, Any] | None,
    empty_selection: dict[str, Any],
) -> None:
    result = await _open(hass, search)
    if to_preview is not None:
        result = await _submit(hass, result, to_preview)
    result = await _submit(hass, result, empty_selection)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"stations": "no_station_selected"}


async def test_all_stations_need_a_confirmation(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
) -> None:
    result = await _open(hass, "all")
    assert result["type"] is FlowResultType.FORM
    assert result["description_placeholders"] == {"count": "3"}

    result = await _submit(hass, result, {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"station_ids": None}


@pytest.mark.parametrize(
    "response", [{"status": 500}, {"json": {"type": "FeatureCollection"}}]
)
async def test_aborts_without_station_list(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, response: dict[str, Any]
) -> None:
    aioclient_mock.get(API_BASE_URL, **response)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_allows_only_one_entry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"
