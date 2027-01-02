<p align="center">
  <img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/custom_components/radioactivity_odl_de/brand/icon@2x.png" width="128" alt="Radioactivity ODL DE icon">
</p>

<h1 align="center">Radioactivity ODL DE</h1>

<p align="center">
  Live radiation monitoring data for <b>Germany</b> in Home Assistant
</p>

<p align="center">
  <a href="https://odlinfo.bfs.de"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fwww.imis.bfs.de%2Fogc%2Fopendata%2Fows%3Fservice%3DWFS%26version%3D1.0.0%26request%3DGetFeature%26typeName%3Dopendata%3Aodlinfo_odl_1h_latest%26outputFormat%3Dapplication%2Fjson%26maxFeatures%3D1&amp;query=%24.totalFeatures&amp;label=BfS%20stations&amp;color=yellow" alt="Number of BfS stations"></a>
  <a href="https://github.com/Tiro1999/HA_Radioactivity/releases/latest"><img src="https://img.shields.io/github/v/release/Tiro1999/HA_Radioactivity" alt="Latest release"></a>
  <a href="https://github.com/Tiro1999/HA_Radioactivity/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Tiro1999/HA_Radioactivity/validate.yml?branch=main&amp;label=Validate" alt="Validate workflow status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Tiro1999/HA_Radioactivity" alt="License"></a>
</p>

