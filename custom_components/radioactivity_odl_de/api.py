"""Client for the BfS ODL-Info open data interface.

Data source: Bundesamt für Strahlenschutz (BfS), ODL-Info
(https://ods.bfs.de/ODL/ODL-Info.htm), published under the
Datenlizenz Deutschland – Namensnennung 2.0 (dl-de-by-2.0).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_BASE_URL, LAYER_LATEST, REQUEST_TIMEOUT_SECONDS


class OdlInfoApiError(Exception):
    """Raised when the ODL-Info API cannot be reached or returns an error."""


@dataclass(frozen=True, slots=True)
class Measurement:
    """A single dose rate measurement at a German measuring station."""

    station_id: str
    kenn: str
    postal_code: str
    name: str
    site_status: int | None
    site_status_text: str | None
    height_above_sea: float | None
    start_measure: datetime | None
    end_measure: datetime | None
    value: float | None
    unit: str | None
    validated: int | None
    duration: float | None
    longitude: float | None
    latitude: float | None


def _parse_datetime(value: Any) -> datetime | None:
    """Parse an ISO 8601 timestamp (UTC) from the API payload."""
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _parse_float(value: Any) -> float | None:
    """Parse a float from the API payload, tolerating nulls and strings."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_int(value: Any) -> int | None:
    """Parse an int from the API payload, tolerating nulls and strings."""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_feature(feature: dict[str, Any]) -> Measurement | None:
    """Convert a GeoJSON Feature of the latest-values layer to a Measurement."""
    props = feature.get("properties") or {}
    station_id = props.get("id")
    if not station_id or not isinstance(station_id, str):
        return None

    longitude = None
    latitude = None
    geometry = feature.get("geometry") or {}
    if geometry.get("type") == "Point":
        coords = geometry.get("coordinates") or []
        if len(coords) >= 2:
            longitude = _parse_float(coords[0])
            latitude = _parse_float(coords[1])

    return Measurement(
        station_id=station_id,
        kenn=str(props.get("kenn") or ""),
        postal_code=str(props.get("plz") or ""),
        name=str(props.get("name") or ""),
        site_status=_parse_int(props.get("site_status")),
        site_status_text=props.get("site_status_text") if isinstance(
            props.get("site_status_text"), str
        ) else None,
        height_above_sea=_parse_float(props.get("height_above_sea")),
        start_measure=_parse_datetime(props.get("start_measure")),
        end_measure=_parse_datetime(props.get("end_measure")),
        value=_parse_float(props.get("value")),
        unit=props.get("unit") if isinstance(props.get("unit"), str) else None,
        validated=_parse_int(props.get("validated")),
        duration=_parse_float(props.get("duration")),
        longitude=longitude,
        latitude=latitude,
    )


def parse_measurements(payload: dict[str, Any]) -> dict[str, Measurement]:
    """Parse a GeoJSON FeatureCollection into a dict keyed by station id."""
    measurements: dict[str, Measurement] = {}
    for feature in payload.get("features") or []:
        if not isinstance(feature, dict):
            continue
        measurement = parse_feature(feature)
        if measurement is not None:
            measurements[measurement.station_id] = measurement
    return measurements


def filter_by_postal_code(
    measurements: dict[str, Measurement], prefix: str
) -> dict[str, Measurement]:
    """Keep measurements whose postal code starts with the given prefix."""
    prefix = prefix.strip()
    if not prefix:
        return measurements
    return {
        station_id: measurement
        for station_id, measurement in measurements.items()
        if measurement.postal_code.startswith(prefix)
    }


def filter_by_name(
    measurements: dict[str, Measurement], query: str
) -> dict[str, Measurement]:
    """Keep measurements whose station name contains the query (case-insensitive)."""
    query = query.strip().casefold()
    if not query:
        return measurements
    return {
        station_id: measurement
        for station_id, measurement in measurements.items()
        if query in measurement.name.casefold()
    }


class OdlInfoApiClient:
    """Fetches the latest dose rate values from the BfS ODL-Info interface."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the client with the shared HA aiohttp session."""
        self._session = async_get_clientsession(hass)

    async def async_get_latest_measurements(
        self,
    ) -> dict[str, Measurement]:
        """Return all current measurements keyed by station id."""
        params = {
            "service": "WFS",
            "version": "1.0.0",
            "request": "GetFeature",
            "typeName": LAYER_LATEST,
            "outputFormat": "application/json",
        }
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
        try:
            async with self._session.get(
                API_BASE_URL, params=params, timeout=timeout
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise OdlInfoApiError(
                        f"ODL-Info API returned HTTP {response.status}: {text[:200]}"
                    )
                payload = await response.json(content_type=None)
        except aiohttp.ClientError as err:
            raise OdlInfoApiError(f"Error connecting to ODL-Info API: {err}") from err

        if not isinstance(payload, dict):
            raise OdlInfoApiError("Unexpected response format from ODL-Info API")
        return parse_measurements(payload)