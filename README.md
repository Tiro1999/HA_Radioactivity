# Radioactivity ODL DE

Home Assistant integration that brings live radiation monitoring data for
**Germany** into Home Assistant, based on the official
[ODL-Info service](https://odlinfo.bfs.de) of the German Federal Office for
Radiation Protection (Bundesamt für Strahlenschutz, BfS).

The integration covers the German ambient dose rate monitoring network
(Ortsdosisleistung, ODL) with roughly 1,700 measurement stations. During
setup you select which stations you want as entities — no configuration
file editing required.

## Data source & attribution

- **Data source:** Bundesamt für Strahlenschutz (BfS), ODL-Info —
  https://odlinfo.bfs.de
- **License of the data:** Data License Germany — Attribution — version 2.0
  (dl-de/by-2.0), https://www.govdata.de/dl-de/by-2-0
- **License of this code:** MIT (see [LICENSE](LICENSE))

**Disclaimer:** The data is provided without warranty ("ohne Gewähr").
The authoritative source is ODL-Info of the BfS
(https://odlinfo.bfs.de). For official or safety-relevant use, always
consult the BfS directly.

## Installation

### HACS (recommended)

1. In Home Assistant, open **HACS → Integrations**.
2. Click **Explore & Download Repositories**, search for
   **Radioactivity ODL DE**, and install it.
3. Restart Home Assistant.
4. Add the integration via **Settings → Devices & Services → Add
   Integration → "Radioactivity ODL DE"**.

### Manual

Copy `custom_components/radioactivity_odl_de` into your Home Assistant
`config/custom_components/` directory and restart Home Assistant.

## Configuration

The integration uses a single config entry. During setup you choose one of
three station filters:

| Filter mode      | Description                                                        |
| ---------------- | -------------------------------------------------------------------- |
| All stations     | Creates entities for every station in the network (~1,700).          |
| Postal code      | Keeps stations whose postal code (PLZ) starts with the given prefix. |
| Name search      | Keeps stations whose name contains the given search term.            |

Each station provides the following entities:

| Entity                    | Description                                        |
| ------------------------- | ---------------------------------------------------- |
| Dose rate                 | Ambient dose rate in µSv/h (measurement).           |
| Measurement timestamp      | Time of the last measurement (disabled by default). |
| Site status               | Operational status of the station (diagnostic).      |

## Polling interval

The integration polls the BfS ODL-Info service **every 60 minutes**. This is
a deliberate choice: the underlying dataset is updated hourly, and there is
no contractual rate-limit guarantee for the public interface. Polling more
frequently than the data updates would not provide fresher values and would
put unnecessary load on the public service.

## Updates & versioning

Releases follow [Semantic Versioning](https://semver.org/). The version
shown in HACS comes from the latest GitHub release tag. When a new release
is published, HACS offers the update like any other integration; after the
update, restart Home Assistant to load the new code.

See [CHANGELOG.md](CHANGELOG.md) for the release history.

## Roadmap (v2.0)

- Radius filter: select nearby stations via your Home Assistant home zone
  or manual coordinates (client-side Haversine distance).
- Options flow to change filters after setup.
- Optional 24 h timeseries history layer.
- Cosmic/terrestrial dose rate split.

## Support

- Issue tracker: https://github.com/Tiro1999/HA_Radioactivity/issues
- Official data & map: https://odlinfo.bfs.de