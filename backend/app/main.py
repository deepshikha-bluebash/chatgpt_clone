from fastapi import FastAPI
from app.auth.routes import router as auth_router
from app.chat.routes import router as chat_router
from app.weather.routes import router as weather_router

app = FastAPI()

# Include routers
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(weather_router)
