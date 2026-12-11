import json
import logging
import math
from datetime import datetime, timedelta

import httpx
from fastapi import HTTPException, status
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.itinerary import ItineraryResponse, TravelPreferences


logger = logging.getLogger(__name__)

MAX_TRIP_DAYS = 60
_LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}

_ACTIVITY_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "location": {"type": "string"},
        "description": {"type": "string"},
        "category": {"type": "string"},
        "duration_minutes": {"type": "integer"},
        "estimated_cost": {"type": "number"},
        "recommended_time": {"type": "string"},
        "latitude": {"anyOf": [{"type": "number"}, {"type": "null"}]},
        "longitude": {"anyOf": [{"type": "number"}, {"type": "null"}]},
        "travel_note": {"type": "string"},
        "data_status": {"type": "string", "enum": ["estimated", "verified"]},
    },
    "required": [
        "name",
        "location",
        "description",
        "category",
        "duration_minutes",
        "estimated_cost",
        "recommended_time",
        "latitude",
        "longitude",
        "travel_note",
        "data_status",
    ],
    "additionalProperties": False,
}

_DAY_SCHEMA = {
    "type": "object",
    "properties": {
        "day_number": {"type": "integer"},
        "date": {"type": "string"},
        "morning": {"type": "array", "items": _ACTIVITY_SCHEMA},
        "afternoon": {"type": "array", "items": _ACTIVITY_SCHEMA},
        "evening": {"type": "array", "items": _ACTIVITY_SCHEMA},
        "restaurants": {"type": "array", "items": _ACTIVITY_SCHEMA},
        "transportation_suggestion": {"type": "string"},
        "estimated_transportation_cost": {"type": "number"},
        "estimated_food_cost": {"type": "number"},
        "estimated_activity_cost": {"type": "number"},
    },
    "required": [
        "day_number",
        "date",
        "morning",
        "afternoon",
        "evening",
        "restaurants",
        "transportation_suggestion",
        "estimated_transportation_cost",
        "estimated_food_cost",
        "estimated_activity_cost",
    ],
    "additionalProperties": False,
}

_ITINERARY_SCHEMA = {
    "type": "object",
    "properties": {
        "destination": {"type": "string"},
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "days": {"type": "array", "items": _DAY_SCHEMA},
        "estimated_total_cost": {"type": "number"},
        "disclaimer": {"type": "string"},
    },
    "required": [
        "destination",
        "title",
        "summary",
        "days",
        "estimated_total_cost",
        "disclaimer",
    ],
    "additionalProperties": False,
}


