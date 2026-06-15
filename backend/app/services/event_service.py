"""
Event service — CRUD for exams, assignments, projects, and deadlines.

Uses Supabase service client to interact with the events table.
All operations are scoped to the authenticated user_id.
"""

import logging
from datetime import date, timedelta
from typing import Optional

from app.schemas.event import EventCreate, EventResponse, EventUpdate
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "events"


async def create_event(user_id: str, data: EventCreate) -> EventResponse:
    """
    Create a new event.

    Args:
        user_id: Authenticated user's UUID.
        data: Validated event creation data.

    Returns:
        The created EventResponse.
    """
    try:
        client = get_supabase_client()

        insert_data = {
            "user_id": user_id,
            "title": data.title,
            "description": data.description,
            "type": data.type.value,
            "due_date": data.due_date.isoformat(),
            "priority": data.priority.value,
        }

        response = client.table(TABLE).insert(insert_data).execute()

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Event created for user {user_id}: {data.title} [{data.type.value}]")
        return EventResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to create event for user {user_id}: {e}")
        raise


async def get_events(user_id: str) -> list[EventResponse]:
    """
    Get all events for a user, sorted by due_date ascending.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        List of events ordered by due date (soonest first).
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("due_date", desc=False)
            .execute()
        )

        return [EventResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch events for user {user_id}: {e}")
        raise


async def get_upcoming_events(user_id: str, days: int = 7) -> list[EventResponse]:
    """
    Get events due within the next N days (inclusive of today).

    Args:
        user_id: Authenticated user's UUID.
        days: Look-ahead window (default 7 days).

    Returns:
        List of upcoming events sorted by due date ascending.
    """
    try:
        client = get_supabase_client()

        today = date.today()
        end_date = today + timedelta(days=days)

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .gte("due_date", today.isoformat())
            .lte("due_date", end_date.isoformat())
            .order("due_date", desc=False)
            .execute()
        )

        return [EventResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch upcoming events for user {user_id}: {e}")
        raise


async def update_event(user_id: str, event_id: str, data: EventUpdate) -> Optional[EventResponse]:
    """
    Partially update an event.

    Only fields explicitly provided in the request are updated.

    Args:
        user_id: Authenticated user's UUID (ownership check).
        event_id: UUID of the event to update.
        data: Validated partial update data.

    Returns:
        Updated EventResponse, or None if not found.
    """
    try:
        client = get_supabase_client()

        # Build update payload from provided fields only
        update_data = {}
        raw = data.model_dump(exclude_unset=True)

        for key, value in raw.items():
            if key == "type" and value is not None:
                update_data["type"] = value
            elif key == "priority" and value is not None:
                update_data["priority"] = value
            elif key == "due_date" and value is not None:
                update_data["due_date"] = value.isoformat()
            else:
                update_data[key] = value

        if not update_data:
            # No fields to update — fetch and return current
            existing = (
                client.table(TABLE)
                .select("*")
                .eq("id", event_id)
                .eq("user_id", user_id)
                .maybe_single()
                .execute()
            )
            if existing.data is None:
                return None
            return EventResponse(**existing.data)

        response = (
            client.table(TABLE)
            .update(update_data)
            .eq("id", event_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(f"Event {event_id} updated for user {user_id}: {list(update_data.keys())}")
        return EventResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to update event {event_id} for user {user_id}: {e}")
        raise


async def delete_event(user_id: str, event_id: str) -> bool:
    """
    Delete an event.

    Args:
        user_id: Authenticated user's UUID (ownership check).
        event_id: UUID of the event to delete.

    Returns:
        True if deleted, False if not found.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .delete()
            .eq("id", event_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = len(response.data) > 0 if response.data else False

        if deleted:
            logger.info(f"Event {event_id} deleted for user {user_id}")
        else:
            logger.debug(f"Event {event_id} not found for user {user_id}")

        return deleted

    except Exception as e:
        logger.error(f"Failed to delete event {event_id}: {e}")
        raise
