"""Async Python client for electricitymaps.com."""

from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus
import logging
import socket
from typing import TYPE_CHECKING, Any, Self

from aiohttp import ClientError, ClientSession, hdrs
import orjson

from .const import ApiEndpoints
from .exceptions import (
    ElectricityMapsConnectionError,
    ElectricityMapsConnectionTimeoutError,
    ElectricityMapsError,
    ElectricityMapsInvalidLocationError,
    ElectricityMapsInvalidTokenError,
    ElectricityMapsLocationNotCoveredError,
    ElectricityMapsNotLicensedError,
    ElectricityMapsRateLimitError,
    ElectricityMapsServerError,
    ElectricityMapsZoneNotFoundError,
)
from .models import (
    CarbonIntensityHistory,
    HomeAssistantCarbonIntensityResponse,
    LatestCarbonIntensity,
    LatestPowerBreakdown,
    PowerBreakdownHistory,
    Zone,
    ZonesResponse,
)

if TYPE_CHECKING:
    from .request import BaseRequest, CoordinatesRequest, ZoneRequest

_LOGGER = logging.getLogger(__name__)

_ERROR_FOR_CODE: dict[str, type[ElectricityMapsError]] = {
    code: error
    for error in (
        ElectricityMapsInvalidLocationError,
        ElectricityMapsInvalidTokenError,
        ElectricityMapsLocationNotCoveredError,
        ElectricityMapsNotLicensedError,
        ElectricityMapsServerError,
        ElectricityMapsZoneNotFoundError,
    )
    for code in error.error_codes
}


def _error_for_status(status: int, *, from_api: bool) -> type[ElectricityMapsError]:
    """Return the error for a response without a known error code.

    A 401 or 403 only says something about the token when the API answered it:
    one from a proxy in front of the API, such as a firewall's block page, is a
    connection error like any other.
    """
    if from_api and status == HTTPStatus.UNAUTHORIZED:
        return ElectricityMapsInvalidTokenError
    if from_api and status == HTTPStatus.FORBIDDEN:
        return ElectricityMapsNotLicensedError
    if status == HTTPStatus.TOO_MANY_REQUESTS:
        return ElectricityMapsRateLimitError
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return ElectricityMapsServerError
    return ElectricityMapsConnectionError


def _parse_retry_after(value: str | None) -> int | None:
    """Return the `Retry-After` header in seconds, if it is given in seconds."""
    if value is None:
        return None
    try:
        return max(int(value), 0)
    except ValueError:
        return None


def _string_field(payload: dict[str, Any], key: str) -> str | None:
    """Return the field of an error body if it is a non-empty string."""
    value = payload.get(key)
    return value if isinstance(value, str) and value else None


def _error_from_response(
    status: int,
    body: str,
    retry_after: str | None,
) -> ElectricityMapsError:
    """Return the error for an API response with an HTTP error status.

    The API answers `{status: "error", code, message}` on `/v5/home-assistant`
    and `{error, message}` elsewhere, so only its errors are JSON objects;
    proxies in front of it answer HTML or plain text.
    """
    try:
        payload = orjson.loads(body)
    except orjson.JSONDecodeError:
        payload = None
    from_api = isinstance(payload, dict)
    if not from_api:
        payload = {}

    code = _string_field(payload, "code")
    error = _ERROR_FOR_CODE.get(code or "") or _error_for_status(
        status,
        from_api=from_api,
    )
    message = (
        _string_field(payload, "message")
        or _string_field(payload, "error")
        or error.default_message
        or f"Electricity Maps API answered with HTTP status {status}"
    )

    return error(
        message,
        status=status,
        code=code,
        retry_after=_parse_retry_after(retry_after),
    )


@dataclass(kw_only=True)
class ElectricityMaps:
    """ElectricityMaps API client."""

    token: str
    session: ClientSession | None = None

    _close_session: bool = False

    async def _get(
        self,
        *,
        url: str,
        request: BaseRequest | None = None,
        unauthenticated: bool = False,
    ) -> str:
        """Execute a GET request against the API."""
        if self.session is None:
            self.session = ClientSession()
            self._close_session = True

        headers = {} if unauthenticated else {"auth-token": self.token}

        _LOGGER.debug("Doing request: GET %s %s", url, str(request))

        params = {}
        if request:
            params = request.get_request_parameters()

        try:
            async with self.session.get(
                url,
                headers=headers,
                params=params,
                # Errors are parsed below, even on a session that raises for them
                raise_for_status=False,
            ) as response:
                # An error body only feeds the error message, so it must not
                # fail to decode
                response_text = await response.text(
                    errors="strict" if response.ok else "replace",
                )
        except TimeoutError as exception:
            msg = "Timeout occurred while connecting to the Electricity Maps API"
            raise ElectricityMapsConnectionTimeoutError(msg) from exception
        except (
            ClientError,
            socket.gaierror,
        ) as exception:
            msg = "Error occurred while communicating to the Electricity Maps API"
            raise ElectricityMapsConnectionError(msg) from exception

        _LOGGER.debug(
            "Got response with status %s and body: %s",
            response.status,
            response_text,
        )

        if not response.ok:
            raise _error_from_response(
                response.status,
                response_text,
                response.headers.get(hdrs.RETRY_AFTER),
            )

        return response_text

    async def carbon_intensity_for_home_assistant(
        self,
        request: CoordinatesRequest | ZoneRequest,
    ) -> HomeAssistantCarbonIntensityResponse:
        """Get carbon intensity."""
        result = await self._get(
            url=ApiEndpoints.CARBON_INTENSITY_HA,
            request=request,
        )
        return HomeAssistantCarbonIntensityResponse.from_json(result)

    async def latest_carbon_intensity(
        self,
        request: CoordinatesRequest | ZoneRequest,
    ) -> LatestCarbonIntensity:
        """Get latest carbon intensity."""
        result = await self._get(
            url=ApiEndpoints.LATEST_CARBON_INTENSITY,
            request=request,
        )
        return LatestCarbonIntensity.from_json(result)

    async def carbon_intensity_history(
        self,
        request: CoordinatesRequest | ZoneRequest,
    ) -> CarbonIntensityHistory:
        """Get carbon intensity history."""
        result = await self._get(
            url=ApiEndpoints.HISTORY_CARBON_INTENSITY,
            request=request,
        )
        return CarbonIntensityHistory.from_json(result)

    async def latest_power_breakdown(
        self,
        request: CoordinatesRequest | ZoneRequest,
    ) -> LatestPowerBreakdown:
        """Get latest power breakdown."""
        result = await self._get(
            url=ApiEndpoints.LATEST_POWER_BREAKDOWN,
            request=request,
        )
        return LatestPowerBreakdown.from_json(result)

    async def power_breakdown_history(
        self,
        request: CoordinatesRequest | ZoneRequest,
    ) -> PowerBreakdownHistory:
        """Get power breakdown history."""
        result = await self._get(
            url=ApiEndpoints.HISTORY_POWER_BREAKDOWN,
            request=request,
        )
        return PowerBreakdownHistory.from_json(result)

    async def zones(self) -> dict[str, Zone]:
        """Get a dict of zones where carbon intensity is available."""
        result = await self._get(url=ApiEndpoints.ZONES, unauthenticated=True)
        return ZonesResponse.from_json(result).zones

    async def close(self) -> None:
        """Close open client session."""
        if self.session and self._close_session:
            await self.session.close()

    async def __aenter__(self) -> Self:
        """Async enter."""
        return self

    async def __aexit__(self, *_exc_info: object) -> None:
        """Async exit."""
        await self.close()
