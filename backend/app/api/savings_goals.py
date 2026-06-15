"""
Savings Goals API routes.

Endpoints:
    POST   /api/savings-goals             — Create a new savings goal
    GET    /api/savings-goals             — Get all savings goals
    GET    /api/savings-goals/progress    — Get progress report for all goals
    PUT    /api/savings-goals/:id         — Partially update a goal
    DELETE /api/savings-goals/:id         — Delete a goal
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.middleware.auth import CurrentUser
from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalResponse,
    SavingsGoalsProgressResponse,
    SavingsGoalUpdate,
)
from app.services import savings_goal_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=SavingsGoalResponse, status_code=status.HTTP_201_CREATED)
async def create_savings_goal(data: SavingsGoalCreate, user_id: CurrentUser):
    """
    Create a new savings goal.

    Examples: Goa Trip, New Laptop, Emergency Fund, Headphones.
    Multiple concurrent goals are supported.
    """
    try:
        goal = await savings_goal_service.create_savings_goal(user_id, data)
        return goal
    except Exception as e:
        logger.error(f"Error creating savings goal: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create savings goal",
        )


@router.get("", response_model=list[SavingsGoalResponse])
async def get_savings_goals(user_id: CurrentUser):
    """
    Get all savings goals for the user, sorted by target_date ascending.
    """
    try:
        goals = await savings_goal_service.get_savings_goals(user_id)
        return goals
    except Exception as e:
        logger.error(f"Error fetching savings goals: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch savings goals",
        )


@router.get("/progress", response_model=SavingsGoalsProgressResponse)
async def get_savings_goals_progress(user_id: CurrentUser):
    """
    Get detailed progress report for all savings goals.

    For each goal returns:
    - percentage_complete (0-100)
    - remaining_amount
    - days_remaining (negative if overdue)
    - daily_savings_needed (null if target date has passed)

    Also includes overall totals across all goals.
    """
    try:
        progress = await savings_goal_service.get_savings_goals_progress(user_id)
        return progress
    except Exception as e:
        logger.error(f"Error calculating savings progress: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate savings progress",
        )


@router.put("/{goal_id}", response_model=SavingsGoalResponse)
async def update_savings_goal(goal_id: str, data: SavingsGoalUpdate, user_id: CurrentUser):
    """
    Partially update a savings goal.

    Common use: updating current_progress when the student saves money.
    Only fields included in the request body are modified.
    Returns 404 if the goal doesn't exist or doesn't belong to the user.
    """
    try:
        goal = await savings_goal_service.update_savings_goal(user_id, goal_id, data)

        if goal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Savings goal not found",
            )

        return goal
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating savings goal: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update savings goal",
        )


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_savings_goal(goal_id: str, user_id: CurrentUser):
    """
    Delete a savings goal.

    Only deletes if the goal belongs to the authenticated user.
    Returns 404 if not found.
    """
    try:
        deleted = await savings_goal_service.delete_savings_goal(user_id, goal_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Savings goal not found",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting savings goal: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete savings goal",
        )
