"""Tests for the station search."""

from __future__ import annotations

import pytest

from custom_components.radioactivity_odl_de.api import parse_measurements
from custom_components.radioactivity_odl_de.station_search import (
    find_by_postal_code,
    sort_by_distance,
    within_radius,
)


def test_sort_by_distance(fixed_payload) -> None:
    fixed_payload["features"][0]["geometry"] = None
    measurements = parse_measurements(fixed_payload).values()

    # Measured from the station München.
    stations = sort_by_distance(measurements, 48.1, 11.5)

    assert [station.measurement.name for station in stations] == [
        "München",
        "Dresden",
        "Schwei (Stadland)",
    ]
    assert stations[0].distance_km == 0
    assert stations[1].distance_km == pytest.approx(360, abs=5)
    assert stations[2].distance_km is None


def test_within_radius_includes_the_limit(fixed_payload) -> None:
    stations = sort_by_distance(parse_measurements(fixed_payload).values(), 48.1, 11.5)
    limit = stations[1].distance_km

    assert within_radius(stations, limit) == stations[:2]
    assert within_radius(stations, limit - 0.1) == stations[:1]


@pytest.mark.parametrize(
    ("postal_code", "prefix", "names"),
    [
        ("01067", "01067", ["Dresden"]),
        ("26999", "26", ["Schwei (Stadland)"]),
        ("5", "", []),
    ],
)
def test_find_by_postal_code(
    fixed_payload, postal_code: str, prefix: str, names: list[str]
) -> None:
    found_prefix, matches = find_by_postal_code(
        parse_measurements(fixed_payload).values(), postal_code
    )

    assert found_prefix == prefix
    assert [measurement.name for measurement in matches] == names
