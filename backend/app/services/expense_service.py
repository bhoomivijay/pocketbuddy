"""
Expense service — transaction logging, deletion, and budget calculations.

Uses Supabase service client to interact with the expenses table.
Also reads profiles table to get monthly_budget for summary calculations.
"""

import logging
from datetime import date, timedelta
from calendar import monthrange
from typing import Optional

from app.schemas.expense import (
    CategorySpending,
    ExpenseCategory,
    ExpenseCreate,
    ExpenseResponse,
    ExpenseSummary,
)
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "expenses"
PROFILE_TABLE = "profiles"


async def create_expense(user_id: str, data: ExpenseCreate) -> ExpenseResponse:
    """
    Log a new expense.

    Args:
        user_id: Authenticated user's UUID.
        data: Validated expense creation data.

    Returns:
        The created ExpenseResponse.
    """
    try:
        client = get_supabase_client()

        insert_data = {
            "user_id": user_id,
            "amount": data.amount,
            "category": data.category.value,
            "description": data.description,
            "date": (data.date or date.today()).isoformat(),
        }

        response = client.table(TABLE).insert(insert_data).execute()

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(
            f"Expense created for user {user_id}: ₹{data.amount} [{data.category.value}]"
        )
        return ExpenseResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to create expense for user {user_id}: {e}")
        raise


async def get_expenses(
    user_id: str,
    limit: int = 50,
    offset: int = 0,
    category: Optional[ExpenseCategory] = None,
) -> list[ExpenseResponse]:
    """
    Get expenses for the user, ordered by date descending.

    Args:
        user_id: Authenticated user's UUID.
        limit: Max number of results (default 50).
        offset: Pagination offset.
        category: Optional category filter.

    Returns:
        List of expense records.
    """
    try:
        client = get_supabase_client()

        query = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
        )

        if category is not None:
            query = query.eq("category", category.value)

        query = query.order("date", desc=True).order("created_at", desc=True)
        query = query.range(offset, offset + limit - 1)

        response = query.execute()

        return [ExpenseResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch expenses for user {user_id}: {e}")
        raise


async def delete_expense(user_id: str, expense_id: str) -> bool:
    """
    Delete an expense.

    Args:
        user_id: Authenticated user's UUID (ensures ownership).
        expense_id: UUID of the expense to delete.

    Returns:
        True if deleted, False if not found.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .delete()
            .eq("id", expense_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = len(response.data) > 0 if response.data else False

        if deleted:
            logger.info(f"Expense {expense_id} deleted for user {user_id}")
        else:
            logger.debug(f"Expense {expense_id} not found for user {user_id}")

        return deleted

    except Exception as e:
        logger.error(f"Failed to delete expense {expense_id}: {e}")
        raise


async def get_expense_summary(user_id: str) -> ExpenseSummary:
    """
    Calculate the monthly spending summary.

    Includes:
    - Budget status (budget, spent, remaining, daily safe spend)
    - Category breakdown with percentages
    - Last 10 recent transactions

    Uses the current month (1st to today) for calculations.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        ExpenseSummary with full budget context.
    """
    try:
        client = get_supabase_client()

        # Get user's monthly budget from profile
        profile_response = (
            client.table(PROFILE_TABLE)
            .select("monthly_budget")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        monthly_budget = 0.0
        if profile_response.data:
            monthly_budget = float(profile_response.data.get("monthly_budget", 0))

        # Get current month boundaries
        today = date.today()
        month_start = today.replace(day=1)
        _, days_in_month = monthrange(today.year, today.month)
        month_end = today.replace(day=days_in_month)
        days_remaining = (month_end - today).days + 1  # Including today

        # Fetch all expenses for current month
        month_expenses_response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .gte("date", month_start.isoformat())
            .lte("date", month_end.isoformat())
            .order("date", desc=True)
            .execute()
        )

        month_expenses = month_expenses_response.data or []

        # Calculate totals
        total_spent = sum(float(e["amount"]) for e in month_expenses)
        remaining_budget = monthly_budget - total_spent
        daily_safe_spend = max(0.0, remaining_budget / days_remaining) if days_remaining > 0 else 0.0

        # Category breakdown
        category_totals: dict[str, dict] = {}
        for expense in month_expenses:
            cat = expense["category"]
            if cat not in category_totals:
                category_totals[cat] = {"total": 0.0, "count": 0}
            category_totals[cat]["total"] += float(expense["amount"])
            category_totals[cat]["count"] += 1

        spending_by_category = []
        for cat_name, data in category_totals.items():
            percentage = (data["total"] / total_spent * 100) if total_spent > 0 else 0.0
            spending_by_category.append(
                CategorySpending(
                    category=ExpenseCategory(cat_name),
                    total=round(data["total"], 2),
                    count=data["count"],
                    percentage=round(percentage, 1),
                )
            )

        # Sort by total descending
        spending_by_category.sort(key=lambda x: x.total, reverse=True)

        # Recent transactions (last 10)
        recent = month_expenses[:10]
        recent_transactions = [ExpenseResponse(**row) for row in recent]

        return ExpenseSummary(
            monthly_budget=monthly_budget,
            total_spent=round(total_spent, 2),
            remaining_budget=round(remaining_budget, 2),
            daily_safe_spend=round(daily_safe_spend, 2),
            spending_by_category=spending_by_category,
            recent_transactions=recent_transactions,
            month=today.strftime("%Y-%m"),
            days_remaining=days_remaining,
        )

    except Exception as e:
        logger.error(f"Failed to calculate expense summary for user {user_id}: {e}")
        raise
