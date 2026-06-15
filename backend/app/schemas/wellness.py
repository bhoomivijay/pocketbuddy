"""
Pydantic schemas for Wellness (energy check-in) module.

Database table: energy_logs
Unique constraint: one check-in per user per day (upsert behavior).
"""

from datetime import date as DateType, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FeelingType(str, Enum):
    great = "great"
    good = "good"
    neutral = "neutral"
    tired = "tired"
    stressed = "stressed"


class ActivityLevel(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class WellnessCheckIn(BaseModel):
    """Schema for creating/updating a daily wellness check-in."""

    feeling: FeelingType
    sleep_hours: Optional[float] = Field(None, ge=0, le=24, description="Hours slept last night")
    activity_level: Optional[ActivityLevel] = None
    notes: Optional[str] = Field(None, max_length=500, description="Optional notes about the day")

    model_config = {"json_schema_extra": {
        "examples": [
            {
                "feeling": "good",
                "sleep_hours": 7.0,
                "activity_level": "medium",
                "notes": "Productive morning, finished half the assignment",
            }
        ]
    }}


class WellnessResponse(BaseModel):
    """Response schema for a single wellness check-in."""

    id: str
    user_id: str
    date: DateType
    feeling: FeelingType
    sleep_hours: Optional[float]
    activity_level: Optional[ActivityLevel]
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ScoreBreakdown(BaseModel):
    """Breakdown of how the wellness score was calculated."""

    sleep_points: int = Field(ge=0, le=40)
    feeling_points: int = Field(ge=0, le=40)
    activity_points: int = Field(ge=0, le=20)


class WellnessScore(BaseModel):
    """
    Computed wellness score and trend.

    Score: 0-100 based on sleep + feeling + activity.
    Trend: comparing latest 5 entries.
    """

    score: int = Field(ge=0, le=100, description="Composite wellness score (0-100)")
    trend: str = Field(description="'improving', 'stable', or 'declining'")
    latest_checkin: Optional[WellnessResponse] = None
    score_breakdown: Optional[ScoreBreakdown] = None
