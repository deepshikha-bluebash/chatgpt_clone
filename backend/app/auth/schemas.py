from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

# Request body for creating a user
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

# Request body for login
class UserLogin(BaseModel):
    username: str
    password: str

# Request body for creating a session
class SessionCreate(BaseModel):
    topic: Optional[str] = "general"  # default to 'general'

# Response model for session output
class SessionOut(BaseModel):
    id: int
    user_id: int
    created_at: datetime
    topic: str  # not Optional anymore, DB guarantees it exists

    class Config:
        orm_mode = True  # ✅ fix this

# Response model for returning a token
class Token(BaseModel):
    access_token: str
    token_type: str
