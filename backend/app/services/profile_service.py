"""
Profile service — CRUD operations for user profiles.

Uses Supabase service client to interact with the profiles table.
All operations are scoped to the authenticated user_id.
"""

import logging
from typing import Optional

from app.schemas.profile import ProfileCreate, ProfileResponse, ProfileUpdate
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

# Table name constant
TABLE = "profiles"


async def get_profile(user_id: str) -> Optional[ProfileResponse]:
    """
    Fetch user profile from Supabase.

    Args:
        user_id: The authenticated user's UUID.

    Returns:
        ProfileResponse if profile exists, None otherwise.
    """
    try:
        client = get_supabase_client()
        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        if response.data is None:
            logger.debug(f"No profile found for user: {user_id}")
            return None

        logger.debug(f"Profile fetched for user: {user_id}")
        return ProfileResponse(**response.data)

    except Exception as e:
        logger.error(f"Failed to fetch profile for user {user_id}: {e}")
        raise


async def create_profile(user_id: str, data: ProfileCreate) -> ProfileResponse:
    """
    Create a new profile for the authenticated user.

    Args:
        user_id: The authenticated user's UUID (becomes the PK).
        data: Validated profile creation data.

    Returns:
        The created ProfileResponse.

    Raises:
        ValueError: If a profile already exists for this user.
        Exception: On database errors.
    """
    try:
        client = get_supabase_client()

        # Check if profile already exists
        existing = (
            client.table(TABLE)
            .select("user_id")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        if existing.data is not None:
            raise ValueError("Profile already exists for this user")

        # Build insert payload
        insert_data = {
            "user_id": user_id,
            "name": data.name,
            "university": data.university,
            "year_of_study": data.year_of_study,
            "monthly_budget": data.monthly_budget,
            "currency": data.currency,
            "timezone": data.timezone,
            "onboarding_completed": False,
        }

        response = (
            client.table(TABLE)
            .insert(insert_data)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Profile created for user: {user_id}")
        return ProfileResponse(**response.data[0])

    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Failed to create profile for user {user_id}: {e}")
        raise


async def update_profile(user_id: str, data: ProfileUpdate) -> ProfileResponse:
    """
    Update existing profile fields.

    Only fields explicitly set in the request body are updated.
    Uses Pydantic's exclude_unset to determine which fields were provided.

    Args:
        user_id: The authenticated user's UUID.
        data: Validated partial update data.

    Returns:
        The updated ProfileResponse.

    Raises:
        ValueError: If no profile exists for this user.
        Exception: On database errors.
    """
    try:
        client = get_supabase_client()

        # Get only the fields that were explicitly provided in the request
        update_data = data.model_dump(exclude_unset=True)

        if not update_data:
            # No fields to update — just return current profile
            current = await get_profile(user_id)
            if current is None:
                raise ValueError("Profile not found")
            return current

        response = (
            client.table(TABLE)
            .update(update_data)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise ValueError("Profile not found")

        logger.info(f"Profile updated for user: {user_id}, fields: {list(update_data.keys())}")
        return ProfileResponse(**response.data[0])

    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Failed to update profile for user {user_id}: {e}")
        raise
