import asyncio
import json
from datetime import date

import httpx
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.schemas.itinerary import ItineraryResponse, TravelPreferences
from app.services.itinerary import ItineraryService


def test_itinerary_uses_groq_and_validates_response(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        travelers=2,
        adults=2,
        children=0,
        total_budget=30000,
        currency="INR",
        interests=["Beaches", "Food"],
    )

    generated = {
        "destination": "Goa",
        "title": "Goa by the coast",
        "summary": "A one-day coastal itinerary.",
        "days": [
            {
                "day_number": 1,
                "date": "2027-01-10",
                "estimated_transportation_cost": 100,
                "estimated_food_cost": 200,
                "estimated_activity_cost": 500,
                "morning": [
                    {
                        "name": "Beach walk",
                        "location": "Goa",
                        "description": "Walk along the coast.",
                    }
                ],
            }
        ],
    }

    class FakeAsyncClient:
        def __init__(self, timeout):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers, json):
            assert url == "https://api.groq.com/openai/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-key"
            assert json["model"] == settings.groq_model
            assert json["max_completion_tokens"] == 4096
            assert json["response_format"]["type"] == "json_schema"
            assert json["response_format"]["json_schema"]["strict"] is True
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": json_content}}]},
            )

    json_content = json.dumps(generated)
    monkeypatch.setattr("app.services.itinerary.httpx.AsyncClient", FakeAsyncClient)
    result = asyncio.run(ItineraryService().generate(preferences))

    assert result.destination == "Goa"
    assert result.data_source == "groq"
    assert result.days[0].morning[0].name == "Beach walk"
    assert result.estimated_total_cost == 800


def test_itinerary_retries_schema_invalid_groq_response(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )
    invalid = {
        "destination": "Goa",
        "title": "Goa day",
        "summary": "A day in Goa.",
        "days": [{"day_number": 1, "date": "2027-01-10"}],
    }
    valid = {
        "destination": "Goa",
        "title": "Goa day",
        "summary": "A day in Goa.",
        "days": [{
            "day_number": 1,
            "date": "2027-01-10",
            "estimated_transportation_cost": 50,
            "estimated_food_cost": 100,
            "estimated_activity_cost": 250,
        }],
        "estimated_total_cost": 400,
    }
    responses = [json.dumps(invalid), json.dumps(valid)]

    class FakeAsyncClient:
        calls = 0

        def __init__(self, timeout):
            assert timeout == 45

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers, json):
            assert url == "https://api.groq.com/openai/v1/chat/completions"
            response_index = type(self).calls
            if response_index:
                assert (
                    "day 1 must include a non-negative numeric estimated_transportation_cost"
                    in json["messages"][-1]["content"]
                )
            content = responses[response_index]
            type(self).calls += 1
            return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    monkeypatch.setattr("app.services.itinerary.httpx.AsyncClient", FakeAsyncClient)

    result = asyncio.run(ItineraryService().generate(preferences))

    assert FakeAsyncClient.calls == 2
    assert result.estimated_total_cost == 400


def test_itinerary_returns_clear_error_after_two_invalid_responses(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")

    class FakeAsyncClient:
        calls = 0

        def __init__(self, timeout):
            assert timeout == 143

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers, json):
            type(self).calls += 1
            assert json["max_completion_tokens"] == 65536
            return httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]})

    monkeypatch.setattr("app.services.itinerary.httpx.AsyncClient", FakeAsyncClient)
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 2, 10),
        total_budget=30000,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(ItineraryService().generate(preferences))

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "The itinerary provider returned an invalid plan twice. Please try again."
    assert FakeAsyncClient.calls == 2


def test_itinerary_explains_groq_rate_limit(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")

    class FakeAsyncClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def post(self, url, headers, json):
            return httpx.Response(
                429,
                json={"error": {"code": "rate_limit_exceeded", "type": "rate_limit_error"}},
            )

    monkeypatch.setattr("app.services.itinerary.httpx.AsyncClient", FakeAsyncClient)
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(ItineraryService().generate(preferences))

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == "Groq is rate-limited. Please wait briefly and try again."


def test_itinerary_requires_groq_configuration(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "")
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(ItineraryService().generate(preferences))

    assert exc_info.value.status_code == 503


def test_itinerary_rejects_trips_over_sixty_days_before_calling_groq(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-key")

    class UnexpectedAsyncClient:
        def __init__(self, timeout):
            raise AssertionError("Groq must not be called for an overlong trip")

    monkeypatch.setattr("app.services.itinerary.httpx.AsyncClient", UnexpectedAsyncClient)
    preferences = TravelPreferences(
        starting_location="Pune",
        destination="Goa",
        departure_date=date(2026, 12, 12),
        return_date=date(2028, 6, 21),
        total_budget=50000,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(ItineraryService().generate(preferences))

    assert exc_info.value.status_code == 422
    assert exc_info.value.detail == "Trips cannot exceed 60 days. Please choose a shorter date range."


def test_missing_total_is_derived_only_from_complete_daily_costs():
    itinerary_data = {
        "days": [{
            "estimated_transportation_cost": 50,
            "estimated_food_cost": 100,
            "estimated_activity_cost": 250,
        }]
    }

    ItineraryService._derive_missing_total(itinerary_data)

    assert itinerary_data["estimated_total_cost"] == 400

    with pytest.raises(ValueError, match="day 1 must include a non-negative numeric estimated_transportation_cost"):
        ItineraryService._derive_missing_total({"days": [{"estimated_food_cost": 100}]})


def test_prompt_lists_exact_dates_and_compacts_long_trips():
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 18),
        total_budget=30000,
    )

    prompt = ItineraryService()._prompt(preferences)

    assert "Include exactly 9 days numbered 1 through 9" in prompt
    assert "2027-01-10, 2027-01-11, 2027-01-12" in prompt
    assert "at most one activity in each of morning, afternoon, and evening per day" in prompt


@pytest.mark.parametrize(
    ("language", "language_name"),
    [("en", "English"), ("hi", "Hindi"), ("mr", "Marathi")],
)
def test_prompt_uses_selected_itinerary_language(language, language_name):
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
        language=language,
    )

    prompt = ItineraryService()._prompt(preferences)

    assert f"Write all itinerary text in {language_name}" in prompt