class ItineraryService:
    async def generate(self, preferences: TravelPreferences) -> ItineraryResponse:
        trip_length = (preferences.return_date - preferences.departure_date).days + 1
        if trip_length > MAX_TRIP_DAYS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Trips cannot exceed {MAX_TRIP_DAYS} days. Please choose a shorter date range.",
            )
        if not settings.groq_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Groq is not configured",
            )
        prompt = self._prompt(preferences)
        headers = {
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
        }
        messages = [
            {
                "role": "system",
                "content": (
                    "Return one JSON object only, without markdown. It must include destination "
                    "(string), title (string), summary (string), days (non-empty array), "
                    "estimated_total_cost (number), and disclaimer (string). Every day must "
                    "include day_number (positive integer), date (ISO YYYY-MM-DD), and arrays "
                    "named morning, afternoon, evening, and restaurants. Every activity must "
                    "include name, location, and description; include category, duration_minutes, "
                    "estimated_cost, recommended_time, latitude, longitude, travel_note, and "
                    "data_status. Use null coordinates when unknown. Include numeric estimated_transportation_cost, "
                    "estimated_food_cost, and estimated_activity_cost for every day. The top-level "
                    "estimated_total_cost key is required and must equal the sum of those daily "
                    "cost fields. Use that exact key name. recommended_time must be a single "
                    "start time in HH:MM format, never a time range. Do not "
                    "include data_source; the server sets it. Mark unverified facts and costs "
                    "as estimated, and do not claim verified prices or opening hours."
                ),
            },
            {"role": "user", "content": prompt},
        ]
        payload = {
            "model": settings.groq_model,
            "messages": messages,
            "temperature": 0.4,
            "max_completion_tokens": min(65536, max(4096, trip_length * 2048)),
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "travel_itinerary",
                    "strict": True,
                    "schema": _ITINERARY_SCHEMA,
                },
            },
        }

        for attempt in range(2):
            try:
                timeout = max(45, min(180, 15 + trip_length * 4))
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
            except httpx.TimeoutException as exc:
                raise HTTPException(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="Groq did not respond in time",
                ) from exc
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Unable to contact Groq",
                ) from exc

            if response.is_error:
                try:
                    response_body = response.json()
                except ValueError:
                    response_body = {}
                provider_error = response_body.get("error", {}) if isinstance(response_body, dict) else {}
                if not isinstance(provider_error, dict):
                    provider_error = {}
                logger.warning(
                    "Groq request rejected (status=%s, code=%s, type=%s)",
                    response.status_code,
                    provider_error.get("code", "unknown"),
                    provider_error.get("type", "unknown"),
                )
                if response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Groq is rate-limited. Please wait briefly and try again.",
                    )
                if response.status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="Groq is temporarily unavailable. Please try again.",
                    )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Groq rejected the itinerary request",
                )

            try:
                content = response.json()["choices"][0]["message"]["content"]
                itinerary_data = json.loads(content)
                if not isinstance(itinerary_data, dict):
                    raise ValueError("Groq returned a non-object itinerary")
                self._derive_missing_total(itinerary_data)
                itinerary_data["data_source"] = "groq"
                itinerary = ItineraryResponse.model_validate(itinerary_data)
                self._validate_generated_schedule(itinerary, preferences)
                return itinerary
            except (ValueError, KeyError, IndexError, TypeError, ValidationError, HTTPException) as exc:
                feedback = self._validation_feedback(exc, preferences)
                if attempt == 0:
                    logger.warning("Groq itinerary validation failed; retrying with schema feedback: %s", feedback)
                    messages.append({
                        "role": "user",
                        "content": (
                            "Regenerate the complete itinerary as one JSON object, correcting these "
                            f"validation issues: {feedback}. Include all required daily cost fields, "
                            "dates matching the request, valid activity fields, and non-overlapping "
                            "activity times. Do not include markdown."
                        ),
                    })
                    payload["temperature"] = 0.2
                    continue
                logger.warning("Groq itinerary remained invalid after retry: %s", feedback)
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="The itinerary provider returned an invalid plan twice. Please try again.",
                ) from exc

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate an itinerary. Please try again.",
        )

    @staticmethod
    def _validation_feedback(error: Exception, preferences: TravelPreferences) -> str:
        if isinstance(error, ValidationError):
            issues = [
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors(include_input=False)
            ]
            return "; ".join(issues[:8]) or "response did not match the itinerary schema"
        if isinstance(error, HTTPException):
            if error.detail == "Groq returned itinerary days outside the requested date range":
                trip_length = (preferences.return_date - preferences.departure_date).days + 1
                dates = [
                    (preferences.departure_date + timedelta(days=index)).isoformat()
                    for index in range(trip_length)
                ]
                return (
                    f"return exactly {trip_length} days numbered 1 through {trip_length}, "
                    f"using these dates in order: {', '.join(dates)}"
                )
            return str(error.detail)
        if isinstance(error, json.JSONDecodeError):
            return f"response was not valid JSON near character {error.pos}"
        if isinstance(error, ValueError):
            return str(error)
        return f"response had an unsupported structure ({type(error).__name__})"

    @staticmethod
    def _derive_missing_total(itinerary_data: dict) -> None:
        if "estimated_total_cost" in itinerary_data:
            return

        days = itinerary_data.get("days")
        daily_cost_fields = (
            "estimated_transportation_cost",
            "estimated_food_cost",
            "estimated_activity_cost",
        )
        if not isinstance(days, list) or not days:
            raise ValueError("Groq omitted the itinerary days")

        values = []
        for day_number, day in enumerate(days, start=1):
            if not isinstance(day, dict):
                raise ValueError(f"day {day_number} must be a JSON object")
            for field in daily_cost_fields:
                value = day.get(field)
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or value < 0
                ):
                    raise ValueError(
                        f"day {day_number} must include a non-negative numeric {field}"
                    )
                values.append(value)
        itinerary_data["estimated_total_cost"] = sum(values)

    @staticmethod
    def _validate_generated_schedule(
        itinerary: ItineraryResponse,
        preferences: TravelPreferences,
    ) -> None:
        trip_length = (preferences.return_date - preferences.departure_date).days + 1
        expected_dates = [
            preferences.departure_date + timedelta(days=index)
            for index in range(trip_length)
        ]
        if (
            [day.day_number for day in itinerary.days] != list(range(1, trip_length + 1))
            or [day.date for day in itinerary.days] != expected_dates
        ):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq returned itinerary days outside the requested date range",
            )

        for day in itinerary.days:
            scheduled = []
            for period in ("morning", "afternoon", "evening"):
                for activity in getattr(day, period):
                    start = ItineraryService._parse_time(activity.recommended_time)
                    if start is None:
                        raise HTTPException(
                            status_code=status.HTTP_502_BAD_GATEWAY,
                            detail="Groq returned an invalid activity time",
                        )
                    scheduled.append((start, start + activity.duration_minutes))
            scheduled.sort()
            if any(
                current_start < previous_end
                for (_, previous_end), (current_start, _) in zip(scheduled, scheduled[1:])
            ):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Groq returned overlapping activity times",
                )

    @staticmethod
    def _parse_time(value: str) -> int | None:
        value = value.strip()
        for separator in (" – ", " — ", " to ", "-"):
            if separator in value:
                value = value.split(separator, 1)[0].strip()
                break
        for pattern in ("%H:%M", "%I:%M %p", "%I %p"):
            try:
                parsed = datetime.strptime(value.strip(), pattern)
                return parsed.hour * 60 + parsed.minute
            except ValueError:
                continue
        return None

    def _prompt(self, preferences: TravelPreferences) -> str:
        trip_length = (preferences.return_date - preferences.departure_date).days + 1
        language_name = _LANGUAGE_NAMES[preferences.language]
        requested_dates = [
            (preferences.departure_date + timedelta(days=index)).isoformat()
            for index in range(trip_length)
        ]
        detail_level = (
            "For this longer trip, keep the output compact: at most one activity in each of "
            "morning, afternoon, and evening per day; use brief descriptions and no more than "
            "two restaurants per day."
            if trip_length > 7
            else "Keep each activity description concise."
        )
        return (
            f"Create a realistic day-wise itinerary for {preferences.destination}, "
            f"starting from {preferences.starting_location}, from "
            f"{preferences.departure_date} to {preferences.return_date}. Include exactly "
            f"{trip_length} days numbered 1 through {trip_length}, using these dates in order: "
            f"{', '.join(requested_dates)}. Do not omit, add, or change dates. "
            f"{preferences.travelers} travelers ({preferences.adults} adults, "
            f"{preferences.children} children), budget {preferences.total_budget} "
            f"{preferences.currency}. Interests: {', '.join(preferences.interests) or 'general sightseeing'}; "
            f"travel style: {preferences.travel_style}; transportation: "
            f"{preferences.transportation_preference}; accommodation: "
            f"{preferences.accommodation_preference}; food: {preferences.food_preference}; "
            f"intensity: {preferences.activity_intensity}. Write all itinerary text in "
            f"{language_name} (language code: {preferences.language}). "
            "Every day must contain numeric non-negative estimated_transportation_cost, "
            "estimated_food_cost, and estimated_activity_cost fields. Include morning, afternoon, "
            "evening, restaurants, costs, single HH:MM start times, coordinates where reliable, "
            f"and clearly estimated data status. {detail_level} Do not claim verified prices or opening hours."
        )
