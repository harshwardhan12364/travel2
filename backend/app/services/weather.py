import httpx
from fastapi import HTTPException, status

from app.core.config import settings
from app.schemas.weather import WeatherResponse


class WeatherService:
    async def current(self, city: str) -> WeatherResponse:
        if not settings.openweather_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OpenWeather is not configured",
            )

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={
                        "q": city,
                        "appid": settings.openweather_api_key,
                        "units": "metric",
                    },
                )
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="OpenWeather did not respond in time",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to contact OpenWeather",
            ) from exc

        if response.status_code == 404:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="City not found")
        if response.is_error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="OpenWeather rejected the request",
            )

        try:
            data = response.json()
            main = data["main"]
            weather = data["weather"][0]
            wind = data["wind"]
            return WeatherResponse(
                city=data["name"],
                country=data["sys"]["country"],
                temperature_c=main["temp"],
                feels_like_c=main["feels_like"],
                humidity_percent=main["humidity"],
                description=weather["description"],
                icon=weather["icon"],
                wind_speed_mps=wind["speed"],
            )
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="OpenWeather returned an invalid response",
            ) from exc
