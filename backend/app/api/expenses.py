"""
Expenses API routes.

Endpoints:
    POST   /api/expenses           — Log a new expense
    GET    /api/expenses           — Get expenses (paginated, filterable)
    GET    /api/expenses/summary   — Monthly spending summary with budget status
    DELETE /api/expenses/:id       — Delete an expense
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.middleware.auth import CurrentUser
from app.schemas.expense import (
    ExpenseCategory,
    ExpenseCreate,
    ExpenseResponse,
    ExpenseSummary,
)
from app.services import expense_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
async def create_expense(data: ExpenseCreate, user_id: CurrentUser):
    """
    Log a new expense.

    If date is not provided, defaults to today.
    Amount must be positive.
    """
    try:
        expense = await expense_service.create_expense(user_id, data)
        return expense
    except Exception as e:
        logger.error(f"Error creating expense: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create expense",
        )


@router.get("", response_model=list[ExpenseResponse])
async def get_expenses(
    user_id: CurrentUser,
    limit: int = Query(50, ge=1, le=100, description="Max results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    category: Optional[ExpenseCategory] = Query(None, description="Filter by category"),
):
    """
    Get the user's expenses, ordered by date (newest first).

    Supports pagination and optional category filter.
    """
    try:
        expenses = await expense_service.get_expenses(
            user_id, limit=limit, offset=offset, category=category
        )
        return expenses
    except Exception as e:
        logger.error(f"Error fetching expenses: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch expenses",
        )


@router.get("/summary", response_model=ExpenseSummary)
async def get_expense_summary(user_id: CurrentUser):
    """
    Get the monthly spending summary.

    Includes:
    - Budget status (budget, spent, remaining, daily safe spend)
    - Breakdown by category with percentages
    - Last 10 recent transactions
    - Days remaining in the month
    """
    try:
        summary = await expense_service.get_expense_summary(user_id)
        return summary
    except Exception as e:
        logger.error(f"Error calculating expense summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate expense summary",
        )


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(expense_id: str, user_id: CurrentUser):
    """
    Delete an expense.

    Only deletes if the expense belongs to the authenticated user.
    Returns 404 if not found.
    """
    try:
        deleted = await expense_service.delete_expense(user_id, expense_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expense not found",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting expense: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete expense",
        )
