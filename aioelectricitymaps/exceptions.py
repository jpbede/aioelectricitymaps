"""Exceptions for ElectricityMaps."""

from __future__ import annotations

from typing import ClassVar

from .const import ErrorCode


class ElectricityMapsError(Exception):
    """Generic error occurred in ElectricityMaps package.

    Errors raised for an API response carry its HTTP `status`, the error `code`
    from the body (when the API sends one) and the `Retry-After` header in
    seconds as `retry_after` (when the API sends one).
    """

    # The error codes of API responses this error is raised for
    error_codes: ClassVar[frozenset[ErrorCode]] = frozenset()
    # The message for an API response that doesn't give one
    default_message: ClassVar[str | None] = None

    def __init__(
        self,
        message: str = "",
        *,
        status: int | None = None,
        code: str | None = None,
        retry_after: int | None = None,
    ) -> None:
        """Initialize the error."""
        super().__init__(message)
        self.status = status
        self.code = code
        self.retry_after = retry_after


class ElectricityMapsNoDataError(ElectricityMapsError):
    """There is no data available for the given location."""


class ElectricityMapsConnectionError(ElectricityMapsError):
    """Error occurred while communicating to the Electricity Maps API."""


class ElectricityMapsConnectionTimeoutError(ElectricityMapsError):
    """Timeout occurred while connecting to the Electricity Maps API."""


class ElectricityMapsRateLimitError(ElectricityMapsConnectionError):
    """The API key exceeded the rate limit; retry after `retry_after` seconds."""


class ElectricityMapsServerError(ElectricityMapsConnectionError):
    """The API failed or is temporarily unavailable; retry after `retry_after`."""

    error_codes = frozenset({ErrorCode.INTERNAL_ERROR, ErrorCode.SERVICE_UNAVAILABLE})


class ElectricityMapsInvalidTokenError(ElectricityMapsError):
    """Given token is missing, unknown or revoked."""

    error_codes = frozenset(
        {
            ErrorCode.API_KEY_MISSING,
            ErrorCode.API_KEY_NOT_FOUND,
            ErrorCode.API_KEY_REVOKED,
        },
    )
    default_message = "The given token is invalid"


class ElectricityMapsNotLicensedError(ElectricityMapsError):
    """Given token is valid, but not licensed for the requested zone.

    Not an `ElectricityMapsInvalidTokenError`: a new token does not fix it,
    activating the license for the zone does.
    """

    error_codes = frozenset({ErrorCode.NOT_LICENSED})


class ElectricityMapsLocationError(ElectricityMapsError):
    """The requested location can't be served."""


class ElectricityMapsInvalidLocationError(ElectricityMapsLocationError):
    """The request does not give a valid zone or valid coordinates."""

    error_codes = frozenset({ErrorCode.INVALID_LOCATION})


class ElectricityMapsLocationNotCoveredError(ElectricityMapsLocationError):
    """No zone covers the given coordinates."""

    error_codes = frozenset({ErrorCode.LOCATION_NOT_COVERED})


class ElectricityMapsZoneNotFoundError(ElectricityMapsLocationError):
    """The given zone does not exist."""

    error_codes = frozenset({ErrorCode.ZONE_NOT_FOUND})
