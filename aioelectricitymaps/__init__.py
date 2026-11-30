"""ElectricityMaps wrapper."""

from .const import ErrorCode
from .electricitymaps import ElectricityMaps
from .exceptions import (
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
from .models import HomeAssistantCarbonIntensityResponse, Zone
from .request import CoordinatesRequest, ZoneRequest

__all__ = [
    "CoordinatesRequest",
    "ElectricityMaps",
    "ElectricityMapsConnectionError",
    "ElectricityMapsConnectionTimeoutError",
    "ElectricityMapsError",
    "ElectricityMapsInvalidLocationError",
    "ElectricityMapsInvalidTokenError",
    "ElectricityMapsLocationError",
    "ElectricityMapsLocationNotCoveredError",
    "ElectricityMapsNoDataError",
    "ElectricityMapsNotLicensedError",
    "ElectricityMapsRateLimitError",
    "ElectricityMapsServerError",
    "ElectricityMapsZoneNotFoundError",
    "ErrorCode",
    "HomeAssistantCarbonIntensityResponse",
    "Zone",
    "ZoneRequest",
]
