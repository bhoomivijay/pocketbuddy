"""
Schedule service — CRUD operations and free slot calculation.

Uses Supabase service client to interact with the schedules table.
All operations are scoped to the authenticated user_id.
"""

import logging
from datetime import time, date
from typing import Optional

from app.schemas.schedule import (
    DayOfWeek,
    FreeSlot,
    ScheduleCreate,
    ScheduleResponse,
)
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "schedules"

# Configurable day boundaries for free slot calculation
DAY_START = time(8, 0)   # Assume student day starts at 8 AM
DAY_END = time(22, 0)    # Assume student day ends at 10 PM
MIN_FREE_SLOT_MINUTES = 30  # Minimum slot to count as "free time"


def _day_to_python_weekday(day: DayOfWeek) -> int:
    """Convert DayOfWeek enum to Python weekday (0=Monday)."""
    mapping = {
        DayOfWeek.mon: 0,
        DayOfWeek.tue: 1,
        DayOfWeek.wed: 2,
        DayOfWeek.thu: 3,
        DayOfWeek.fri: 4,
        DayOfWeek.sat: 5,
        DayOfWeek.sun: 6,
    }
    return mapping[day]


def _python_weekday_to_day(weekday: int) -> DayOfWeek:
    """Convert Python weekday (0=Monday) to DayOfWeek enum."""
    mapping = {
        0: DayOfWeek.mon,
        1: DayOfWeek.tue,
        2: DayOfWeek.wed,
        3: DayOfWeek.thu,
        4: DayOfWeek.fri,
        5: DayOfWeek.sat,
        6: DayOfWeek.sun,
    }
    return mapping[weekday]


def _time_diff_minutes(t1: time, t2: time) -> int:
    """Calculate difference in minutes between two times (t2 - t1)."""
    return (t2.hour * 60 + t2.minute) - (t1.hour * 60 + t1.minute)


def _parse_time(time_str: str) -> time:
    """Parse a time string like '09:00:00' or '09:00' into a time object."""
    parts = time_str.split(":")
    return time(int(parts[0]), int(parts[1]))


def _calculate_free_slots(classes: list[dict], day_start: time, day_end: time) -> list[FreeSlot]:
    """
    Calculate free time slots given a list of classes for a day.

    Algorithm:
    1. Sort classes by start_time
    2. Walk through the day from day_start to day_end
    3. Gaps between classes (and before first / after last) are free slots
    4. Only include slots >= MIN_FREE_SLOT_MINUTES
    """
    if not classes:
        # Entire day is free
        duration = _time_diff_minutes(day_start, day_end)
        return [FreeSlot(start=day_start, end=day_end, duration_minutes=duration)]

    # Parse and sort classes by start time
    sorted_classes = sorted(
        classes,
        key=lambda c: _parse_time(c["start_time"]),
    )

    free_slots: list[FreeSlot] = []
    current_time = day_start

    for cls in sorted_classes:
        cls_start = _parse_time(cls["start_time"])
        cls_end = _parse_time(cls["end_time"])

        # Gap before this class
        if cls_start > current_time:
            duration = _time_diff_minutes(current_time, cls_start)
            if duration >= MIN_FREE_SLOT_MINUTES:
                free_slots.append(
                    FreeSlot(start=current_time, end=cls_start, duration_minutes=duration)
                )

        # Move current time past this class
        if cls_end > current_time:
            current_time = cls_end

    # Gap after last class until day end
    if current_time < day_end:
        duration = _time_diff_minutes(current_time, day_end)
        if duration >= MIN_FREE_SLOT_MINUTES:
            free_slots.append(
                FreeSlot(start=current_time, end=day_end, duration_minutes=duration)
            )

    return free_slots


# ============================================================================
# CRUD OPERATIONS
# ============================================================================


async def create_schedule_entry(user_id: str, data: ScheduleCreate) -> ScheduleResponse:
    """
    Create a single schedule entry.

    Args:
        user_id: Authenticated user's UUID.
        data: Validated schedule creation data.

    Returns:
        The created ScheduleResponse.
    """
    try:
        client = get_supabase_client()

        insert_data = {
            "user_id": user_id,
            "day_of_week": data.day_of_week.value,
            "start_time": data.start_time.strftime("%H:%M"),
            "end_time": data.end_time.strftime("%H:%M"),
            "title": data.title,
            "location": data.location,
            "type": data.type.value,
            "semester": data.semester,
        }

        response = client.table(TABLE).insert(insert_data).execute()

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Schedule entry created for user {user_id}: {data.title}")
        return ScheduleResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to create schedule entry for user {user_id}: {e}")
        raise


