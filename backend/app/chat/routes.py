from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from app.database.db import get_db
from app.chat import crud
from app.auth.utils import get_current_user
import PyPDF2
from io import BytesIO
from typing import Optional

# import the session model so we can update its name when necessary
from app.database.models import UserSession

router = APIRouter(prefix="/chat", tags=["Chat"])


# -----------------------
# Helper: update session name if empty / default
# -----------------------
def _maybe_rename_session(db: Session, user_id: int, session_id: Optional[int], first_message: str):
    """
    If session_id is provided and session belongs to user, update session_name
    if it is empty or a default (like 'New Chat' or None).
    If session_id is None, attempt to find the latest session for the user
    (the CRUD functions create sessions as latest), and update that one.
    """
    session = None
    if session_id:
        session = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user_id).first()
    if not session:
        session = crud.get_latest_session_by_user(db, user_id)

    if not session:
        return None

    # Decide whether to rename: if no session_name or looks like default
    current_name = (session.session_name or "").strip()
    is_default = (current_name == "") or (current_name.lower().startswith("new chat")) or (current_name.lower() in ["untitled", "new session"])
    if is_default and first_message:
        session.session_name = (first_message[:255]).strip()
        db.add(session)
        db.commit()
        db.refresh(session)
    return session


# -----------------------
# Normal Chat
# -----------------------
@router.post("/normal")
def normal_chat(
    message: str = Form(...),
    session_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Accept a normal chat message. If session_id is provided we use it,
    otherwise the CRUD layer will create a new session for this user.
    After creating chats we attempt to rename the session (if default) to the user's first query.
    """
    ai_response = crud.create_normal_chat(db, current_user.id, message, session_id=session_id)

    # Try to determine/rename the session
    session = _maybe_rename_session(db, current_user.id, session_id, message)

    return {
        "response": ai_response,
        "session_id": session.id if session else None,
        "session_name": session.session_name if session else None
    }


# -----------------------
# RAG Upload
# -----------------------
@router.post("/rag/upload")
async def upload_doc(
    file: UploadFile = File(...),
    session_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    file_bytes = await file.read()
    text_content = ""

    try:
        if file.filename.lower().endswith(".pdf"):
            pdf_reader = PyPDF2.PdfReader(BytesIO(file_bytes))
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content += page_text + "\n"
        else:
            text_content = file_bytes.decode("utf-8", errors="ignore")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"File processing error: {e}")

    return crud.upload_document_and_store(db, current_user.id, session_id or 0, text_content)


# -----------------------
# RAG Query
# -----------------------
@router.post("/rag/query")
def rag_chat(
    query: str = Form(...),
    session_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    ai_response = crud.create_rag_chat(db, current_user.id, query, session_id=session_id)

    session = _maybe_rename_session(db, current_user.id, session_id, query)

    return {
        "response": ai_response,
        "session_id": session.id if session else None,
        "session_name": session.session_name if session else None
    }


# -----------------------
# Topic Chat
# -----------------------
@router.post("/topic")
def topic_chat(
    query: str = Form(...),
    topic: str = Form(...),
    session_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    ai_response = crud.create_topic_chat(db, current_user.id, query, topic, session_id=session_id)

    session = _maybe_rename_session(db, current_user.id, session_id, query)

    return {
        "response": ai_response,
        "session_id": session.id if session else None,
        "session_name": session.session_name if session else None
    }


# -----------------------
# Weather Chat
# -----------------------
@router.post("/weather")
def weather(
    city: str = Form(...),
    session_id: Optional[int] = Form(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    weather_info = crud.get_weather(city)
    # Save the weather result in the session (crud.save_weather_chat already does this)
    crud.save_weather_chat(db, current_user.id, session_id, city, weather_info)

    # If there was no session, create/rename using the city as first message label
    session = _maybe_rename_session(db, current_user.id, session_id, f"Weather: {city}")

    return {
        "response": weather_info,
        "session_id": session.id if session else None,
        "session_name": session.session_name if session else None
    }


# -----------------------
# Create New Chat
# -----------------------
@router.post("/sessions/new")
def new_chat_session(
    session_name: str = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Create a new session (chat). If session_name provided, use it; otherwise
    the session will start with a default name ("New Chat" or NULL) and be renamed later.
    """
    session = crud.create_new_session(db, current_user.id, session_name)
    return {
        "session_id": session.id,
        "session_name": session.session_name,
        "created_at": session.created_at
    }


# -----------------------
# Get All Chats (Sessions)
# -----------------------
@router.get("/sessions")
def get_user_sessions(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    sessions = crud.get_sessions_by_user(db, current_user.id)
    session_list = [
        {
            "session_id": s.id,
            "session_name": s.session_name,
            "created_at": s.created_at
        }
        for s in sessions
    ]
    return {"sessions": session_list}


# -----------------------
# Get Chats of a Session
# -----------------------
@router.get("/sessions/{session_id}/chats")
def get_session_chats(
    session_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    chats = crud.get_chats_by_session(db, current_user.id, session_id)
    chat_list = [
        {
            "sender": c.sender,
            "message": c.message,
            "timestamp": c.timestamp
        }
        for c in chats
    ]
    return {"session_id": session_id, "chats": chat_list}
