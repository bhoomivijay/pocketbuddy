"""
Pydantic schemas for Events module.

Database table: events
Types: exam, assignment, project, event
Priority: low, medium, high
"""

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    exam = "exam"
    assignment = "assignment"
    project = "project"
    event = "event"


class PriorityLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class EventCreate(BaseModel):
    """Schema for creating a new event."""

    title: str = Field(..., min_length=1, max_length=200, description="Event title")
    description: Optional[str] = Field(None, max_length=1000, description="Details about the event")
    type: EventType
    due_date: date = Field(..., description="When this is due or happening")
    priority: PriorityLevel = PriorityLevel.medium

    model_config = {"json_schema_extra": {
        "examples": [
            {
                "title": "Linear Algebra Mid-Semester Exam",
                "description": "Covers chapters 1-5",
                "type": "exam",
                "due_date": "2026-06-16",
                "priority": "high",
            }
        ]
    }}


class EventUpdate(BaseModel):
    """Schema for partial update of an event. Only provided fields are updated."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    type: Optional[EventType] = None
    due_date: Optional[date] = None
    priority: Optional[PriorityLevel] = None


class EventResponse(BaseModel):
    """Response schema for a single event."""

    id: str
    user_id: str
    title: str
    description: Optional[str]
    type: EventType
    due_date: date
    priority: PriorityLevel
    created_at: datetime

    model_config = {"from_attributes": True}
