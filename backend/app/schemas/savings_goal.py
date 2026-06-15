"""
Pydantic schemas for Savings Goals module.

Database table: savings_goals
Supports multiple concurrent goals per user.
"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class SavingsGoalCreate(BaseModel):
    """Schema for creating a new savings goal."""

    goal_name: str = Field(..., min_length=1, max_length=100, description="Name of the goal")
    target_amount: float = Field(..., gt=0, description="Total amount to save")
    target_date: date = Field(..., description="Deadline to reach the goal")
    current_progress: float = Field(default=0, ge=0, description="Amount already saved")

    model_config = {"json_schema_extra": {
        "examples": [
            {
                "goal_name": "Goa Trip",
                "target_amount": 12000.00,
                "target_date": "2026-08-01",
                "current_progress": 4500.00,
            }
        ]
    }}


class SavingsGoalUpdate(BaseModel):
    """Schema for partial update of a savings goal. Only provided fields are updated."""

    goal_name: Optional[str] = Field(None, min_length=1, max_length=100)
    target_amount: Optional[float] = Field(None, gt=0)
    target_date: Optional[date] = None
    current_progress: Optional[float] = Field(None, ge=0)


class SavingsGoalResponse(BaseModel):
    """Response schema for a single savings goal."""

    id: str
    user_id: str
    goal_name: str
    target_amount: float
    target_date: date
    current_progress: float
    created_at: datetime

    model_config = {"from_attributes": True}


class SavingsGoalProgress(BaseModel):
    """
    Progress report for a single savings goal.
    Includes calculated fields for frontend display.
    """

    id: str
    goal_name: str
    target_amount: float
    current_progress: float
    percentage_complete: float = Field(description="0-100, how much is saved")
    remaining_amount: float = Field(description="How much more is needed")
    target_date: date
    days_remaining: int = Field(description="Days until target date (negative if past)")
    daily_savings_needed: Optional[float] = Field(
        description="Amount to save per day to reach goal. Null if target date has passed."
    )


class SavingsGoalsProgressResponse(BaseModel):
    """Response containing progress for all savings goals."""

    goals: list[SavingsGoalProgress]
    total_saved: float
    total_target: float
    overall_percentage: float
