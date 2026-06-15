"""
Demo Data API routes.

Endpoint:
    POST /api/demo/load — Populate account with realistic demo data.

For hackathon presentations only.
Idempotent: safe to call multiple times.
"""

import logging

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.middleware.auth import CurrentUser
from app.services import demo_data_service

logger = logging.getLogger(__name__)

router = APIRouter()


class DemoLoadResponse(BaseModel):
    """Response schema for demo data loading."""

    message: str
    summary: dict[str, int]


@router.post("/load", response_model=DemoLoadResponse, status_code=status.HTTP_200_OK)
async def load_demo_data(user_id: CurrentUser):
    """
    Populate the current user's account with realistic demo data.

    Behavior:
    - Clears all existing data for the user (idempotent)
    - Inserts: 1 profile, 8 schedules, 3 events, 2 savings goals,
      15 expenses, 5 wellness logs
    - Returns insertion summary

    Safe to call multiple times — always produces a clean, consistent state.
    """
    try:
        summary = await demo_data_service.load_demo_data(user_id)

        return DemoLoadResponse(
            message="Demo data loaded successfully",
            summary=summary,
        )

    except Exception as e:
        logger.error(f"Failed to load demo data: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load demo data: {str(e)}",
        )