async def create_schedule_bulk(user_id: str, entries: list[ScheduleCreate]) -> list[ScheduleResponse]:
    """
    Bulk create schedule entries (e.g., after timetable extraction).

    Args:
        user_id: Authenticated user's UUID.
        entries: List of validated schedule entries.

    Returns:
        List of created ScheduleResponse objects.
    """
    try:
        client = get_supabase_client()

        insert_data = [
            {
                "user_id": user_id,
                "day_of_week": entry.day_of_week.value,
                "start_time": entry.start_time.strftime("%H:%M"),
                "end_time": entry.end_time.strftime("%H:%M"),
                "title": entry.title,
                "location": entry.location,
                "type": entry.type.value,
                "semester": entry.semester,
            }
            for entry in entries
        ]

        response = client.table(TABLE).insert(insert_data).execute()

        if not response.data:
            raise Exception("Bulk insert returned no data")

        logger.info(f"Bulk created {len(entries)} schedule entries for user {user_id}")
        return [ScheduleResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to bulk create schedule entries for user {user_id}: {e}")
        raise


async def get_schedule(user_id: str, day: Optional[DayOfWeek] = None) -> list[ScheduleResponse]:
    """
    Fetch schedule entries for a user.

    Args:
        user_id: Authenticated user's UUID.
        day: Optional day filter. If None, returns full week.

    Returns:
        List of schedule entries, ordered by day and start_time.
    """
    try:
        client = get_supabase_client()

        query = client.table(TABLE).select("*").eq("user_id", user_id)

        if day is not None:
            query = query.eq("day_of_week", day.value)

        query = query.order("day_of_week").order("start_time")
        response = query.execute()

        return [ScheduleResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch schedule for user {user_id}: {e}")
        raise


async def delete_schedule_entry(user_id: str, schedule_id: str) -> bool:
    """
    Delete a single schedule entry.

    Args:
        user_id: Authenticated user's UUID (ensures ownership).
        schedule_id: The UUID of the schedule entry to delete.

    Returns:
        True if deleted, False if not found.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .delete()
            .eq("id", schedule_id)
            .eq("user_id", user_id)
            .execute()
        )

        deleted = len(response.data) > 0 if response.data else False

        if deleted:
            logger.info(f"Schedule entry {schedule_id} deleted for user {user_id}")
        else:
            logger.debug(f"Schedule entry {schedule_id} not found for user {user_id}")

        return deleted

    except Exception as e:
        logger.error(f"Failed to delete schedule entry {schedule_id}: {e}")
        raise


async def get_free_slots(user_id: str, target_day: Optional[DayOfWeek] = None) -> list[FreeSlot]:
    """
    Calculate free time slots for a given day (defaults to today).

    Algorithm:
    1. Determine the target day (today if not specified)
    2. Fetch all classes for that day
    3. Calculate gaps between classes within DAY_START–DAY_END
    4. Return only slots >= MIN_FREE_SLOT_MINUTES

    Args:
        user_id: Authenticated user's UUID.
        target_day: Specific day to check. Defaults to today.

    Returns:
        List of FreeSlot objects for the target day.
    """
    try:
        # Default to today
        if target_day is None:
            today_weekday = date.today().weekday()
            target_day = _python_weekday_to_day(today_weekday)

        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("start_time, end_time")
            .eq("user_id", user_id)
            .eq("day_of_week", target_day.value)
            .order("start_time")
            .execute()
        )

        classes = response.data if response.data else []
        free_slots = _calculate_free_slots(classes, DAY_START, DAY_END)

        logger.debug(
            f"Free slots for user {user_id} on {target_day.value}: {len(free_slots)} slots"
        )
        return free_slots

    except Exception as e:
        logger.error(f"Failed to calculate free slots for user {user_id}: {e}")
        raise
