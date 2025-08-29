from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List
from app.auth import schemas, crud, utils
from app.database.db import get_db
from app.database.models import UserSession


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

# -------------------- Signup --------------------
@router.post("/signup", response_model=schemas.Token, status_code=201, summary="Create new user")
def signup(user: schemas.UserCreate = Body(...), db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = utils.hash_password(user.password)
    new_user = crud.create_user(db, user, hashed_password)
    token = utils.create_access_token({"sub": new_user.username})
    return {"access_token": token, "token_type": "bearer"}

# -------------------- Login (JSON) --------------------
@router.post("/login", response_model=schemas.Token, summary="User login with JSON")
def login(user: schemas.UserLogin = Body(...), db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, user.username)
    if not db_user or not utils.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = utils.create_access_token({"sub": db_user.username})
    return {"access_token": token, "token_type": "bearer"}

# -------------------- Session (POST) --------------------
@router.post("/sessions", response_model=schemas.SessionOut, summary="Create a chat session")
def create_user_session(session: schemas.SessionCreate = Body(...), 
                        db: Session = Depends(get_db), 
                        current_user=Depends(utils.get_current_user)):
    new_session = crud.create_session(db, current_user.id, session.topic)
    return new_session

# -------------------- Session (GET single) --------------------
@router.get("/sessions/{session_id}", response_model=schemas.SessionOut, summary="Get a session by ID")
def get_user_session(session_id: int, 
                     db: Session = Depends(get_db), 
                     current_user=Depends(utils.get_current_user)):
    db_session = crud.get_session(db, session_id, current_user.id)
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
    return db_session

# -------------------- Session (GET all) --------------------
@router.get("/sessions", response_model=List[schemas.SessionOut], summary="List all sessions for current user")
def list_user_sessions(db: Session = Depends(get_db), 
                       current_user=Depends(utils.get_current_user)):
    return crud.get_user_sessions(db, current_user.id)
