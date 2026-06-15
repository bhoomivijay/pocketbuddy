"""
Savings goal service — CRUD and progress calculations.

Uses Supabase service client to interact with the savings_goals table.
All operations are scoped to the authenticated user_id.
"""

import logging
from datetime import date
from typing import Optional

from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalProgress,
    SavingsGoalResponse,
    SavingsGoalsProgressResponse,
    SavingsGoalUpdate,
)
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "savings_goals"


async def create_savings_goal(user_id: str, data: SavingsGoalCreate) -> SavingsGoalResponse:
    """
    Create a new savings goal.

    Args:
        user_id: Authenticated user's UUID.
        data: Validated goal creation data.

    Returns:
        The created SavingsGoalResponse.
    """
    try:
        client = get_supabase_client()

        insert_data = {
            "user_id": user_id,
            "goal_name": data.goal_name,
            "target_amount": data.target_amount,
            "target_date": data.target_date.isoformat(),
            "current_progress": data.current_progress,
        }

        response = client.table(TABLE).insert(insert_data).execute()

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Savings goal created for user {user_id}: {data.goal_name}")
        return SavingsGoalResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to create savings goal for user {user_id}: {e}")
        raise


async def get_savings_goals(user_id: str) -> list[SavingsGoalResponse]:
    """
    Get all savings goals for a user, ordered by target_date ascending.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        List of savings goals.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("target_date", desc=False)
            .execute()
        )

        return [SavingsGoalResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch savings goals for user {user_id}: {e}")
        raise


async def get_savings_goals_progress(user_id: str) -> SavingsGoalsProgressResponse:
    """
    Calculate progress for all savings goals.

    For each goal computes:
    - percentage_complete
    - remaining_amount
    - days_remaining
    - daily_savings_needed (null if target date has passed)

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        SavingsGoalsProgressResponse with detailed progress per goal.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("target_date", desc=False)
            .execute()
        )

        goals_data = response.data or []
        today = date.today()
        progress_list: list[SavingsGoalProgress] = []
        total_saved = 0.0
        total_target = 0.0

        for row in goals_data:
            target_amount = float(row["target_amount"])
            current_progress = float(row["current_progress"])
            target_date = date.fromisoformat(row["target_date"])

            remaining_amount = max(0.0, target_amount - current_progress)
            percentage_complete = (
                min(100.0, (current_progress / target_amount * 100))
                if target_amount > 0
                else 0.0
            )
            days_remaining = (target_date - today).days

            # Daily savings needed: null if target date has passed
            daily_savings_needed: Optional[float] = None
            if days_remaining > 0 and remaining_amount > 0:
                daily_savings_needed = round(remaining_amount / days_remaining, 2)

            progress_list.append(
                SavingsGoalProgress(
                    id=row["id"],
                    goal_name=row["goal_name"],
                    target_amount=target_amount,
                    current_progress=current_progress,
                    percentage_complete=round(percentage_complete, 1),
                    remaining_amount=round(remaining_amount, 2),
                    target_date=target_date,
                    days_remaining=days_remaining,
                    daily_savings_needed=daily_savings_needed,
                )
            )

            total_saved += current_progress
            total_target += target_amount

        overall_percentage = (
            round(total_saved / total_target * 100, 1) if total_target > 0 else 0.0
        )

        return SavingsGoalsProgressResponse(
            goals=progress_list,
            total_saved=round(total_saved, 2),
            total_target=round(total_target, 2),
            overall_percentage=overall_percentage,
        )

    except Exception as e:
        logger.error(f"Failed to calculate savings progress for user {user_id}: {e}")
        raise


async def update_savings_goal(
    user_id: str, goal_id: str, data: SavingsGoalUpdate
) -> Optional[SavingsGoalResponse]:
    """
    Partially update a savings goal.

    Only fields explicitly provided in the request are updated.

    Args:
        user_id: Authenticated user's UUID (ownership check).
        goal_id: UUID of the goal to update.
        data: Validated partial update data.

    Returns:
        Updated SavingsGoalResponse, or None if not found.
    """
    try:
        client = get_supabase_client()

        # Build update payload from provided fields only
        raw = data.model_dump(exclude_unset=True)
        update_data: dict = {}

        for key, value in raw.items():
            if key == "target_date" and value is not None:
                update_data["target_date"] = value.isoformat()
            else:
                update_data[key] = value

        if not update_data:
            # No fields to update — fetch and return current
            existing = (
                client.table(TABLE)
                .select("*")
                .eq("id", goal_id)
                .eq("user_id", user_id)
                .maybe_single()
                .execute()
            )
            if existing.data is None:
                return None
            return SavingsGoalResponse(**existing.data)

        response = (
            client.table(TABLE)
            .update(update_data)
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(
            f"Savings goal {goal_id} updated for user {user_id}: {list(update_data.keys())}"
        )
        return SavingsGoalResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to update savings goal {goal_id} for user {user_id}: {e}")
        raise


async def delete_savings_goal(user_id: str, goal_id: str) -> bool:
    """
    Delete a savings goal.

    Args:
        user_id: Authenticated user's UUID (ownership check).
        goal_id: UUID of the goal to delete.

    Returns:
        True if deleted, False if not found.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .delete()
            .eq("id", goal_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = len(response.data) > 0 if response.data else False

        if deleted:
            logger.info(f"Savings goal {goal_id} deleted for user {user_id}")
        else:
            logger.debug(f"Savings goal {goal_id} not found for user {user_id}")

        return deleted

    except Exception as e:
        logger.error(f"Failed to delete savings goal {goal_id}: {e}")
        raise
