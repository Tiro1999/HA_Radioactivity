"""Data update coordinator for the Radioactivity ODL DE integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import (
    Measurement,
    OdlInfoApiClient,
    OdlInfoApiError,
    filter_by_name,
    filter_by_postal_code,
)
from .const import (
    CONF_FILTER_MODE,
    CONF_FILTER_VALUE,
    DOMAIN,
    FILTER_MODE_NAME,
    FILTER_MODE_PLZ_PREFIX,
    SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type RadioactivityConfigEntry = ConfigEntry[RadioactivityDataUpdateCoordinator]


def apply_filter(
    measurements: dict[str, Measurement], mode: str, value: str
) -> dict[str, Measurement]:
    """Apply the configured station filter to the measurement set."""
    if mode == FILTER_MODE_PLZ_PREFIX:
        return filter_by_postal_code(measurements, value)
    if mode == FILTER_MODE_NAME:
        return filter_by_name(measurements, value)
    return measurements


class RadioactivityDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Measurement]]):
    """Fetches the latest ODL-Info dose rate values and applies the station filter."""

    config_entry: RadioactivityConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: RadioactivityConfigEntry,
        client: OdlInfoApiClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
            always_update=True,
        )
        self._client = client
        self._filter_mode: str = entry.data[CONF_FILTER_MODE]
        self._filter_value: str = entry.data[CONF_FILTER_VALUE]

    async def _async_update_data(self) -> dict[str, Measurement]:
        """Fetch all measurements and filter them for this config entry."""
        try:
            measurements = await self._client.async_get_latest_measurements()
        except OdlInfoApiError as err:
            raise UpdateFailed(f"Error fetching ODL-Info data: {err}") from err
        filtered = apply_filter(measurements, self._filter_mode, self._filter_value)
        _LOGGER.debug(
            "Fetched %d measurements, %d after filter", len(measurements), len(filtered)
        )
        return filtered
