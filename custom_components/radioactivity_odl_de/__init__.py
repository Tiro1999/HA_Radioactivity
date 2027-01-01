"""The Radioactivity ODL DE integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import OdlInfoApiClient
from .const import CONF_FILTER_MODE, CONF_FILTER_VALUE, DOMAIN
from .coordinator import RadioactivityDataUpdateCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Radioactivity ODL DE from a config entry."""
    client = OdlInfoApiClient(hass)
    coordinator = RadioactivityDataUpdateCoordinator(
        hass,
        client,
        entry.data.get(CONF_FILTER_MODE, "all"),
        entry.data.get(CONF_FILTER_VALUE, ""),
    )

    # Fetch the first data set; raises ConfigEntryNotReady via UpdateFailed on error.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)