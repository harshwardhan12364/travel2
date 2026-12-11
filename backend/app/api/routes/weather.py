from fastapi import APIRouter, Depends, Query

from app.core.auth import CurrentUser, get_current_user
from app.schemas.weather import WeatherResponse
from app.services.weather import WeatherService

router = APIRouter(prefix="/api/weather", tags=["Weather"])


@router.get("", response_model=WeatherResponse)
async def current_weather(
    city: str = Query(min_length=2, max_length=120),
    _: CurrentUser = Depends(get_current_user),
):
    return await WeatherService().current(city)
