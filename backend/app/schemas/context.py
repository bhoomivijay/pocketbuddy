"""
Pydantic schemas for the Context Service output.
This is the normalized context object consumed by AI services.
"""

from datetime import datetime
from pydantic import BaseModel


class FreeSlotContext(BaseModel):
    start: str
    end: str


class BudgetStatus(BaseModel):
    monthly_budget: float
    spent_this_month: float
    remaining: float
    daily_safe_spend: float


class EnergyStatus(BaseModel):
    latest_feeling: str | None
    sleep_hours: float | None
    trend: str  # "improving", "stable", "declining"


class EventContext(BaseModel):
    title: str
    type: str
    due_date: str
    priority: str


class SavingsGoalContext(BaseModel):
    goal_name: str
    target_amount: float
    current_progress: float
    target_date: str


class WeatherContext(BaseModel):
    condition: str | None = None
    temperature: float | None = None
    available: bool = False


class ContextSummary(BaseModel):
    academic_load: str  # "light", "medium", "heavy"
    financial_health: str  # "on_track", "warning", "critical"
    energy_level: str  # feeling or "unknown"
    nearest_deadline: str | None


class UserContext(BaseModel):
    current_time: datetime
    day_of_week: str
    free_slots: list[FreeSlotContext]
    budget_status: BudgetStatus
    energy_status: EnergyStatus
    upcoming_events: list[EventContext]
    savings_goals: list[SavingsGoalContext]
    weather: WeatherContext
    summary: ContextSummary
    cross_domain_signals: list[str] = []  # Deterministic flags for recommendation engine
