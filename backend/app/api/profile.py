"""
Profile API routes.

Endpoints:
    POST /api/profile     — Create profile on first login
    GET  /api/profile     — Fetch current user's profile
    PUT  /api/profile     — Update profile fields
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.middleware.auth import CurrentUser
from app.schemas.profile import ProfileCreate, ProfileUpdate, ProfileResponse
from app.services import profile_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(data: ProfileCreate, user_id: CurrentUser):
    """
    Create a profile on first login.

    Called once during onboarding. Will return 409 if profile already exists.
    """
    try:
        profile = await profile_service.create_profile(user_id, data)
        return profile
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Unexpected error creating profile: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create profile",
        )


@router.get("", response_model=ProfileResponse)
async def get_profile(user_id: CurrentUser):
    """
    Get the current user's profile.

    Returns 404 if the user hasn't completed onboarding yet.
    """
    try:
        profile = await profile_service.get_profile(user_id)

        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found. Complete onboarding first.",
            )

        return profile
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error fetching profile: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch profile",
        )


@router.put("", response_model=ProfileResponse)
async def update_profile(data: ProfileUpdate, user_id: CurrentUser):
    """
    Update the current user's profile.

    Only fields included in the request body will be updated.
    Returns 404 if no profile exists.
    """
    try:
        profile = await profile_service.update_profile(user_id, data)
        return profile
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Unexpected error updating profile: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile",
        )
