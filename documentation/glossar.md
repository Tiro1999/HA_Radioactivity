# Glossary

Binding names for code, comments and documentation.

| Term | Meaning | Name in the BfS API | Name in the code |
|---|---|---|---|
| ODL | *Ortsdosisleistung*, ambient dose rate in µSv/h | `value` | `dose_rate`, `Measurement.value` |
| Station | Measuring station (*Messstelle*) of the BfS | `id`, `name` | `station_id`, `name` |
| PLZ | German postal code | `plz` | `postal_code` |
| Prefix | First digits of a postal code for which stations exist | – | `prefix` |
| Site status | Operational status of a station (1, 2, 3) | `site_status` | `in_operation`, `defect`, `test_operation` |
| Measurement time | End of the one-hour measuring interval | `end_measure` | `last_measurement_time` |
| Selection | Stations chosen during setup, `None` for all stations | – | `station_ids` |
| Nearby station | Station with its distance from a location | – | `NearbyStation`, `distance_km` |
| Radius | Largest distance of a station from the location | – | `radius`, `radius_km` |
| BfS | *Bundesamt für Strahlenschutz*, the data provider | – | `DATA_SOURCE_NAME` |
