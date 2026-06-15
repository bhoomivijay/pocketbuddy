"""
Wellness service — daily check-ins, scoring, and trend calculation.

Uses Supabase service client to interact with the energy_logs table.
Implements upsert logic: one check-in per user per day.

Scoring system (0-100):
  Sleep:    max 40 points
  Feeling:  max 40 points
  Activity: max 20 points

Trend: compares latest 5 entries' scores to determine direction.
"""

import logging
from datetime import date
from typing import Optional

from app.schemas.wellness import (
    ActivityLevel,
    FeelingType,
    ScoreBreakdown,
    WellnessCheckIn,
    WellnessResponse,
    WellnessScore,
)
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "energy_logs"

# ============================================================================
# SCORING CONSTANTS
# ============================================================================

SLEEP_SCORE_MAP: dict[int, int] = {
    8: 40,
    7: 35,
    6: 30,
    5: 20,
    # < 5 hours = 10
}

FEELING_SCORE_MAP: dict[FeelingType, int] = {
    FeelingType.great: 40,
    FeelingType.good: 32,
    FeelingType.neutral: 24,
    FeelingType.tired: 12,
    FeelingType.stressed: 5,
}

ACTIVITY_SCORE_MAP: dict[ActivityLevel, int] = {
    ActivityLevel.high: 20,
    ActivityLevel.medium: 12,
    ActivityLevel.low: 5,
}


# ============================================================================
# SCORING FUNCTIONS
# ============================================================================


def _calc_sleep_points(sleep_hours: Optional[float]) -> int:
    """Calculate sleep points (0-40) based on hours slept."""
    if sleep_hours is None:
        return 20  # Default to neutral if not provided

    rounded = int(round(sleep_hours))
    if rounded >= 8:
        return 40
    elif rounded == 7:
        return 35
    elif rounded == 6:
        return 30
    elif rounded == 5:
        return 20
    else:
        return 10


def _calc_feeling_points(feeling: FeelingType) -> int:
    """Calculate feeling points (0-40)."""
    return FEELING_SCORE_MAP.get(feeling, 24)


def _calc_activity_points(activity_level: Optional[ActivityLevel]) -> int:
    """Calculate activity points (0-20)."""
    if activity_level is None:
        return 10  # Default to neutral if not provided
    return ACTIVITY_SCORE_MAP.get(activity_level, 10)


def _calc_score(entry: dict) -> int:
    """Calculate composite wellness score for a single entry."""
    sleep_pts = _calc_sleep_points(
        float(entry["sleep_hours"]) if entry.get("sleep_hours") is not None else None
    )
    feeling_pts = _calc_feeling_points(FeelingType(entry["feeling"]))
    activity_pts = _calc_activity_points(
        ActivityLevel(entry["activity_level"]) if entry.get("activity_level") else None
    )
    return min(100, sleep_pts + feeling_pts + activity_pts)


def _calc_score_breakdown(entry: dict) -> ScoreBreakdown:
    """Calculate detailed score breakdown for a single entry."""
    return ScoreBreakdown(
        sleep_points=_calc_sleep_points(
            float(entry["sleep_hours"]) if entry.get("sleep_hours") is not None else None
        ),
        feeling_points=_calc_feeling_points(FeelingType(entry["feeling"])),
        activity_points=_calc_activity_points(
            ActivityLevel(entry["activity_level"]) if entry.get("activity_level") else None
        ),
    )


def _calc_trend(entries: list[dict]) -> str:
    """
    Calculate trend from the latest entries.

    Compares the average of the first half vs the second half of entries.
    - If recent half is higher → "improving"
    - If recent half is lower → "declining"
    - Otherwise → "stable"

    Requires at least 2 entries for meaningful comparison.
    """
    if len(entries) < 2:
        return "stable"

    scores = [_calc_score(e) for e in entries]

    # Latest entries are first (ordered by date desc)
    # Split: recent vs older
    midpoint = len(scores) // 2
    recent_avg = sum(scores[:midpoint]) / midpoint
    older_avg = sum(scores[midpoint:]) / (len(scores) - midpoint)

    diff = recent_avg - older_avg

    if diff > 5:
        return "improving"
    elif diff < -5:
        return "declining"
    else:
        return "stable"


# ============================================================================
# CRUD OPERATIONS
# ============================================================================


async def create_check_in(user_id: str, data: WellnessCheckIn) -> WellnessResponse:
    """
    Create or update today's wellness check-in.

    Upsert behavior: if an entry exists for today, update it.
    Otherwise, create a new entry.

    Args:
        user_id: Authenticated user's UUID.
        data: Validated check-in data.

    Returns:
        The created/updated WellnessResponse.
    """
    try:
        client = get_supabase_client()
        today = date.today().isoformat()

        # Check if today's entry already exists
        existing = (
            client.table(TABLE)
            .select("id")
            .eq("user_id", user_id)
            .eq("date", today)
            .maybe_single()
            .execute()
        )

        payload = {
            "feeling": data.feeling.value,
            "sleep_hours": data.sleep_hours,
            "activity_level": data.activity_level.value if data.activity_level else None,
            "notes": data.notes,
        }

        if existing.data:
            # Update existing entry
            entry_id = existing.data["id"]
            response = (
                client.table(TABLE)
                .update(payload)
                .eq("id", entry_id)
                .execute()
            )
            logger.info(f"Wellness check-in updated for user {user_id} (today)")
        else:
            # Create new entry
            payload["user_id"] = user_id
            payload["date"] = today
            response = client.table(TABLE).insert(payload).execute()
            logger.info(f"Wellness check-in created for user {user_id} (today)")

        if not response.data:
            raise Exception("Upsert returned no data")

        return WellnessResponse(**response.data[0])

    except Exception as e:
        logger.error(f"Failed to upsert wellness check-in for user {user_id}: {e}")
        raise


async def get_wellness_history(user_id: str, limit: int = 30) -> list[WellnessResponse]:
    """
    Get wellness check-in history, ordered by date descending.

    Args:
        user_id: Authenticated user's UUID.
        limit: Max results (default 30 days).

    Returns:
        List of WellnessResponse objects.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("date", desc=True)
            .limit(limit)
            .execute()
        )

        return [WellnessResponse(**row) for row in response.data]

    except Exception as e:
        logger.error(f"Failed to fetch wellness history for user {user_id}: {e}")
        raise


async def get_wellness_score(user_id: str) -> WellnessScore:
    """
    Calculate current wellness score and trend.

    Score: based on the latest check-in (sleep + feeling + activity).
    Trend: based on the latest 5 entries.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        WellnessScore with score, trend, latest check-in, and breakdown.
    """
    try:
        client = get_supabase_client()

        # Fetch latest 5 entries for trend calculation
        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("date", desc=True)
            .limit(5)
            .execute()
        )

        entries = response.data or []

        if not entries:
            # No check-ins yet
            return WellnessScore(
                score=50,  # Neutral default
                trend="stable",
                latest_checkin=None,
                score_breakdown=None,
            )

        # Latest entry for current score
        latest = entries[0]
        score = _calc_score(latest)
        breakdown = _calc_score_breakdown(latest)
        trend = _calc_trend(entries)

        return WellnessScore(
            score=score,
            trend=trend,
            latest_checkin=WellnessResponse(**latest),
            score_breakdown=breakdown,
        )

    except Exception as e:
        logger.error(f"Failed to calculate wellness score for user {user_id}: {e}")
        raise
