from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.schemas.itinerary import ItineraryResponse


class TripCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    destination: str = Field(min_length=2, max_length=160)
    starting_location: str | None = None
    departure_date: date
    return_date: date
    total_budget: float | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    itinerary: ItineraryResponse | None = None

    @field_validator("return_date")
    @classmethod
    def validate_dates(cls, value: date, info):
        departure = info.data.get("departure_date")
        if departure and value < departure:
            raise ValueError("Return date cannot be before departure date")
        return value


class TripUpdate(BaseModel):
    title: str | None = None
    destination: str | None = None
    starting_location: str | None = None
    departure_date: date | None = None
    return_date: date | None = None
    status: str | None = None
    total_budget: float | None = Field(default=None, ge=0)
    sharing_enabled: bool | None = None