This integration reads the official [ODL-Info service](https://odlinfo.bfs.de)
of the German Federal Office for Radiation Protection (Bundesamt für
Strahlenschutz, BfS). It covers the ambient dose rate (Ortsdosisleistung, ODL)
monitoring network with roughly 1,700 stations. The yellow badge shows how many
stations the service currently reports.

- Find stations nearby, by name or by postal code, or import all of them
- Dose rate in µSv/h and the status of each station
- Setup in the user interface, without an account, API key or YAML

<p align="center">
  <img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/documentation/res/Integration-servicesite-overview.png" width="800" alt="Station page with a dose rate of 0.113 µSv/h and the status In operation">
</p>

**Contents:** [Installation](#installation) ·
[Setup](#setup) ·
[Entities](#entities) ·
[Updates](#updates--versioning) ·
[Data source](#data-source--attribution) ·
[Support](#support)

## Installation

Requires Home Assistant 2026.11 or newer. Choose one of the two ways, then
continue with the [setup](#setup).

### Marketplace (HACS)

1. Open **Settings → Marketplace** and select **Add from link** in the
   upper-right corner. Home Assistant needs a connected GitHub account for
   repositories that are not in the catalog.
2. Enter `https://github.com/Tiro1999/HA_Radioactivity` and select **Add**.
3. Open **Radioactivity ODL DE** and download it.
4. Restart Home Assistant.

### Manual

1. Download the source code (zip) of the
   [latest release](https://github.com/Tiro1999/HA_Radioactivity/releases/latest) and unpack it.
2. Open the `config` folder of Home Assistant, for example with the
   **Samba share** app at `\\<IP address>\config`.
3. Copy the folder `custom_components/radioactivity_odl_de` into
   `config/custom_components`. Create `custom_components` if it does not exist.
   The result must look like this:

   ```
   config/
   └── custom_components/
       └── radioactivity_odl_de/
           ├── __init__.py
           ├── manifest.json
           └── …
   ```

4. Restart Home Assistant.

## Setup

The integration does not appear under "Discovered", you add it yourself. The
screenshots show the German user interface, the German labels are in brackets.

[![Add integration to My Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=radioactivity_odl_de)

The button takes you directly to step 3. To get there by hand, start with step 1.

### 1. Add an integration

Open **Settings → Devices & services** and select **Add integration**
(*Integration hinzufügen*) in the lower-right corner.

<img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/documentation/res/add-integration_config-integrations-dashboard.png" width="230" alt="Add integration button">

### 2. Find Radioactivity ODL DE

Search for `Radioactivity` and select **Radioactivity ODL DE**. If it is not in
the list, check that Home Assistant was restarted and reload the page with
Ctrl+F5.

<img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/documentation/res/find-the-integration.png" width="700" alt="Search results with Radioactivity ODL DE">

### 3. Choose your stations

First choose how you want to search:

| Search | What you do | Result |
| --- | --- | --- |
| Nearby stations (*Messstellen im Umkreis*) | Choose a location on the map and a radius of 10 to 250 km | Preview with the distance of each station |
| By name (*Nach Name*) | Type a town or postal code and pick one or more stations, your nearest ones are at the top | The stations you picked |
| By postal code (*Nach Postleitzahl*) | Enter a postal code or its first digits, e.g. `51` | Preview of the stations that match |
| All stations (*Alle Messstellen in Deutschland*) | Confirm | Every station, roughly 1,700 devices |

In the preview you uncheck the stations you do not need. If you change the
radius there and submit, the list is updated.

> [!TIP]
> Many postal codes have no station of their own. The search then shortens the
> postal code until it finds stations, e.g. `50667` → Cologne

Your selection is fixed: stations the BfS adds later only appear if you import
all stations. To change the selection, remove the integration and add it again.

### 4. Done

The integration now shows the number of imported stations. The screenshots show
the result for all stations.

<img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/documentation/res/Integration-entities-sum.png" width="325" alt="Integration card with 1678 services">

Select it to see the list of stations, and select a station to see its values.

<img src="https://raw.githubusercontent.com/Tiro1999/HA_Radioactivity/main/documentation/res/Integration-Overview.png" width="700" alt="List of imported stations">

## Entities

Each station provides the following entities:

| Entity | Description |
| --- | --- |
| Dose rate (*Dosisleistung*) | Ambient dose rate in µSv/h |
| Site status (*Stationsstatus*) | In operation, defect or test operation (diagnostic) |
| Last measurement time (*Letzter Messzeitpunkt*) | Time of the last measurement (disabled by default) |

## Polling interval

The integration polls the BfS ODL-Info service **every 60 minutes**. This is a
deliberate choice: the service provides one-hour values, so there is at most one
new value per station and hour. Polling more often would mainly put unnecessary
load on the public service, whose interface description states neither an update
interval nor a rate limit. A new value can therefore reach Home Assistant up to
an hour after the BfS has published it.

## Updates & versioning

Releases follow [Semantic Versioning](https://semver.org/), see
[CHANGELOG.md](CHANGELOG.md) for the release history.

- **Marketplace (HACS):** offers each new GitHub release as an update.
- **Manual:** replace the folder `radioactivity_odl_de` with the one from the
  new release.

Restart Home Assistant after the update to load the new code.

## Data source & attribution

- **Data source:** Bundesamt für Strahlenschutz (BfS), ODL-Info —
  https://odlinfo.bfs.de
- **License of the data:** Data License Germany — Attribution — version 2.0
  (dl-de/by-2.0), https://www.govdata.de/dl-de/by-2-0
- **License of this code:** MIT (see [LICENSE](LICENSE)). It does not cover the
  measurement data.

**Disclaimer:** The data is provided without warranty ("ohne Gewähr").
The authoritative source is ODL-Info of the BfS
(https://odlinfo.bfs.de). For official or safety-relevant use, always
consult the BfS directly.

## Roadmap (v2.0)

- Change the selected stations after setup.
- Optional 24 h timeseries history layer.
- Cosmic/terrestrial dose rate split.

## Development

The tests need Python 3.14:

```
pip install --group test --group lint
pytest
ruff check . && ruff format --check .
```

To publish a release, set the version in `manifest.json`, add it to
`CHANGELOG.md` and push the matching tag (e.g. `v1.0.0`). The **Release**
workflow then creates a draft release to review and publish on GitHub. Its notes
include the number of stations the BfS reports at that time.

## Support

- Issue tracker: https://github.com/Tiro1999/HA_Radioactivity/issues
- Official data & map: https://odlinfo.bfs.de
