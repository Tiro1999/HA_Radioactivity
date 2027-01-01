"""Unit tests for the API parsing and filtering layer."""

from __future__ import annotations

from custom_components.radioactivity_odl_de.api import (
    filter_by_name,
    filter_by_postal_code,
    parse_measurements,
)


def test_parse_measurements_all_stations(fixed_payload):
    measurements = parse_measurements(fixed_payload)

    assert set(measurements) == {"DEZ3505", "DEZ0001", "DEZ9999"}


def test_parse_measurements_values(fixed_payload):
    measurements = parse_measurements(fixed_payload)

    schwei = measurements["DEZ3505"]
    assert schwei.name == "Schwei (Stadland)"
    assert schwei.postal_code == "26434"
    assert schwei.value == 0.087
    assert schwei.unit == "µSv/h"
    assert schwei.site_status == 1
    assert schwei.longitude == 8.5
    assert schwei.latitude == 53.6
    assert schwei.end_measure is not None
    assert schwei.end_measure.utcoffset() is not None  # timezone-aware


def test_parse_measurements_missing_value(fixed_payload):
    measurements = parse_measurements(fixed_payload)

    dresden = measurements["DEZ0001"]
    assert dresden.value is None
    assert dresden.end_measure is None


def test_filter_by_postal_code(fixed_payload):
    measurements = parse_measurements(fixed_payload)

    filtered = filter_by_postal_code(measurements, "0")
    assert set(filtered) == {"DEZ0001"}

    filtered = filter_by_postal_code(measurements, "264")
    assert set(filtered) == {"DEZ3505"}


def test_filter_by_postal_code_empty_prefix_keeps_all(fixed_payload):
    measurements = parse_measurements(fixed_payload)
    assert filter_by_postal_code(measurements, "") == measurements


def test_filter_by_name(fixed_payload):
    measurements = parse_measurements(fixed_payload)

    filtered = filter_by_name(measurements, "münchen")
    assert set(filtered) == {"DEZ9999"}

    filtered = filter_by_name(measurements, "sCHWei")
    assert set(filtered) == {"DEZ3505"}


def test_filter_by_name_no_match(fixed_payload):
    measurements = parse_measurements(fixed_payload)
    assert filter_by_name(measurements, "there-is-no-such-station") == {}


def test_parse_payload_without_features():
    assert parse_measurements({"type": "FeatureCollection", "features": []}) == {}


def test_parse_payload_ignores_feature_without_id():
    payload = {"features": [{"type": "Feature", "properties": {"name": "x"}}]}
    assert parse_measurements(payload) == {}