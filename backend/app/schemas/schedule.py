"""
Pydantic schemas for Schedule module.

Database table: schedules
Supports: manual entry, bulk creation, free slot calculation.
AI-based timetable extraction is handled separately (not in this module yet).
"""

from datetime import datetime, time
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class DayOfWeek(str, Enum):
    mon = "mon"
    tue = "tue"
    wed = "wed"
    thu = "thu"
    fri = "fri"
    sat = "sat"
    sun = "sun"


class ScheduleType(str, Enum):
    class_ = "class"
    lab = "lab"
    tutorial = "tutorial"


class ScheduleCreate(BaseModel):
    """Schema for creating a single schedule entry."""

    day_of_week: DayOfWeek
    start_time: time
    end_time: time
    title: str = Field(..., min_length=1, max_length=200)
    location: Optional[str] = Field(None, max_length=200)
    type: ScheduleType = ScheduleType.class_
    semester: Optional[str] = Field(None, max_length=100)

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class ScheduleBulkCreate(BaseModel):
    """Schema for bulk creating schedule entries (e.g., after timetable extraction)."""

    entries: list[ScheduleCreate] = Field(..., min_length=1, max_length=50)


class ScheduleResponse(BaseModel):
    """Response schema for a single schedule entry."""

    id: str
    user_id: str
    day_of_week: DayOfWeek
    start_time: time
    end_time: time
    title: str
    location: Optional[str]
    type: ScheduleType
    semester: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class FreeSlot(BaseModel):
    """A contiguous free time window on a given day."""

    start: time
    end: time
    duration_minutes: int
