"""
Wellness API routes.

Endpoints:
    POST /api/wellness/check-in   — Submit daily wellness check-in (upserts)
    GET  /api/wellness/history     — Get check-in history
    GET  /api/wellness/score       — Get current wellness score and trend
"""

import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.middleware.auth import CurrentUser
from app.schemas.wellness import WellnessCheckIn, WellnessResponse, WellnessScore
from app.services import wellness_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/check-in", response_model=WellnessResponse, status_code=status.HTTP_201_CREATED)
async def create_check_in(data: WellnessCheckIn, user_id: CurrentUser):
    """
    Submit a daily wellness check-in.

    Upsert behavior:
    - If no check-in exists for today → creates a new entry
    - If a check-in already exists for today → updates it

    This ensures one entry per user per day.
    """
    try:
        checkin = await wellness_service.create_check_in(user_id, data)
        return checkin
    except Exception as e:
        logger.error(f"Error creating wellness check-in: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save wellness check-in",
        )


@router.get("/history", response_model=list[WellnessResponse])
async def get_wellness_history(
    user_id: CurrentUser,
    limit: int = Query(30, ge=1, le=90, description="Number of days to return"),
):
    """
    Get wellness check-in history, newest first.

    Default: last 30 days. Max: 90 days.
    """
    try:
        history = await wellness_service.get_wellness_history(user_id, limit=limit)
        return history
    except Exception as e:
        logger.error(f"Error fetching wellness history: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch wellness history",
        )


@router.get("/score", response_model=WellnessScore)
async def get_wellness_score(user_id: CurrentUser):
    """
    Get current wellness score and trend.

    Score (0-100) based on:
    - Sleep: 40 points max
    - Feeling: 40 points max
    - Activity: 20 points max

    Trend compares the latest 5 entries to determine
    if wellness is improving, stable, or declining.
    """
    try:
        score = await wellness_service.get_wellness_score(user_id)
        return score
    except Exception as e:
        logger.error(f"Error calculating wellness score: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate wellness score",
        )
