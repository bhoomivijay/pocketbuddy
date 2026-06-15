"""
Pydantic schemas for Recommendation module.
Structured output format consumed by frontend.
"""

from enum import Enum
from pydantic import BaseModel


class RecommendationPriority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class RecommendationResponse(BaseModel):
    summary: str
    recommendation: str
    money_tip: str | None = None
    energy_tip: str | None = None
    cross_domain_insight: str | None = None
    priority: RecommendationPriority
