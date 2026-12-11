from pydantic import BaseModel


class WeatherResponse(BaseModel):
    city: str
    country: str
    temperature_c: float
    feels_like_c: float
    humidity_percent: int
    description: str
    icon: str
    wind_speed_mps: float
