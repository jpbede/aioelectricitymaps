"""Fixtures for aioelectricitymaps tests."""

from collections.abc import AsyncGenerator
import re

import aiohttp
from aiointercept import aiointercept
import pytest

from aioelectricitymaps import ElectricityMaps

from . import load_fixture


@pytest.fixture(name="responses")
async def aiointercept_fixture() -> AsyncGenerator[aiointercept, None]:
    """Return aiointercept fixture intercepting the real API host."""
    async with aiointercept(mock_external_urls=True) as mocked_responses:
        yield mocked_responses


@pytest.fixture(name="mock_response")
def _mock_response(responses: aiointercept) -> None:
    """Mock an API response."""
    url_pattern = re.compile(
        r"^https://api\.electricitymaps\.com/v5/home-assistant\?.*$",
    )
    responses.get(
        url_pattern,
        status=200,
        headers={"Content-Type": "application/json"},
        body=load_fixture("response.json"),
    )


@pytest.fixture(name="mock_broken_response")
def _mock_broken_response(responses: aiointercept) -> None:
    """Mock a bad API response."""
    responses.get(
        "https://api.electricitymaps.com/v5/home-assistant",
        status=200,
        headers={"Content-Type": "application/json"},
        body='{"status": "ok"',
    )


@pytest.fixture(name="electricitymaps_client")
async def client() -> AsyncGenerator[ElectricityMaps, None]:
    """Return a ElectricityMaps client."""
    async with (
        aiohttp.ClientSession() as session,
        ElectricityMaps(
            token="abc123",
            session=session,
        ) as electricitymaps_client,
    ):
        yield electricitymaps_client
