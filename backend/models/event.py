from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field
from .database import Base


class EventDB(Base):
    """SQLAlchemy model for events"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(50), default="其他")
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)
    reminder_minutes_before = Column(Integer, default=10)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    user = relationship("UserDB", back_populates="events")


class EventCreate(BaseModel):
    """Pydantic model for creating events"""
    title: str = Field(..., description="事件标题", min_length=1, max_length=255)
    category: str = Field(default="其他", description="事件类别：运动/饮食/交通/情感/其他")
    start_time: datetime = Field(..., description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    duration_minutes: Optional[int] = Field(None, description="时长（分钟）", ge=1)
    details: Optional[str] = Field(None, description="事件详情")
    reminder_minutes_before: int = Field(default=10, description="提前提醒分钟数", ge=0)
    notes: Optional[str] = Field(None, description="备注")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "晨跑",
                "category": "运动",
                "start_time": "2026-02-28T07:00:00+08:00",
                "duration_minutes": 30,
                "details": "公园慢跑5公里",
                "reminder_minutes_before": 15
            }
        }


class EventUpdate(BaseModel):
    """Pydantic model for updating events"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    category: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=1)
    details: Optional[str] = None
    reminder_minutes_before: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class EventResponse(BaseModel):
    """Pydantic model for event responses"""
    id: int
    user_id: int
    title: str
    category: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_minutes: Optional[int]
    details: Optional[str]
    reminder_minutes_before: int
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Priority mapping for conflict resolution
PRIORITY_MAP = {
    "情感": 4,  # Emotional support has highest priority
    "运动": 3,
    "饮食": 2,
    "交通": 1,
    "其他": 0,
}


def get_event_priority(category: str) -> int:
    """Get priority value for event category"""
    return PRIORITY_MAP.get(category, 0)
