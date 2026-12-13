from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.itineraries import router as itinerary_router
from app.api.routes.trips import router as trips_router
from app.api.routes.weather import router as weather_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Personalized AI-powered travel itinerary planning API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(itinerary_router)
app.include_router(trips_router)
app.include_router(weather_router)


@app.get("/")
async def root():
    return {
        "status": "ok",
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "groq_configured": bool(settings.groq_api_key),
        "supabase_configured": bool(settings.supabase_url and settings.supabase_anon_key),
        "openweather_configured": bool(settings.openweather_api_key),
    }
