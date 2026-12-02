# aioelectricitymaps

[![GitHub Release][releases-shield]][releases]
[![Python Versions][python-versions-shield]][pypi]
![Project Stage][project-stage-shield]
![Project Maintenance][maintenance-shield]
[![License][license-shield]](LICENSE.md)

[![Build Status][build-shield]][build]
[![Code Coverage][codecov-shield]][codecov]

Asynchronous Python client for Electricity Maps.

## About

This package allows you to fetch data from electricitymaps.com.

## Installation

```bash
pip install aioelectricitymaps
```

## Usage

```python
import asyncio

from aioelectricitymaps import ElectricityMaps, ZoneRequest


async def main() -> None:
    """Run the example."""
    async with ElectricityMaps(token="abc123") as em:
        response = await em.latest_carbon_intensity(ZoneRequest("DE"))

        print(f"Carbon intensity in Germany: {response.carbon_intensity} gCO2eq/kWh")


if __name__ == "__main__":
    asyncio.run(main())
```

## Error handling

Every error derives from `ElectricityMapsError`. Errors raised for an API
response carry the HTTP `status`, the error `code` the API sent (if any) and
the `Retry-After` header in seconds as `retry_after` (if any). `str(error)` is
the message the API sent.

`carbon_intensity_for_home_assistant` calls `/v5/home-assistant`, which names
every error with a `code`:

| Exception                                | HTTP status | `code`                                                      |
| ---------------------------------------- | ----------- | ----------------------------------------------------------- |
| `ElectricityMapsInvalidLocationError`    | 400         | `invalid_location`                                          |
| `ElectricityMapsInvalidTokenError`       | 401         | `api_key_missing`, `api_key_not_found` or `api_key_revoked` |
| `ElectricityMapsNotLicensedError`        | 403         | `not_licensed`                                              |
| `ElectricityMapsLocationNotCoveredError` | 404         | `location_not_covered`                                      |
| `ElectricityMapsZoneNotFoundError`       | 404         | `zone_not_found`                                            |
| `ElectricityMapsRateLimitError`          | 429         | none                                                        |
| `ElectricityMapsServerError`             | 5xx         | `internal_error`, `service_unavailable` or none             |
| `ElectricityMapsNoDataError`             | 200         | none (the zone has no data)                                 |

- `ElectricityMapsNotLicensedError` is not an `ElectricityMapsInvalidTokenError`:
  the API key is valid but not licensed for the zone, so asking for a new key
  doesn't fix it.
- The three location errors derive from `ElectricityMapsLocationError`.
- `ElectricityMapsRateLimitError` and `ElectricityMapsServerError` derive from
  `ElectricityMapsConnectionError`, which is also raised when the API can't be
  reached; retry those after `retry_after` seconds. `retry_after` is `None`
  when the API couldn't be reached or didn't send a `Retry-After` in seconds,
  so fall back to your own delay or backoff then.

An error without a `code`, such as one from the other endpoints, which call
`/v3`, is mapped by its HTTP status. A 401 or 403 only raises
`ElectricityMapsInvalidTokenError` or `ElectricityMapsNotLicensedError` when the
API answered it with JSON. One from a proxy in front of the API, such as a
firewall's block page, raises `ElectricityMapsConnectionError`.

## Changelog & Releases

This repository keeps a change log using [GitHub's releases][releases]
functionality. The format of the log is based on
[Keep a Changelog][keepchangelog].

Releases are based on [Semantic Versioning][semver], and use the format
of `MAJOR.MINOR.PATCH`. In a nutshell, the version will be incremented
based on the following:

- `MAJOR`: Incompatible or major changes.
- `MINOR`: Backwards-compatible new features and enhancements.
- `PATCH`: Backwards-compatible bugfixes and package updates.

## Contributing

This is an active open-source project. I am always open to people who want to
use the code or contribute to it.

Thank you for being involved! :heart_eyes:

## Setting up development environment

This Python project is fully managed using the [uv][uv] package manager. But also relies on the use of NodeJS for certain checks during development.

You need at least:

- Python 3.11+
- [uv][uv-install]
- NodeJS 20+ (including NPM)

To install all packages, including all development requirements:

```bash
npm install
uv sync
```

As this repository uses [prek][prek], a fast drop-in replacement for [pre-commit][pre-commit], all changes
are linted and tested with each commit. You can run all checks and tests
manually, using the following command:

```bash
uv run prek run --all-files
```

To run just the Python tests:

```bash
uv run pytest
```

## Authors & contributors

The content is by [Jan-Philipp Benecke][jpbede].

For a full list of all authors and contributors,
check [the contributor's page][contributors].

## License

MIT License

Copyright (c) 2023-2025 Jan-Philipp Benecke

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

[build-shield]: https://github.com/jpbede/aioelectricitymaps/actions/workflows/release.yml/badge.svg
[build]: https://github.com/jpbede/aioelectricitymaps/actions
[codecov-shield]: https://codecov.io/gh/jpbede/aioelectricitymaps/branch/main/graph/badge.svg
[codecov]: https://codecov.io/gh/jpbede/aioelectricitymaps
[commits-shield]: https://img.shields.io/github/commit-activity/y/jpbede/aioelectricitymaps.svg
[commits]: https://github.com/jpbede/aioelectricitymaps/commits/main
[contributors]: https://github.com/jpbede/aioelectricitymaps/graphs/contributors
[jpbede]: https://github.com/jpbede
[keepchangelog]: http://keepachangelog.com/en/1.0.0/
[license-shield]: https://img.shields.io/github/license/jpbede/aioelectricitymaps.svg
[maintenance-shield]: https://img.shields.io/maintenance/yes/2025.svg
[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
[uv]: https://docs.astral.sh/uv/
[pre-commit]: https://pre-commit.com/
[prek]: https://prek.j178.dev/
[project-stage-shield]: https://img.shields.io/badge/project%20stage-stable-green.svg
[python-versions-shield]: https://img.shields.io/pypi/pyversions/aioelectricitymaps
[releases-shield]: https://img.shields.io/github/release/jpbede/aioelectricitymaps.svg
[releases]: https://github.com/jpbede/aioelectricitymaps/releases
[semver]: http://semver.org/spec/v2.0.0.html
[pypi]: https://pypi.org/project/aioelectricitymaps/
