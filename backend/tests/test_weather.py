import asyncio

import httpx
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.services.weather import WeatherService


def test_weather_service_normalizes_provider_response(monkeypatch):
    monkeypatch.setattr(settings, "openweather_api_key", "test-key")

    class FakeAsyncClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def get(self, url, params):
            assert params == {"q": "Goa", "appid": "test-key", "units": "metric"}
            return httpx.Response(
                200,
                json={
                    "name": "Goa",
                    "sys": {"country": "IN"},
                    "main": {"temp": 29.5, "feels_like": 32, "humidity": 70},
                    "weather": [{"description": "clear sky", "icon": "01d"}],
                    "wind": {"speed": 3.2},
                },
            )

    monkeypatch.setattr("app.services.weather.httpx.AsyncClient", FakeAsyncClient)

    result = asyncio.run(WeatherService().current("Goa"))

    assert result.city == "Goa"
    assert result.temperature_c == 29.5
    assert result.description == "clear sky"


def test_weather_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "openweather_api_key", "")

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(WeatherService().current("Goa"))

    assert exc_info.value.status_code == 503
