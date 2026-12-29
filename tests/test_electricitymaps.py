"""Tests for the electricitymaps.com client."""

import asyncio

import aiohttp
from aiointercept import CallbackResult, aiointercept
import orjson
import pytest
from syrupy.assertion import SnapshotAssertion

from aioelectricitymaps import (
    CoordinatesRequest,
    ElectricityMaps,
    ErrorCode,
    ZoneRequest,
)
from aioelectricitymaps.electricitymaps import _ERROR_FOR_CODE
from aioelectricitymaps.exceptions import (
    ElectricityMapsConnectionError,
    ElectricityMapsConnectionTimeoutError,
    ElectricityMapsError,
    ElectricityMapsInvalidLocationError,
    ElectricityMapsInvalidTokenError,
    ElectricityMapsLocationError,
    ElectricityMapsLocationNotCoveredError,
    ElectricityMapsNoDataError,
    ElectricityMapsNotLicensedError,
    ElectricityMapsRateLimitError,
    ElectricityMapsServerError,
    ElectricityMapsZoneNotFoundError,
)

from . import load_fixture

HOME_ASSISTANT_URL = "https://api.electricitymaps.com/v5/home-assistant?zone=DE"


@pytest.mark.usefixtures("mock_response")
async def test_json_request_without_session(snapshot: SnapshotAssertion) -> None:
    """Test JSON response is handled correctly without given session."""
    async with ElectricityMaps(token="abc123") as em:
        assert (
            await em.carbon_intensity_for_home_assistant(ZoneRequest("DE")) == snapshot
        )
        assert em.session is not None

    assert em.session.closed


@pytest.mark.usefixtures("mock_response")
async def test_carbon_intensity_by_coordinates(
    electricitymaps_client: ElectricityMaps,
    snapshot: SnapshotAssertion,
) -> None:
    """Test carbon_intentsity_by_coordinates with given session."""
    assert (
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            CoordinatesRequest(
                lat="53.1357012",
                lon="8.2024685",
            ),
        )
        == snapshot
    )


async def test_zones_request(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    snapshot: SnapshotAssertion,
) -> None:
    """Test zones request."""
    responses.get(
        "https://api.electricitymaps.com/v3/zones",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("zones.json"),
    )
    assert await electricitymaps_client.zones() == snapshot


async def test_timeout(responses: aiointercept) -> None:
    """Test request timeout."""

    async def slow_response(*_args: object, **_kwargs: object) -> CallbackResult:
        await asyncio.sleep(1)
        return CallbackResult(status=200)

    responses.get(HOME_ASSISTANT_URL, callback=slow_response)
    async with (
        aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=0.1)) as session,
        ElectricityMaps(token="abc123", session=session) as em,
    ):
        with pytest.raises(ElectricityMapsConnectionTimeoutError):
            await em.carbon_intensity_for_home_assistant(ZoneRequest("DE"))


async def test_connection_error(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
) -> None:
    """Test a failed connection raises a connection error without a status."""
    responses.get(HOME_ASSISTANT_URL, exception=True)
    with pytest.raises(ElectricityMapsConnectionError) as exc_info:
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            ZoneRequest("DE"),
        )
    assert exc_info.value.status is None
    assert exc_info.value.retry_after is None


@pytest.mark.parametrize(
    ("filename", "expected_exception"),
    [
        ("no-data-response.json", ElectricityMapsNoDataError),
        ("unknown-response.json", ElectricityMapsError),
    ],
)
async def test_not_ok_responses(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    filename: str,
    expected_exception: type[Exception],
) -> None:
    """Test not-ok responses."""
    responses.get(
        HOME_ASSISTANT_URL,
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture(filename),
    )
    with pytest.raises(expected_exception):
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            ZoneRequest("DE"),
        )


@pytest.mark.parametrize(
    ("status", "code", "retry_after", "expected_exception"),
    [
        (400, "invalid_location", None, ElectricityMapsInvalidLocationError),
        (401, "api_key_missing", None, ElectricityMapsInvalidTokenError),
        (401, "api_key_not_found", None, ElectricityMapsInvalidTokenError),
        (401, "api_key_revoked", None, ElectricityMapsInvalidTokenError),
        (403, "not_licensed", None, ElectricityMapsNotLicensedError),
        (404, "location_not_covered", None, ElectricityMapsLocationNotCoveredError),
        (404, "zone_not_found", None, ElectricityMapsZoneNotFoundError),
        (500, "internal_error", 60, ElectricityMapsServerError),
        (503, "service_unavailable", 60, ElectricityMapsServerError),
    ],
)
async def test_home_assistant_errors(
    *,
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    status: int,
    code: str,
    retry_after: int | None,
    expected_exception: type[ElectricityMapsError],
) -> None:
    """Test every error code of `/v5/home-assistant` raises its own error."""
    message = f"Message for {code}"
    headers = {"Content-Type": "application/json"}
    if retry_after:
        headers["Retry-After"] = str(retry_after)
    responses.get(
        HOME_ASSISTANT_URL,
        status=status,
        headers=headers,
        body=orjson.dumps({"status": "error", "code": code, "message": message}),
    )
    with pytest.raises(expected_exception) as exc_info:
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            ZoneRequest("DE"),
        )
    assert exc_info.type is expected_exception
    assert exc_info.value.status == status
    assert exc_info.value.code == code
    assert exc_info.value.retry_after == retry_after
    assert str(exc_info.value) == message


