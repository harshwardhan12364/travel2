import json
import re
from html import escape
from io import BytesIO
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.core.auth import CurrentUser, get_current_user
from app.core.supabase import get_supabase_client
from app.schemas.expense import ExpenseCreate
from app.schemas.trip import TripCreate, TripUpdate

router = APIRouter(prefix="/api/trips", tags=["Trips"])
_ITINERARY_NOTES_PREFIX = "wayfinder-itinerary-v1:"


def _client(authorization: str | None) -> Any:
    token = authorization.removeprefix("Bearer ").strip() if authorization else None
    try:
        return get_supabase_client(token)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


def _ensure_trip_owner(client: Any, trip_id: str, user_id: str) -> dict[str, Any]:
    response = (
        client.table("trips")
        .select("id,currency")
        .eq("id", trip_id)
        .eq("user_id", user_id)
        .maybe_single()
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    return response.data


def _trip_response(row: dict[str, Any], itinerary: dict[str, Any] | None = None) -> dict[str, Any]:
    result = {
        **row,
        "departure_date": row.get("start_date"),
        "return_date": row.get("end_date"),
        "total_budget": row.get("budget"),
        "starting_location": None,
    }
    if itinerary is not None:
        result["itinerary"] = itinerary
    return result


def _day_metadata(notes: str | None) -> dict[str, Any]:
    if not isinstance(notes, str) or not notes.startswith(_ITINERARY_NOTES_PREFIX):
        return {}
    try:
        metadata = json.loads(notes[len(_ITINERARY_NOTES_PREFIX):])
    except (TypeError, ValueError):
        return {}
    return metadata if isinstance(metadata, dict) else {}


def _persist_itinerary(client: Any, trip_id: str, itinerary: Any) -> None:
    for day_index, day in enumerate(itinerary.days):
        planned_activities = []
        for period in ("morning", "afternoon", "evening", "restaurants"):
            for activity in getattr(day, period):
                time_match = re.fullmatch(r"\s*(\d{1,2}:\d{2})(?::\d{2})?\s*", activity.recommended_time)
                planned_activities.append({
                    "period": period,
                    "activity_name": activity.name,
                    "location": activity.location,
                    "description": activity.description,
                    "category": activity.category,
                    "estimated_cost": activity.estimated_cost,
                    "start_time": time_match.group(1) if time_match else None,
                    "details": {
                        "duration_minutes": activity.duration_minutes,
                        "latitude": activity.latitude,
                        "longitude": activity.longitude,
                        "travel_note": activity.travel_note,
                        "data_status": activity.data_status,
                        "recommended_time": activity.recommended_time,
                    },
                })

        metadata = {
            "summary": itinerary.summary if day_index == 0 else "",
            "disclaimer": itinerary.disclaimer if day_index == 0 else "",
            "estimated_total_cost": itinerary.estimated_total_cost if day_index == 0 else None,
            "transportation_suggestion": day.transportation_suggestion,
            "estimated_transportation_cost": day.estimated_transportation_cost,
            "estimated_food_cost": day.estimated_food_cost,
            "estimated_activity_cost": day.estimated_activity_cost,
            "activities": planned_activities,
        }
        day_response = (
            client.table("itinerary_days")
            .insert({
                "trip_id": trip_id,
                "day_number": day.day_number,
                "day_date": day.date.isoformat(),
                "notes": _ITINERARY_NOTES_PREFIX + json.dumps(metadata),
            })
            .select("id")
            .execute()
        )
        if not day_response.data:
            raise HTTPException(status_code=502, detail="Itinerary day could not be saved")
        day_id = day_response.data[0]["id"]
        for activity in planned_activities:
            activity_data = {
                key: value
                for key, value in activity.items()
                if key not in {"period", "details"}
            }
            activity_data["day_id"] = day_id
            activity_response = (
                client.table("activities")
                .insert(activity_data)
                .select("id")
                .execute()
            )
            if not activity_response.data:
                raise HTTPException(status_code=502, detail="Itinerary activity could not be saved")


def _activity_metadata(row: dict[str, Any], entries: list[dict[str, Any]]) -> dict[str, Any]:
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        if all(
            row.get(field) == entry.get(field)
            for field in ("activity_name", "location", "description", "category")
        ):
            return entries.pop(index)
    return {}


def _activity_period(row: dict[str, Any], metadata: dict[str, Any]) -> str:
    period = metadata.get("period")
    if period in {"morning", "afternoon", "evening", "restaurants"}:
        return period
    category = str(row.get("category", "")).casefold()
    if "restaurant" in category:
        return "restaurants"
    start_time = row.get("start_time")
    if isinstance(start_time, str) and re.match(r"^\d{1,2}:\d{2}", start_time):
        hour = int(start_time.split(":", 1)[0])
        return "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    return "afternoon"


def _load_itinerary(client: Any, trip: dict[str, Any]) -> dict[str, Any] | None:
    day_response = (
        client.table("itinerary_days")
        .select("*")
        .eq("trip_id", trip["id"])
        .order("day_number")
        .execute()
    )
    saved_days = day_response.data or []
    if not saved_days:
        return None

    days: list[dict[str, Any]] = []
    summary = ""
    disclaimer = "Costs, opening hours, and availability are estimates and must be verified."
    estimated_total_cost: float | None = None

    for index, saved_day in enumerate(saved_days):
        metadata = _day_metadata(saved_day.get("notes"))
        if index == 0:
            summary = metadata.get("summary") or saved_day.get("notes") or ""
            disclaimer = metadata.get("disclaimer") or disclaimer
            estimated_total_cost = metadata.get("estimated_total_cost")

        grouped = {"morning": [], "afternoon": [], "evening": [], "restaurants": []}
        activity_response = (
            client.table("activities")
            .select("*")
            .eq("day_id", saved_day["id"])
            .order("start_time")
            .execute()
        )
        saved_activities = activity_response.data or []
        activity_metadata = metadata.get("activities", [])
        if not isinstance(activity_metadata, list):
            activity_metadata = []
        for row in saved_activities:
            saved_metadata = _activity_metadata(row, activity_metadata)
            details = saved_metadata.get("details", {})
            if not isinstance(details, dict):
                details = {}
            period = _activity_period(row, saved_metadata)
            grouped[period].append({
                "name": row.get("activity_name") or "Activity",
                "location": row.get("location") or "Unknown",
                "description": row.get("description") or "",
                "category": row.get("category") or "General",
                "duration_minutes": details.get("duration_minutes", 60),
                "estimated_cost": row.get("estimated_cost") or 0,
                "recommended_time": details.get("recommended_time") or row.get("start_time") or "09:00",
                "latitude": details.get("latitude"),
                "longitude": details.get("longitude"),
                "travel_note": details.get("travel_note", ""),
                "data_status": details.get("data_status", "estimated"),
            })

        inferred_food_cost = sum(
            activity["estimated_cost"] for activity in grouped["restaurants"]
        )
        inferred_activity_cost = sum(
            activity["estimated_cost"]
            for period in ("morning", "afternoon", "evening")
            for activity in grouped[period]
        )
        days.append({
            "day_number": saved_day["day_number"],
            "date": saved_day.get("day_date"),
            **grouped,
            "transportation_suggestion": metadata.get("transportation_suggestion", ""),
            "estimated_transportation_cost": metadata.get("estimated_transportation_cost", 0),
            "estimated_food_cost": metadata.get("estimated_food_cost", inferred_food_cost),
            "estimated_activity_cost": metadata.get("estimated_activity_cost", inferred_activity_cost),
        })

    if estimated_total_cost is None:
        estimated_total_cost = sum(
            day["estimated_transportation_cost"]
            + day["estimated_food_cost"]
            + day["estimated_activity_cost"]
            for day in days
        )
    return {
        "destination": trip["destination"],
        "title": trip["title"],
        "summary": summary,
        "days": days,
        "estimated_total_cost": estimated_total_cost,
        "disclaimer": disclaimer,
        "data_source": "groq",
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_trip(
    payload: TripCreate,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    data = {
        "user_id": user["id"],
        "title": payload.title,
        "destination": payload.destination,
        "start_date": payload.departure_date.isoformat(),
        "end_date": payload.return_date.isoformat(),
        "budget": payload.total_budget,
        "currency": payload.currency,
    }
    response = client.table("trips").insert(data).select("*").execute()
    if not response.data:
        raise HTTPException(status_code=400, detail="Trip could not be created")
    trip = response.data[0]
    if payload.itinerary:
        _persist_itinerary(client, trip["id"], payload.itinerary)
    return _trip_response(
        trip,
        payload.itinerary.model_dump(mode="json") if payload.itinerary else None,
    )


@router.get("")
async def list_trips(
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    response = (
        client.table("trips")
        .select("id,user_id,title,destination,start_date,end_date,status,budget,currency,created_at")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .execute()
    )
    return [_trip_response(trip) for trip in response.data]


@router.get("/{trip_id}")
async def get_trip(
    trip_id: str,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    response = (
        client.table("trips")
        .select("*")
        .eq("id", trip_id)
        .eq("user_id", user["id"])
        .maybe_single()
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Trip not found")
    trip = response.data
    return _trip_response(trip, _load_itinerary(client, trip))


@router.put("/{trip_id}")
async def update_trip(
    trip_id: str,
    payload: TripUpdate,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    changes = payload.model_dump(exclude_unset=True, mode="json")
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")
    if "starting_location" in changes:
        raise HTTPException(
            status_code=422,
            detail="Starting location is not stored by the configured database schema",
        )
    field_mapping = {
        "departure_date": "start_date",
        "return_date": "end_date",
        "total_budget": "budget",
    }
    database_changes = {field_mapping.get(key, key): value for key, value in changes.items()}
    response = (
        client.table("trips")
        .update(database_changes)
        .eq("id", trip_id)
        .eq("user_id", user["id"])
        .select("*")
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Trip not found or not editable")
    return _trip_response(response.data[0])


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trip(
    trip_id: str,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    response = (
        client.table("trips")
        .delete()
        .eq("id", trip_id)
        .eq("user_id", user["id"])
        .select("id")
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Trip not found or not editable")


@router.get("/{trip_id}/expenses")
async def list_expenses(
    trip_id: str,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    _ensure_trip_owner(client, trip_id, user["id"])
    response = (
        client.table("budget_items")
        .select("*")
        .eq("trip_id", trip_id)
        .order("expense_date", desc=True)
        .execute()
    )
    return response.data


@router.post("/{trip_id}/expenses", status_code=status.HTTP_201_CREATED)
async def create_expense(
    trip_id: str,
    payload: ExpenseCreate,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    trip = _ensure_trip_owner(client, trip_id, user["id"])
    data = payload.model_dump(mode="json")
    data.update({"trip_id": trip_id, "currency": trip.get("currency") or "INR"})
    response = client.table("budget_items").insert(data).select("*").execute()
    if not response.data:
        raise HTTPException(status_code=400, detail="Expense could not be created")
    return response.data[0]


@router.delete("/{trip_id}/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(
    trip_id: str,
    expense_id: str,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    _ensure_trip_owner(client, trip_id, user["id"])
    response = (
        client.table("budget_items")
        .delete()
        .eq("id", expense_id)
        .eq("trip_id", trip_id)
        .select("id")
        .execute()
    )
    if not response.data:
        raise HTTPException(status_code=404, detail="Expense not found")


@router.get("/{trip_id}/export/pdf")
async def export_pdf(
    trip_id: str,
    authorization: str | None = Header(default=None),
    user: CurrentUser = Depends(get_current_user),
):
    client = _client(authorization)
    trip_response = (
        client.table("trips")
        .select("*")
        .eq("id", trip_id)
        .eq("user_id", user["id"])
        .maybe_single()
        .execute()
    )
    if not trip_response.data:
        raise HTTPException(status_code=404, detail="Trip not found")
    trip = _trip_response(trip_response.data, _load_itinerary(client, trip_response.data))
    output = BytesIO()
    styles = getSampleStyleSheet()
    story = [
        Paragraph(escape(trip["title"]), styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Destination: {escape(trip['destination'])}", styles["Normal"]),
        Paragraph(
            f"Dates: {escape(str(trip['departure_date']))} to {escape(str(trip['return_date']))}",
            styles["Normal"],
        ),
        Paragraph(
            f"Budget: {escape(str(trip.get('currency') or 'INR'))} "
            f"{escape(str(trip.get('total_budget') or 0))}",
            styles["Normal"],
        ),
    ]
    itinerary = trip.get("itinerary") or {}
    if itinerary.get("summary"):
        story.extend([Spacer(1, 12), Paragraph(escape(itinerary["summary"]), styles["BodyText"])])
    for day in itinerary.get("days", []):
        story.extend(
            [
                Spacer(1, 14),
                Paragraph(
                    f"Day {escape(str(day.get('day_number', '')))} — {escape(str(day.get('date', '')))}",
                    styles["Heading2"],
                ),
            ]
        )
        for period in ("morning", "afternoon", "evening", "restaurants"):
            for activity in day.get(period, []):
                activity_text = (
                    f"<b>{escape(str(activity.get('name', 'Activity')))}</b> "
                    f"({escape(period.title())})<br/>"
                    f"{escape(str(activity.get('location', '')))} — "
                    f"{escape(str(activity.get('description', '')))}<br/>"
                    f"Estimated cost: {escape(str(activity.get('estimated_cost', 0)))}"
                )
                story.append(Paragraph(activity_text, styles["BodyText"]))
                story.append(Spacer(1, 6))
        story.append(
            Paragraph(
                "Estimated daily costs: "
                f"transport {escape(str(day.get('estimated_transportation_cost', 0)))}, "
                f"food {escape(str(day.get('estimated_food_cost', 0)))}, "
                f"activities {escape(str(day.get('estimated_activity_cost', 0)))}",
                styles["Italic"],
            )
        )
    story.extend(
        [
            Spacer(1, 18),
            Paragraph(
                "Costs and travel details are estimates unless individually verified.",
                styles["Italic"],
            ),
        ]
    )
    SimpleDocTemplate(output, pagesize=A4).build(story)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="trip-{trip_id}.pdf"'},
    )
