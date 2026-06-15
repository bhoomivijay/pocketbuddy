"""
Pydantic schemas for Expenses module.

Database table: expenses
Categories: food, transport, entertainment, academic, other
"""

from datetime import date as DateType, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ExpenseCategory(str, Enum):
    food = "food"
    transport = "transport"
    entertainment = "entertainment"
    academic = "academic"
    other = "other"


class ExpenseCreate(BaseModel):
    """Schema for creating a new expense."""

    amount: float = Field(..., gt=0, description="Expense amount (must be positive)")
    category: ExpenseCategory
    description: Optional[str] = Field(None, max_length=300, description="What was this for")
    date: Optional[DateType] = Field(None, description="Date of expense (defaults to today)")

    model_config = {"json_schema_extra": {
        "examples": [
            {
                "amount": 350.00,
                "category": "food",
                "description": "Swiggy — Pizza delivery",
                "date": "2026-06-13",
            }
        ]
    }}


class ExpenseResponse(BaseModel):
    """Response schema for a single expense record."""

    id: str
    user_id: str
    amount: float
    category: ExpenseCategory
    description: Optional[str]
    date: DateType
    created_at: datetime

    model_config = {"from_attributes": True}


class CategorySpending(BaseModel):
    """Spending breakdown for a single category."""

    category: ExpenseCategory
    total: float
    count: int
    percentage: float = Field(description="Percentage of total monthly spending")


class ExpenseSummary(BaseModel):
    """
    Monthly spending summary.
    Provides budget status, breakdown by category, and recent transactions.
    """

    monthly_budget: float
    total_spent: float
    remaining_budget: float
    daily_safe_spend: float = Field(description="How much can be spent per remaining day")
    spending_by_category: list[CategorySpending]
    recent_transactions: list[ExpenseResponse]
    month: str = Field(description="Current month in YYYY-MM format")
    days_remaining: int