JSON = {"Content-Type": "application/json"}


@pytest.mark.parametrize(
    (
        "status",
        "headers",
        "body",
        "expected_exception",
        "expected_code",
        "expected_retry_after",
        "expected_message",
    ),
    [
        pytest.param(
            401,
            JSON,
            "{}",
            ElectricityMapsInvalidTokenError,
            None,
            None,
            "The given token is invalid",
            id="401 from the API without a message",
        ),
        pytest.param(
            401,
            JSON,
            "",
            ElectricityMapsConnectionError,
            None,
            None,
            "Electricity Maps API answered with HTTP status 401",
            id="401 without body",
        ),
        pytest.param(
            403,
            {"Content-Type": "text/html"},
            "<html><body>Sorry, you have been blocked</body></html>",
            ElectricityMapsConnectionError,
            None,
            None,
            "Electricity Maps API answered with HTTP status 403",
            id="403 block page in front of the API",
        ),
        pytest.param(
            403,
            JSON,
            '{"error": "Not authorized for zone DE"}',
            ElectricityMapsNotLicensedError,
            None,
            None,
            "Not authorized for zone DE",
            id="403 from the API without a code",
        ),
        pytest.param(
            429,
            {**JSON, "Retry-After": "330"},
            '{"error": "Too many requests", "message": "Retry later"}',
            ElectricityMapsRateLimitError,
            None,
            330,
            "Retry later",
            id="429 rate limit",
        ),
        pytest.param(
            500,
            JSON,
            "Boooom!",
            ElectricityMapsServerError,
            None,
            None,
            "Electricity Maps API answered with HTTP status 500",
            id="500 not JSON",
        ),
        pytest.param(
            502,
            # Only seconds are supported, so an HTTP date is ignored
            {
                "Content-Type": "text/html",
                "Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT",
            },
            "<html><body>Bad gateway</body></html>",
            ElectricityMapsServerError,
            None,
            None,
            "Electricity Maps API answered with HTTP status 502",
            id="502 HTML",
        ),
        pytest.param(
            400,
            JSON,
            '["not", "an", "object"]',
            ElectricityMapsConnectionError,
            None,
            None,
            "Electricity Maps API answered with HTTP status 400",
            id="400 not an object",
        ),
        pytest.param(
            404,
            JSON,
            '{"status": "error", "code": "a_future_code", "message": "Gone"}',
            ElectricityMapsConnectionError,
            "a_future_code",
            None,
            "Gone",
            id="404 unknown code",
        ),
    ],
)
async def test_errors_without_known_code(
    *,
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    status: int,
    headers: dict[str, str],
    body: str,
    expected_exception: type[ElectricityMapsError],
    expected_code: str | None,
    expected_retry_after: int | None,
    expected_message: str,
) -> None:
    """Test errors without a known code fall back to their HTTP status."""
    responses.get(HOME_ASSISTANT_URL, status=status, headers=headers, body=body)
    with pytest.raises(expected_exception) as exc_info:
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            ZoneRequest("DE"),
        )
    assert exc_info.type is expected_exception
    assert exc_info.value.status == status
    assert exc_info.value.code == expected_code
    assert exc_info.value.retry_after == expected_retry_after
    assert str(exc_info.value) == expected_message


def test_exception_hierarchy() -> None:
    """Test which errors callers can catch together, and which they can't."""
    # A key without a license must not start a reauthentication
    assert not issubclass(
        ElectricityMapsNotLicensedError,
        ElectricityMapsInvalidTokenError,
    )
    assert not issubclass(
        ElectricityMapsNotLicensedError,
        ElectricityMapsConnectionError,
    )
    for location_error in (
        ElectricityMapsInvalidLocationError,
        ElectricityMapsLocationNotCoveredError,
        ElectricityMapsZoneNotFoundError,
    ):
        assert issubclass(location_error, ElectricityMapsLocationError)
    # Callers that catch connection errors keep catching these
    for transient_error in (ElectricityMapsRateLimitError, ElectricityMapsServerError):
        assert issubclass(transient_error, ElectricityMapsConnectionError)


def test_every_error_code_has_an_error() -> None:
    """Test every error code the API documents raises a specific error."""
    assert set(_ERROR_FOR_CODE) == set(ErrorCode)


