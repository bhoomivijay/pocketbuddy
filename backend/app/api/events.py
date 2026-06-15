"""
Events API routes.

Endpoints:
    POST   /api/events             — Create a new event
    GET    /api/events             — Get all events
    GET    /api/events/upcoming    — Get events due within 7 days
    PUT    /api/events/:id         — Partially update an event
    DELETE /api/events/:id         — Delete an event
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.middleware.auth import CurrentUser
from app.schemas.event import EventCreate, EventResponse, EventUpdate
from app.services import event_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(data: EventCreate, user_id: CurrentUser):
    """
    Create a new event (exam, assignment, project, or generic event).

    Events are one-time deadlines that feed into the recommendation engine
    for deadline-aware suggestions.
    """
    try:
        event = await event_service.create_event(user_id, data)
        return event
    except Exception as e:
        logger.error(f"Error creating event: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create event",
        )


@router.get("", response_model=list[EventResponse])
async def get_events(user_id: CurrentUser):
    """
    Get all events for the user, sorted by due_date ascending.

    Returns all events regardless of whether they are past or future.
    """
    try:
        events = await event_service.get_events(user_id)
        return events
    except Exception as e:
        logger.error(f"Error fetching events: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch events",
        )


@router.get("/upcoming", response_model=list[EventResponse])
async def get_upcoming_events(user_id: CurrentUser):
    """
    Get events due within the next 7 days (inclusive of today).

    Sorted by due_date ascending (soonest deadline first).
    Used by the recommendation engine and the Schedule page.
    """
    try:
        events = await event_service.get_upcoming_events(user_id, days=7)
        return events
    except Exception as e:
        logger.error(f"Error fetching upcoming events: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch upcoming events",
        )


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(event_id: str, data: EventUpdate, user_id: CurrentUser):
    """
    Partially update an event.

    Only fields included in the request body are modified.
    Returns 404 if the event doesn't exist or doesn't belong to the user.
    """
    try:
        event = await event_service.update_event(user_id, event_id, data)

        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )

        return event
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating event: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update event",
        )


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event_id: str, user_id: CurrentUser):
    """
    Delete an event.

    Only deletes if the event belongs to the authenticated user.
    Returns 404 if not found.
    """
    try:
        deleted = await event_service.delete_event(user_id, event_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting event: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete event",
        )
