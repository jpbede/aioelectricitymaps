"""Constants for aioelectricitymaps."""

from enum import StrEnum

API_BASE_URL = "https://api.electricitymaps.com/v3"
API_V5_BASE_URL = "https://api.electricitymaps.com/v5"


class ApiEndpoints:
    """Class holding API endpoints."""

    # v5 names every error with a `code`, and keeps the v3 response body
    CARBON_INTENSITY_HA = API_V5_BASE_URL + "/home-assistant"
    ZONES = API_BASE_URL + "/zones"
    LATEST_CARBON_INTENSITY = API_BASE_URL + "/carbon-intensity/latest"
    HISTORY_CARBON_INTENSITY = API_BASE_URL + "/carbon-intensity/history"
    LATEST_POWER_BREAKDOWN = API_BASE_URL + "/power-breakdown/latest"
    HISTORY_POWER_BREAKDOWN = API_BASE_URL + "/power-breakdown/history"


class Status(StrEnum):
    """Enum for status."""

    OK = "ok"
    NO_DATA = "no-data"


class ErrorCode(StrEnum):
    """Error codes the API answers in `{status: "error", code, message}`."""

    INVALID_LOCATION = "invalid_location"
    LOCATION_NOT_COVERED = "location_not_covered"
    ZONE_NOT_FOUND = "zone_not_found"
    API_KEY_MISSING = "api_key_missing"
    API_KEY_NOT_FOUND = "api_key_not_found"
    API_KEY_REVOKED = "api_key_revoked"
    NOT_LICENSED = "not_licensed"
    SERVICE_UNAVAILABLE = "service_unavailable"
    INTERNAL_ERROR = "internal_error"
