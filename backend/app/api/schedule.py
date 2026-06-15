"""
Schedule API routes.

Endpoints:
    POST /api/schedule              — Create a single schedule entry
    POST /api/schedule/bulk         — Bulk create entries
    GET  /api/schedule              — Get full weekly schedule (optional day filter)
    GET  /api/schedule/free-slots   — Get today's free time slots
    DELETE /api/schedule/:id        — Delete a schedule entry

Note: POST /api/schedule/upload (AI timetable extraction) is not yet implemented.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, UploadFile, File, status

from app.middleware.auth import CurrentUser
from app.schemas.schedule import (
    DayOfWeek,
    FreeSlot,
    ScheduleBulkCreate,
    ScheduleCreate,
    ScheduleResponse,
    ScheduleType,
)
from app.services import schedule_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload", response_model=list[ScheduleResponse], status_code=status.HTTP_201_CREATED)
async def upload_timetable(user_id: CurrentUser, file: UploadFile = File(...)):
    """
    Upload a timetable image/screenshot for AI extraction (Gemini).

    1. Validate file type (image only)
    2. Read bytes, call Gemini multimodal to extract entries
    3. Validate + bulk-insert into schedules
    4. Return the created entries
    """
    from app.utils.gemini import extract_timetable

    content_type = (file.content_type or "").lower()
    supported = ("image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif")
    if content_type not in supported:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{content_type}'. Upload a PNG, JPEG, or WebP image.",
        )

    media_type = "image/jpeg" if content_type == "image/jpg" else content_type

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    try:
        extracted = extract_timetable(image_bytes, media_type=media_type)
    except Exception as e:
        logger.error(f"Timetable extraction error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI extraction service is unavailable. Check Gemini configuration.",
        )

    if not extracted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Couldn't read any classes from that image. Try a clearer screenshot or add classes manually.",
        )

    entries: list[ScheduleCreate] = []
    for item in extracted:
        try:
            entries.append(
                ScheduleCreate(
                    day_of_week=DayOfWeek(item["day_of_week"]),
                    start_time=item["start_time"],
                    end_time=item["end_time"],
                    title=item["title"],
                    location=item.get("location"),
                    type=ScheduleType(item.get("type", "class")),
                    semester=item.get("semester"),
                )
            )
        except Exception as e:
            logger.debug(f"Skipping invalid extracted entry {item}: {e}")
            continue

    if not entries:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Extracted data wasn't valid. Try a clearer image or add classes manually.",
        )

    try:
        return await schedule_service.create_schedule_bulk(user_id, entries)
    except Exception as e:
        logger.error(f"Failed to save extracted timetable: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save extracted schedule.",
        )


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule_entry(data: ScheduleCreate, user_id: CurrentUser):
    """
    Create a single schedule entry.

    Use this for manually adding individual classes.
    For bulk import, use POST /api/schedule/bulk.
    """
    try:
        entry = await schedule_service.create_schedule_entry(user_id, data)
        return entry
    except Exception as e:
        logger.error(f"Error creating schedule entry: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create schedule entry",
        )


@router.post("/bulk", response_model=list[ScheduleResponse], status_code=status.HTTP_201_CREATED)
async def create_schedule_bulk(data: ScheduleBulkCreate, user_id: CurrentUser):
    """
    Bulk create schedule entries.

    Accepts 1–50 entries at once. Useful after timetable extraction
    or manual full-schedule setup.
    """
    try:
        entries = await schedule_service.create_schedule_bulk(user_id, data.entries)
        return entries
    except Exception as e:
        logger.error(f"Error bulk creating schedule: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create schedule entries",
        )


@router.get("", response_model=list[ScheduleResponse])
async def get_schedule(
    user_id: CurrentUser,
    day: Optional[DayOfWeek] = Query(None, description="Filter by day of week"),
):
    """
    Get the user's schedule.

    Without ?day parameter: returns full weekly schedule.
    With ?day=mon: returns only Monday's classes.
    Results are ordered by day and start time.
    """
    try:
        entries = await schedule_service.get_schedule(user_id, day=day)
        return entries
    except Exception as e:
        logger.error(f"Error fetching schedule: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch schedule",
        )


@router.get("/free-slots", response_model=list[FreeSlot])
async def get_free_slots(
    user_id: CurrentUser,
    day: Optional[DayOfWeek] = Query(None, description="Day to check (defaults to today)"),
):
    """
    Get free time slots for a day.

    Calculates gaps between classes within 8:00 AM – 10:00 PM.
    Only returns slots >= 30 minutes.
    Defaults to today if no day is specified.
    """
    try:
        slots = await schedule_service.get_free_slots(user_id, target_day=day)
        return slots
    except Exception as e:
        logger.error(f"Error calculating free slots: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate free slots",
        )


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule_entry(schedule_id: str, user_id: CurrentUser):
    """
    Delete a single schedule entry.

    Only deletes if the entry belongs to the authenticated user.
    Returns 404 if not found or not owned by user.
    """
    try:
        deleted = await schedule_service.delete_schedule_entry(user_id, schedule_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Schedule entry not found",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting schedule entry: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete schedule entry",
        )
