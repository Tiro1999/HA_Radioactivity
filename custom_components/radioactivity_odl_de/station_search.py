"""Find measuring stations by distance or postal code."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from homeassistant.util.location import distance

from .api import Measurement


@dataclass(frozen=True, slots=True)
class NearbyStation:
    """A station and its distance from a point; None without coordinates."""

    measurement: Measurement
    distance_km: float | None


def sort_by_distance(
    measurements: Iterable[Measurement], latitude: float, longitude: float
) -> list[NearbyStation]:
    """Return the stations, nearest first and those without coordinates last."""
    stations = [
        NearbyStation(measurement, _distance_km(measurement, latitude, longitude))
        for measurement in measurements
    ]
    return sorted(
        stations,
        key=lambda station: (
            station.distance_km is None,
            station.distance_km or 0.0,
            station.measurement.name,
        ),
    )


def within_radius(
    stations: Iterable[NearbyStation], radius_km: float
) -> list[NearbyStation]:
    """Keep the stations that are at most radius_km away."""
    return [
        station
        for station in stations
        if station.distance_km is not None and station.distance_km <= radius_km
    ]


def find_by_postal_code(
    measurements: Iterable[Measurement], postal_code: str
) -> tuple[str, list[Measurement]]:
    """Shorten the postal code until stations match; return the prefix and them."""
    candidates = list(measurements)
    for length in range(len(postal_code), 0, -1):
        prefix = postal_code[:length]
        matches = [
            measurement
            for measurement in candidates
            if measurement.postal_code.startswith(prefix)
        ]
        if matches:
            return prefix, matches
    return "", []


def _distance_km(
    measurement: Measurement, latitude: float, longitude: float
) -> float | None:
    if measurement.latitude is None or measurement.longitude is None:
        return None
    meters = distance(latitude, longitude, measurement.latitude, measurement.longitude)
    return None if meters is None else meters / 1000
