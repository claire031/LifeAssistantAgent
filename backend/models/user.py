from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from pydantic import BaseModel, EmailStr, Field
from .database import Base


class UserDB(Base):
    """SQLAlchemy model for users"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)

    # User preferences
    timezone = Column(String(50), default="Asia/Shanghai")
    language = Column(String(10), default="zh-CN")
    notification_email = Column(Boolean, default=True)
    notification_sms = Column(Boolean, default=False)

    # Health profile
    age = Column(Integer, nullable=True)
    weight = Column(Integer, nullable=True)  # in kg
    height = Column(Integer, nullable=True)  # in cm
    health_conditions = Column(Text, nullable=True)  # JSON string
    allergies = Column(Text, nullable=True)  # JSON string
    fitness_goal = Column(String(50), nullable=True)  # 减脂/增肌/维持

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    events = relationship("EventDB", back_populates="user", cascade="all, delete-orphan")


class UserCreate(BaseModel):
    """Pydantic model for user registration"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None
    timezone: str = Field(default="Asia/Shanghai")
    language: str = Field(default="zh-CN")


class UserUpdate(BaseModel):
    """Pydantic model for updating user profile"""
    full_name: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    notification_email: Optional[bool] = None
    notification_sms: Optional[bool] = None
    age: Optional[int] = Field(None, ge=1, le=150)
    weight: Optional[int] = Field(None, ge=20, le=300)
    height: Optional[int] = Field(None, ge=50, le=250)
    health_conditions: Optional[str] = None
    allergies: Optional[str] = None
    fitness_goal: Optional[str] = None


class UserResponse(BaseModel):
    """Pydantic model for user responses"""
    id: int
    email: str
    username: str
    full_name: Optional[str]
    is_active: bool
    timezone: str
    language: str
    notification_email: bool
    notification_sms: bool
    age: Optional[int]
    weight: Optional[int]
    height: Optional[int]
    fitness_goal: Optional[str]
    created_at: datetime
    last_login: Optional[datetime]

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    """Pydantic model for user login"""
    username: str
    password: str


class Token(BaseModel):
    """Pydantic model for JWT token"""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Pydantic model for token payload"""
    username: Optional[str] = None
