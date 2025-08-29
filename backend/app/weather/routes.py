from fastapi import APIRouter, Query
from app.weather.weather_serv import fetch_weather

router = APIRouter(prefix="/weather", tags=["Weather"])

# ---------------------------
# Get current weather
# ---------------------------
@router.get("/")
def get_weather(
    city: str = Query(..., description="City name to fetch weather for")
):
    return fetch_weather(city)
