"""Base entity for the Radioactivity ODL DE integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Measurement
from .const import DATA_SOURCE_NAME, DATA_SOURCE_URL, DOMAIN
from .coordinator import RadioactivityDataUpdateCoordinator


class RadioactivityEntity(CoordinatorEntity[RadioactivityDataUpdateCoordinator]):
    """Base class for all Radioactivity ODL DE entities."""

    _attr_has_entity_name = True
    _attr_attribution = f"Data: {DATA_SOURCE_NAME} (dl-de-by-2.0) – {DATA_SOURCE_URL}"

    def __init__(
        self,
        coordinator: RadioactivityDataUpdateCoordinator,
        measurement: Measurement,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._measurement = measurement
        self._attr_unique_id = f"{measurement.station_id}_{self.entity_description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, measurement.station_id)},
            name=measurement.name or measurement.station_id,
            manufacturer=DATA_SOURCE_NAME,
            configuration_url=DATA_SOURCE_URL,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        """Return False while the station is missing from the data."""
        return super().available and self.measurement is not None

    @property
    def measurement(self) -> Measurement | None:
        """Return the current measurement for this station, if available."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._measurement.station_id)
