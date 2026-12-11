from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Activity(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=2, max_length=160)
    description: str = Field(max_length=800)
    category: str = Field(default="General")
    duration_minutes: int = Field(default=60, ge=15, le=720)
    estimated_cost: float = Field(default=0, ge=0)
    recommended_time: str = Field(default="09:00")
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    travel_note: str = Field(default="")
    data_status: Literal["estimated", "verified"] = "estimated"


class ItineraryDay(BaseModel):
    day_number: int = Field(ge=1)
    date: date
    morning: list[Activity] = Field(default_factory=list)
    afternoon: list[Activity] = Field(default_factory=list)
    evening: list[Activity] = Field(default_factory=list)
    restaurants: list[Activity] = Field(default_factory=list)
    transportation_suggestion: str = ""
    estimated_transportation_cost: float = Field(ge=0)
    estimated_food_cost: float = Field(ge=0)
    estimated_activity_cost: float = Field(ge=0)


class TravelPreferences(BaseModel):
    starting_location: str = Field(min_length=2, max_length=160)
    destination: str = Field(min_length=2, max_length=160)
    departure_date: date
    return_date: date
    travelers: int = Field(default=1, ge=1, le=50)
    adults: int = Field(default=1, ge=1, le=50)
    children: int = Field(default=0, ge=0, le=50)
    total_budget: float = Field(gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    interests: list[str] = Field(default_factory=list)
    travel_style: str = "Friends"
    transportation_preference: str = "Public transport"
    accommodation_preference: str = "Mid-range"
    food_preference: str = "Local cuisine"
    activity_intensity: str = "Moderate"
    language: Literal["en", "hi", "mr"] = "en"

    @field_validator("return_date")
    @classmethod
    def validate_dates(cls, value: date, info):
        departure = info.data.get("departure_date")
        if departure and value < departure:
            raise ValueError("Return date cannot be before departure date")
        return value


class ItineraryResponse(BaseModel):
    destination: str
    title: str
    summary: str
    days: list[ItineraryDay] = Field(min_length=1)
    estimated_total_cost: float = Field(ge=0)
    disclaimer: str = "Costs, opening hours, and availability are estimates and must be verified."
    data_source: Literal["groq"] = "groq"
