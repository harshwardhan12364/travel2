from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.schemas.itinerary import ItineraryResponse, TravelPreferences
from app.services.itinerary import ItineraryService

router = APIRouter(prefix="/api/ai", tags=["AI itinerary"])


@router.post("/generate-itinerary", response_model=ItineraryResponse)
async def generate_itinerary(
    preferences: TravelPreferences,
    _: dict = Depends(get_current_user),
):
    return await ItineraryService().generate(preferences)
