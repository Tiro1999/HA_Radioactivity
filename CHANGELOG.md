# Changelog

All notable changes to this integration are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2027-01-01

### Added

- Initial release of the `radioactivity_odl_de` integration.
- Config flow with station selection:
  - filter by station name (search term, default),
  - filter by postal code (PLZ) prefix,
  - all stations (~1700),
  - the filter is checked against the live station list.
- Per station: dose rate sensor (µSv/h), last measurement time
  (disabled by default), site status (diagnostic).
- Automatic polling every 60 minutes (matches the one-hour values of the
  BfS ODL-Info service).
- German and English translations.
