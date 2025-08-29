from sqlalchemy.orm import Session
from app.database.models import User
from typing import List, Optional
from app.database.models import UserSession

# ---------------------------
# User operations
# ---------------------------

def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()

def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()

def create_user(db: Session, user, hashed_password: str) -> User:
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# ---------------------------
# Session operations
# ---------------------------

def create_session(db: Session, user_id: int, topic: str | None = None):
    db_session = UserSession(user_id=user_id, topic=topic)
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def get_session(db: Session, session_id: int, user_id: int) -> Optional[UserSession]:
    return db.query(UserSession).filter(
        UserSession.id == session_id,
        UserSession.user_id == user_id
    ).first()

def get_user_sessions(db: Session, user_id: int) -> List[UserSession]:
    return db.query(UserSession).filter(UserSession.user_id == user_id).all()
