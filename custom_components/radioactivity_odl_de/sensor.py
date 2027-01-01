"""Sensor platform for the Radioactivity ODL DE integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Measurement
from .const import SITE_STATUS_STATES, UNIT_DOSERATE
from .coordinator import (
    RadioactivityConfigEntry,
    RadioactivityDataUpdateCoordinator,
)
from .entity import RadioactivityEntity


@dataclass(frozen=True, kw_only=True)
class OdlSensorEntityDescription(SensorEntityDescription):
    """Describe a Radioactivity ODL DE sensor."""

    value_fn: Callable[[Measurement], float | str | datetime | None]


def _dose_rate(measurement: Measurement) -> float | None:
    return measurement.value


def _last_measurement_time(measurement: Measurement) -> datetime | None:
    return measurement.end_measure


def _site_status(measurement: Measurement) -> str | None:
    if measurement.site_status is None:
        return None
    return SITE_STATUS_STATES.get(measurement.site_status)


SENSOR_DESCRIPTIONS: tuple[OdlSensorEntityDescription, ...] = (
    OdlSensorEntityDescription(
        key="dose_rate",
        translation_key="dose_rate",
        native_unit_of_measurement=UNIT_DOSERATE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
        icon="mdi:radioactive",
        value_fn=_dose_rate,
    ),
    OdlSensorEntityDescription(
        key="last_measurement_time",
        translation_key="last_measurement_time",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_registry_enabled_default=False,
        value_fn=_last_measurement_time,
    ),
    OdlSensorEntityDescription(
        key="site_status",
        translation_key="site_status",
        device_class=SensorDeviceClass.ENUM,
        options=list(SITE_STATUS_STATES.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:alert-circle-check-outline",
        value_fn=_site_status,
    ),
)


def _create_entities(
    coordinator: RadioactivityDataUpdateCoordinator,
    station_ids: list[str],
) -> list[RadioactivityEntity]:
    """Create the sensor set for the given stations."""
    entities: list[RadioactivityEntity] = []
    for station_id in station_ids:
        measurement = coordinator.data[station_id]
        for description in SENSOR_DESCRIPTIONS:
            entities.append(OdlStationSensor(coordinator, measurement, description))
    return entities


class OdlStationSensor(RadioactivityEntity, SensorEntity):
    """A single sensor entity bound to one measuring station."""

    entity_description: OdlSensorEntityDescription

    def __init__(
        self,
        coordinator: RadioactivityDataUpdateCoordinator,
        measurement: Measurement,
        description: OdlSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        self.entity_description = description
        super().__init__(coordinator, measurement)

    @property
    def native_value(self) -> float | str | datetime | None:
        """Return the state of the sensor."""
        measurement = self.measurement
        if measurement is None:
            return None
        return self.entity_description.value_fn(measurement)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RadioactivityConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors from a config entry."""
    coordinator = entry.runtime_data
    known_stations: set[str] = set()

    @callback
    def _async_add_new_stations() -> None:
        """Add entities for stations that appear in the data for the first time."""
        data = coordinator.data or {}
        new_stations = [sid for sid in data if sid not in known_stations]
        if not new_stations:
            return
        known_stations.update(new_stations)
        async_add_entities(_create_entities(coordinator, new_stations))

    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_stations))

    # First refresh happens during entry setup, so data is available here.
    _async_add_new_stations()
