"""
Pydantic schemas for Profile module.

Database table: profiles
PK: user_id (references auth.users.id)
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ProfileCreate(BaseModel):
    """Schema for creating a new profile (POST /api/profile)."""

    name: str = Field(..., min_length=1, max_length=100, description="Student's display name")
    university: Optional[str] = Field(None, max_length=200, description="University name")
    year_of_study: Optional[int] = Field(None, ge=1, le=6, description="Year of study (1-6)")
    monthly_budget: float = Field(default=0, ge=0, description="Monthly budget amount")
    currency: str = Field(default="INR", max_length=10, description="Currency code (e.g., INR, USD)")
    timezone: str = Field(default="Asia/Kolkata", max_length=50, description="IANA timezone")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return v.strip()


class ProfileUpdate(BaseModel):
    """Schema for updating an existing profile (PUT /api/profile).
    All fields are optional — only provided fields will be updated.
    """

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    university: Optional[str] = Field(None, max_length=200)
    year_of_study: Optional[int] = Field(None, ge=1, le=6)
    monthly_budget: Optional[float] = Field(None, ge=0)
    currency: Optional[str] = Field(None, max_length=10)
    timezone: Optional[str] = Field(None, max_length=50)
    onboarding_completed: Optional[bool] = None

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.upper().strip()
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip()
        return v


class ProfileResponse(BaseModel):
    """Response schema for profile data returned to the client."""

    user_id: str
    name: str
    university: Optional[str]
    year_of_study: Optional[int]
    monthly_budget: float
    currency: str
    timezone: str
    onboarding_completed: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
