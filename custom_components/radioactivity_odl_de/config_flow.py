"""Config flow for the Radioactivity ODL DE integration.

The menu leads to one search each. Radius and postal code show their result in
a preview step, where stations can be deselected.
"""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import (
    CONF_LATITUDE,
    CONF_LOCATION,
    CONF_LONGITUDE,
    CONF_RADIUS,
    UnitOfLength,
)
from homeassistant.helpers import selector

from .api import Measurement, OdlInfoApiClient, OdlInfoApiError
from .const import (
    CONF_POSTAL_CODE,
    CONF_STATION_IDS,
    CONF_STATIONS,
    DEFAULT_RADIUS_KM,
    DOMAIN,
    MAX_RADIUS_KM,
    MIN_RADIUS_KM,
    RADIUS_STEP_KM,
)
from .station_search import (
    NearbyStation,
    find_by_postal_code,
    sort_by_distance,
    within_radius,
)

POSTAL_CODE_PATTERN = re.compile(r"[0-9]{1,5}")

RADIUS_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=MIN_RADIUS_KM,
        max=MAX_RADIUS_KM,
        step=RADIUS_STEP_KM,
        unit_of_measurement=UnitOfLength.KILOMETERS,
        mode=selector.NumberSelectorMode.SLIDER,
    )
)
RADIUS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_LOCATION): selector.LocationSelector(),
        vol.Required(CONF_RADIUS): RADIUS_SELECTOR,
    }
)
POSTAL_CODE_SCHEMA = vol.Schema(
    {vol.Required(CONF_POSTAL_CODE): selector.TextSelector()}
)


def _label(station: NearbyStation, *, with_postal_code: bool) -> str:
    """Return e.g. 'Dresden · 01067 · 12 km'."""
    parts = [station.measurement.name or station.measurement.station_id]
    if with_postal_code:
        parts.append(station.measurement.postal_code)
    if station.distance_km is not None:
        parts.append(f"{station.distance_km:.0f} {UnitOfLength.KILOMETERS}")
    return " · ".join(parts)


def _station_ids(stations: list[NearbyStation]) -> list[str]:
    return [station.measurement.station_id for station in stations]


def _stations_field(
    stations: list[NearbyStation],
    mode: selector.SelectSelectorMode,
    *,
    with_postal_code: bool,
) -> dict[vol.Marker, selector.SelectSelector]:
    """Return the form field that offers the given stations.

    It is optional, so that an empty selection reaches the flow and gets its
    own error message.
    """
    return {
        vol.Optional(CONF_STATIONS): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(
                        value=station.measurement.station_id,
                        label=_label(station, with_postal_code=with_postal_code),
                    )
                    for station in stations
                ],
                multiple=True,
                mode=mode,
            )
        )
    }


class RadioactivityOdlDeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Radioactivity ODL DE."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._measurements: list[Measurement] = []
        self._nearby: list[NearbyStation] = []
        self._found: list[NearbyStation] = []
        self._radius_km: float = DEFAULT_RADIUS_KM
        self._postal_code: str = ""
        self._prefix: str = ""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Load the station list and let the user choose a search."""
        try:
            measurements = await OdlInfoApiClient(
                self.hass
            ).async_get_latest_measurements()
        except OdlInfoApiError:
            return self.async_abort(reason="cannot_connect")
        if not measurements:
            return self.async_abort(reason="cannot_connect")

        self._measurements = list(measurements.values())
        return self.async_show_menu(
            step_id="user", menu_options=["radius", "name", "postal_code", "all"]
        )

    async def async_step_radius(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a location and a radius."""
        if user_input is None:
            return self._show_radius_form(
                {
                    CONF_LOCATION: {
                        CONF_LATITUDE: self.hass.config.latitude,
                        CONF_LONGITUDE: self.hass.config.longitude,
                    },
                    CONF_RADIUS: DEFAULT_RADIUS_KM,
                }
            )

        location = user_input[CONF_LOCATION]
        self._nearby = sort_by_distance(
            self._measurements, location[CONF_LATITUDE], location[CONF_LONGITUDE]
        )
        if not self._search_radius(user_input[CONF_RADIUS]):
            return self._show_radius_form(
                user_input, {CONF_RADIUS: "no_stations_in_radius"}
            )
        return self._show_radius_preview(_station_ids(self._found))

    async def async_step_radius_preview(
        self, user_input: dict[str, Any]
    ) -> ConfigFlowResult:
        """Create the entry, or search again if the radius was changed."""
        selected = user_input.get(CONF_STATIONS, [])
        radius_km = user_input[CONF_RADIUS]
        if radius_km != self._radius_km:
            if not self._search_radius(radius_km):
                return self._show_radius_preview(
                    selected, {CONF_RADIUS: "no_stations_in_radius"}
                )
            return self._show_radius_preview(_station_ids(self._found))
        if not selected:
            return self._show_radius_preview([], {CONF_STATIONS: "no_station_selected"})
        return self._create_entry(selected)

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick stations from the searchable list of all stations."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if selected := user_input.get(CONF_STATIONS):
                return self._create_entry(selected)
            errors[CONF_STATIONS] = "no_station_selected"

        return self.async_show_form(
            step_id="name",
            data_schema=vol.Schema(
                _stations_field(
                    self._sort_from_home(self._measurements),
                    selector.SelectSelectorMode.DROPDOWN,
                    with_postal_code=True,
                )
            ),
            errors=errors,
        )

    async def async_step_postal_code(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a postal code."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._postal_code = user_input[CONF_POSTAL_CODE].strip()
            if POSTAL_CODE_PATTERN.fullmatch(self._postal_code):
                self._prefix, matches = find_by_postal_code(
                    self._measurements, self._postal_code
                )
                if matches:
                    self._found = self._sort_from_home(matches)
                    return self._show_postal_code_preview(_station_ids(self._found))
                errors[CONF_POSTAL_CODE] = "no_stations_found"
            else:
                errors[CONF_POSTAL_CODE] = "invalid_postal_code"

        return self.async_show_form(
            step_id="postal_code",
            data_schema=self.add_suggested_values_to_schema(
                POSTAL_CODE_SCHEMA, user_input
            ),
            errors=errors,
        )

    async def async_step_postal_code_preview(
        self, user_input: dict[str, Any]
    ) -> ConfigFlowResult:
        """Create the entry from the selected stations."""
        if selected := user_input.get(CONF_STATIONS):
            return self._create_entry(selected)
        return self._show_postal_code_preview(
            [], {CONF_STATIONS: "no_station_selected"}
        )

    async def async_step_all(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm the import of all stations."""
        if user_input is not None:
            return self._create_entry(None)
        return self.async_show_form(
            step_id="all",
            description_placeholders={"count": str(len(self._measurements))},
        )

    def _sort_from_home(self, measurements: list[Measurement]) -> list[NearbyStation]:
        """Sort by the distance from the home location of Home Assistant."""
        return sort_by_distance(
            measurements, self.hass.config.latitude, self.hass.config.longitude
        )

    def _search_radius(self, radius_km: float) -> bool:
        """Store radius and result if there are stations within the radius."""
        if not (found := within_radius(self._nearby, radius_km)):
            return False
        self._radius_km = radius_km
        self._found = found
        return True

    def _show_radius_form(
        self, values: dict[str, Any], errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_form(
            step_id="radius",
            data_schema=self.add_suggested_values_to_schema(RADIUS_SCHEMA, values),
            errors=errors,
            description_placeholders=self._nearest_placeholder(),
        )

    def _show_radius_preview(
        self, selected: list[str], errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        schema = vol.Schema(
            {
                vol.Required(CONF_RADIUS): RADIUS_SELECTOR,
                **_stations_field(
                    self._found,
                    selector.SelectSelectorMode.LIST,
                    with_postal_code=False,
                ),
            }
        )
        return self.async_show_form(
            step_id="radius_preview",
            data_schema=self.add_suggested_values_to_schema(
                schema, {CONF_RADIUS: self._radius_km, CONF_STATIONS: selected}
            ),
            errors=errors,
            description_placeholders={
                "count": str(len(self._found)),
                **self._nearest_placeholder(),
            },
        )

    def _show_postal_code_preview(
        self, selected: list[str], errors: dict[str, str] | None = None
    ) -> ConfigFlowResult:
        schema = vol.Schema(
            _stations_field(
                self._found, selector.SelectSelectorMode.LIST, with_postal_code=True
            )
        )
        return self.async_show_form(
            step_id="postal_code_preview",
            data_schema=self.add_suggested_values_to_schema(
                schema, {CONF_STATIONS: selected}
            ),
            errors=errors,
            description_placeholders={
                "postal_code": self._postal_code,
                "prefix": self._prefix,
                "count": str(len(self._found)),
            },
        )

    def _nearest_placeholder(self) -> dict[str, str]:
        """Return the nearest station for the error 'no_stations_in_radius'."""
        if not self._nearby:
            return {}
        return {"nearest": _label(self._nearby[0], with_postal_code=False)}

    def _create_entry(self, station_ids: list[str] | None) -> ConfigFlowResult:
        """Create the entry; None selects all stations."""
        return self.async_create_entry(
            title="Radioactivity ODL DE", data={CONF_STATION_IDS: station_ids}
        )