async def test_session_raising_for_status(responses: aiointercept) -> None:
    """Test errors are parsed on a session that raises for error statuses."""
    responses.get(
        HOME_ASSISTANT_URL,
        status=401,
        headers=JSON,
        body=orjson.dumps(
            {"status": "error", "code": "api_key_revoked", "message": "Revoked"},
        ),
    )
    async with (
        aiohttp.ClientSession(raise_for_status=True) as session,
        ElectricityMaps(token="abc123", session=session) as client,
    ):
        with pytest.raises(ElectricityMapsInvalidTokenError) as exc_info:
            await client.carbon_intensity_for_home_assistant(ZoneRequest("DE"))
    assert exc_info.value.status == 401
    assert exc_info.value.code == "api_key_revoked"


async def test_error_body_with_invalid_encoding(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
) -> None:
    """Test an error body that doesn't decode is still mapped by its status."""
    responses.get(
        HOME_ASSISTANT_URL,
        status=503,
        headers={"Content-Type": "text/html; charset=utf-8"},
        body=b"<html>\xff\xfe Service unavailable</html>",
    )
    with pytest.raises(ElectricityMapsServerError) as exc_info:
        await electricitymaps_client.carbon_intensity_for_home_assistant(
            ZoneRequest("DE"),
        )
    assert exc_info.value.status == 503
    assert str(exc_info.value) == "Electricity Maps API answered with HTTP status 503"


async def test_v3_endpoint_errors(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
) -> None:
    """Test errors of the v3 endpoints are mapped by their HTTP status."""
    responses.get(
        "https://api.electricitymaps.com/v3/carbon-intensity/latest?zone=DE",
        status=401,
        headers={"Content-Type": "application/json"},
        body='{"message": "Invalid auth-token"}',
    )
    with pytest.raises(ElectricityMapsInvalidTokenError, match="Invalid auth-token"):
        await electricitymaps_client.latest_carbon_intensity(ZoneRequest("DE"))


async def test_null_values(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
) -> None:
    """Test signals without a value deserialize to None."""
    responses.get(
        HOME_ASSISTANT_URL,
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("null-values-response.json"),
    )
    response = await electricitymaps_client.carbon_intensity_for_home_assistant(
        ZoneRequest("DE"),
    )
    assert response.data.carbon_intensity is None
    assert response.data.fossil_fuel_percentage is None


async def test_latest_power_breakdown(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    snapshot: SnapshotAssertion,
) -> None:
    """Test latest_power_breakdown."""
    responses.get(
        "https://api.electricitymaps.com/v3/power-breakdown/latest?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("latest_power_breakdown.json"),
    )
    assert (
        await electricitymaps_client.latest_power_breakdown(
            ZoneRequest("DE"),
        )
        == snapshot
    )


async def test_power_breakdown_history(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    snapshot: SnapshotAssertion,
) -> None:
    """Test power_breakdown_history."""
    responses.get(
        "https://api.electricitymaps.com/v3/power-breakdown/history?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("power_breakdown_history.json"),
    )
    assert (
        await electricitymaps_client.power_breakdown_history(
            ZoneRequest("DE"),
        )
        == snapshot
    )


async def test_latest_carbon_intensity(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    snapshot: SnapshotAssertion,
) -> None:
    """Test latest_power_breakdown."""
    responses.get(
        "https://api.electricitymaps.com/v3/carbon-intensity/latest?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("latest_carbon_intensity.json"),
    )
    assert (
        await electricitymaps_client.latest_carbon_intensity(
            ZoneRequest("DE"),
        )
        == snapshot
    )


async def test_carbon_intensity_history(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
    snapshot: SnapshotAssertion,
) -> None:
    """Test power_breakdown_history."""
    responses.get(
        "https://api.electricitymaps.com/v3/carbon-intensity/history?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("carbon_intensity_history.json"),
    )
    assert (
        await electricitymaps_client.carbon_intensity_history(
            ZoneRequest("DE"),
        )
        == snapshot
    )


async def test_null_estimation_method(
    electricitymaps_client: ElectricityMaps,
    responses: aiointercept,
) -> None:
    """Test a null estimationMethod deserializes to None, not 'None'."""
    responses.get(
        "https://api.electricitymaps.com/v3/carbon-intensity/history?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("carbon_intensity_history.json"),
    )
    responses.get(
        "https://api.electricitymaps.com/v3/power-breakdown/history?zone=DE",
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("power_breakdown_history.json"),
    )
    carbon_intensity = await electricitymaps_client.carbon_intensity_history(
        ZoneRequest("DE"),
    )
    power_breakdown = await electricitymaps_client.power_breakdown_history(
        ZoneRequest("DE"),
    )
    assert carbon_intensity.history[0].is_estimated is False
    assert carbon_intensity.history[0].estimation_method is None
    assert power_breakdown.history[0].is_estimated is False
    assert power_breakdown.history[0].estimation_method is None
