"""Data update coordinator for the Radioactivity ODL DE integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import Measurement, OdlInfoApiClient, OdlInfoApiError
from .const import CONF_STATION_IDS, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type RadioactivityConfigEntry = ConfigEntry[RadioactivityDataUpdateCoordinator]


class RadioactivityDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Measurement]]):
    """Fetches the latest ODL-Info dose rate values of the selected stations."""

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
        self._station_ids: list[str] | None = entry.data[CONF_STATION_IDS]

    async def _async_update_data(self) -> dict[str, Measurement]:
        """Fetch all measurements and keep those of the selected stations."""
        try:
            measurements = await self._client.async_get_latest_measurements()
        except OdlInfoApiError as err:
            raise UpdateFailed(f"Error fetching ODL-Info data: {err}") from err
        if self._station_ids is None:
            selected = measurements
        else:
            selected = {
                station_id: measurements[station_id]
                for station_id in self._station_ids
                if station_id in measurements
            }
        _LOGGER.debug(
            "Fetched %d measurements, %d selected", len(measurements), len(selected)
        )
        return selected
