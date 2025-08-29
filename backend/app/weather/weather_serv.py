import os
import requests
from dotenv import load_dotenv
from fastapi import HTTPException

# Load environment variables
load_dotenv()
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

def fetch_weather(city: str):
    if not OPENWEATHER_API_KEY:
        raise HTTPException(status_code=500, detail="Weather API key not configured")

    url = f"{BASE_URL}?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
    response = requests.get(url)

    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail="City not found")

    data = response.json()

    # Cleaned response (not raw OpenWeather JSON)
    return {
        "city": data["name"],
        "country": data["sys"]["country"],
        "temperature": f"{data['main']['temp']} °C",
        "feels_like": f"{data['main']['feels_like']} °C",
        "humidity": f"{data['main']['humidity']}%",
        "weather": data["weather"][0]["description"],
        "wind_speed": f"{data['wind']['speed']} m/s",
    }