def test_generated_schedule_rejects_overlapping_activities():
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )
    itinerary = ItineraryResponse.model_validate({
        "destination": "Goa",
        "title": "Coastal day",
        "summary": "A day in Goa.",
        "days": [{
            "day_number": 1,
            "date": "2027-01-10",
            "estimated_transportation_cost": 0,
            "estimated_food_cost": 0,
            "estimated_activity_cost": 0,
            "morning": [
                {
                    "name": "Beach walk",
                    "location": "Goa",
                    "description": "Walk along the coast.",
                    "recommended_time": "09:00",
                    "duration_minutes": 60,
                },
                {
                    "name": "Museum visit",
                    "location": "Goa",
                    "description": "Visit a local museum.",
                    "recommended_time": "09:30",
                    "duration_minutes": 60,
                },
            ],
        }],
        "estimated_total_cost": 0,
    })

    with pytest.raises(HTTPException) as exc_info:
        ItineraryService._validate_generated_schedule(itinerary, preferences)

    assert exc_info.value.status_code == 502


def test_generated_schedule_parses_time_ranges_for_overlap_checks():
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )
    itinerary = ItineraryResponse.model_validate({
        "destination": "Goa",
        "title": "Coastal day",
        "summary": "A day in Goa.",
        "days": [{
            "day_number": 1,
            "date": "2027-01-10",
            "estimated_transportation_cost": 0,
            "estimated_food_cost": 0,
            "estimated_activity_cost": 0,
            "morning": [
                {
                    "name": "Bus journey",
                    "location": "Goa",
                    "description": "Travel to the destination.",
                    "recommended_time": "04:00-06:00",
                    "duration_minutes": 720,
                },
                {
                    "name": "Breakfast",
                    "location": "Goa",
                    "description": "Have breakfast.",
                    "recommended_time": "08:00",
                    "duration_minutes": 60,
                },
            ],
        }],
        "estimated_total_cost": 0,
    })

    with pytest.raises(HTTPException) as exc_info:
        ItineraryService._validate_generated_schedule(itinerary, preferences)

    assert exc_info.value.detail == "Groq returned overlapping activity times"


def test_generated_schedule_rejects_unparseable_activity_time():
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 10),
        total_budget=30000,
    )
    itinerary = ItineraryResponse.model_validate({
        "destination": "Goa",
        "title": "Coastal day",
        "summary": "A day in Goa.",
        "days": [{
            "day_number": 1,
            "date": "2027-01-10",
            "estimated_transportation_cost": 0,
            "estimated_food_cost": 0,
            "estimated_activity_cost": 0,
            "morning": [{
                "name": "Beach walk",
                "location": "Goa",
                "description": "Walk along the coast.",
                "recommended_time": "early morning",
            }],
        }],
        "estimated_total_cost": 0,
    })

    with pytest.raises(HTTPException) as exc_info:
        ItineraryService._validate_generated_schedule(itinerary, preferences)

    assert exc_info.value.detail == "Groq returned an invalid activity time"


def test_generated_schedule_must_match_requested_dates():
    preferences = TravelPreferences(
        starting_location="Mumbai",
        destination="Goa",
        departure_date=date(2027, 1, 10),
        return_date=date(2027, 1, 11),
        total_budget=30000,
    )
    itinerary = ItineraryResponse.model_validate({
        "destination": "Goa",
        "title": "Coastal day",
        "summary": "A day in Goa.",
        "days": [{
            "day_number": 1,
            "date": "2027-01-11",
            "estimated_transportation_cost": 0,
            "estimated_food_cost": 0,
            "estimated_activity_cost": 0,
        }],
        "estimated_total_cost": 0,
    })

    with pytest.raises(HTTPException) as exc_info:
        ItineraryService._validate_generated_schedule(itinerary, preferences)

    assert exc_info.value.status_code == 502
