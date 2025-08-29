from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database.models import UserSession as ChatSession, Chat
from datetime import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI
import requests

# Load environment variables
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

# Initialize OpenAI client (safe if key is missing – routes will return error text)
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# ---------------------------
# Session operations
# ---------------------------
def create_session(db: Session, user_id: int, first_message: str = None):
    session_name = (first_message or "New Chat").strip() or "New Chat"
    new_session = ChatSession(user_id=user_id, session_name=session_name)
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

def create_new_session(db: Session, user_id: int, session_name: str = None):
    session_name = (session_name or "New Chat").strip() or "New Chat"
    new_session = ChatSession(user_id=user_id, session_name=session_name)
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

def get_latest_session_by_user(db: Session, user_id: int):
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user_id)
        .order_by(ChatSession.created_at.desc())
        .first()
    )

def get_sessions_by_user(db: Session, user_id: int):
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user_id)
        .order_by(ChatSession.created_at.desc())
        .all()
    )

def _get_owned_session(db: Session, user_id: int, session_id: int):
    if not session_id:
        return None
    return (
        db.query(ChatSession)
        .filter(and_(ChatSession.id == session_id, ChatSession.user_id == user_id))
        .first()
    )

# ---------------------------
# Chat operations
# ---------------------------
def create_chat(db: Session, session_id: int, message: str, sender: str):
    chat = Chat(session_id=session_id, message=message, sender=sender)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat

def get_chats_by_session(db: Session, user_id: int, session_id: int):
    # Ensure the session belongs to the user
    session = _get_owned_session(db, user_id, session_id)
    if not session:
        return []
    return (
        db.query(Chat)
        .filter(Chat.session_id == session_id)
        .order_by(Chat.timestamp.asc())
        .all()
    )

# ---------------------------
# AI response logic (simple wrappers)
# ---------------------------
def _llm_chat(prompt: str) -> str:
    if not client:
        return "OpenAI API key not configured."
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
        )
        try:
            return response.choices[0].message.content
        except AttributeError:
            return response.choices[0].message["content"]
    except Exception as e:
        return f"Error generating AI response: {e}"

def _normal_chat(user_message: str) -> str:
    return _llm_chat(user_message)

def _rag_chat(user_message: str) -> str:
    context = _retrieve_context_from_pgvector(user_message)
    prompt = f"Context:\n{context}\n\nUser: {user_message}\nAnswer using only the context when relevant."
    return _llm_chat(prompt)

def _option_chat(user_message: str, topic: str) -> str:
    prompt = f"You are an assistant specialized in {topic}. Answer succinctly.\n\nQuestion: {user_message}"
    return _llm_chat(prompt)

def _retrieve_context_from_pgvector(query: str) -> str:
    # TODO: implement actual retrieval
    return "Retrieved knowledge snippets from pgvector (to be implemented)."

# ---------------------------
# Wrappers for routes
# ---------------------------
def _ensure_session(db: Session, user_id: int, session_id: int, first_message: str):
    session = _get_owned_session(db, user_id, session_id)
    if not session:
        # create session using first message as session_name (if provided)
        session = create_session(db, user_id, first_message=first_message)
    # If the session title is empty, set it from the first message
    if not session.session_name and first_message:
        session.session_name = first_message[:255]
        db.add(session)
        db.commit()
    return session

def create_normal_chat(db: Session, user_id: int, message: str, session_id: int = None) -> str:
    session = _ensure_session(db, user_id, session_id, first_message=message)
    create_chat(db, session.id, message, sender="user")
    ai_response = _normal_chat(message)
    create_chat(db, session.id, ai_response, sender="bot")
    return ai_response

def create_rag_chat(db: Session, user_id: int, query: str, session_id: int = None) -> str:
    session = _ensure_session(db, user_id, session_id, first_message=query)
    create_chat(db, session.id, query, sender="user")
    ai_response = _rag_chat(query)
    create_chat(db, session.id, ai_response, sender="bot")
    return ai_response

def create_topic_chat(db: Session, user_id: int, query: str, topic: str, session_id: int = None) -> str:
    session = _ensure_session(db, user_id, session_id, first_message=query)
    create_chat(db, session.id, query, sender="user")
    ai_response = _option_chat(query, topic)
    create_chat(db, session.id, ai_response, sender="bot")
    return ai_response

# ---------------------------
# Document upload (stub)
# ---------------------------
def upload_document_and_store(db: Session, user_id: int, session_id: int, content: str):
    # TODO: embed & store with pgvector
    return {"status": "success", "message": "Document stored (not implemented)."}

# ---------------------------
# Weather fetching
# ---------------------------
def get_weather(city: str) -> str:
    if not OPENWEATHER_API_KEY:
        return "OpenWeatherMap API key not set."
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&units=metric&appid={OPENWEATHER_API_KEY}"
    try:
        res = requests.get(url, timeout=15)
        data = res.json()
        if res.status_code != 200:
            return f"City not found or API error: {data.get('message', '')}"
        weather_desc = data["weather"][0]["description"]
        temp = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        return f"Weather in {city}: {weather_desc}, Temp: {temp}°C, Humidity: {humidity}%"
    except Exception as e:
        return f"Error fetching weather: {e}"

def save_weather_chat(db: Session, user_id: int, session_id: int, city: str, weather_info: str):
    # Only save to sessions owned by the user (guard)
    session = _get_owned_session(db, user_id, session_id)
    if not session:
        session = create_session(db, user_id, first_message=f"Weather: {city}")
    # Store as bot message; the user's "city" can be stored as a user message if needed
    create_chat(db, session.id, f"{city} weather: {weather_info}", sender="bot")
