"""
Context Service — centralized context aggregation for AI services.

This is the SINGLE SOURCE OF TRUTH for all user context.
Both recommendation_service and chat_service depend exclusively on this.
No other module should aggregate context independently.

Responsibilities:
1. Aggregate data from all domain services
2. Compute derived insights (academic_load, financial_health, energy_level)
3. Return a deterministic, strongly-typed UserContext object
4. Handle missing data gracefully with sensible defaults
5. Never call AI — this is pure data aggregation and rule evaluation

Input services:
- profile_service
- schedule_service
- event_service
- expense_service
- wellness_service
- savings_goal_service
- weather_service (optional, graceful fail)
"""

import logging
from datetime import date, datetime, timezone, timedelta
from typing import Optional

from app.schemas.context import (
    BudgetStatus,
    ContextSummary,
    EnergyStatus,
    EventContext,
    FreeSlotContext,
    SavingsGoalContext,
    UserContext,
    WeatherContext,
)
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

# ============================================================================
# CONSTANTS
# ============================================================================

# Day of week mapping (Python weekday → string)
WEEKDAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
WEEKDAY_TO_ENUM = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# Academic load thresholds (classes per day)
ACADEMIC_LOAD_HEAVY = 4  # 4+ classes = heavy
ACADEMIC_LOAD_MEDIUM = 2  # 2-3 classes = medium
# < 2 classes = light

# Financial health thresholds (% of budget remaining)
FINANCIAL_CRITICAL_THRESHOLD = 0.15  # < 15% remaining = critical
FINANCIAL_WARNING_THRESHOLD = 0.30   # < 30% remaining = warning
# >= 30% remaining = on_track


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def _get_today_day_enum() -> str:
    """Get today's day as the enum value (mon, tue, etc.)."""
    return WEEKDAY_TO_ENUM[date.today().weekday()]


def _get_today_day_name() -> str:
    """Get today's full day name."""
    return WEEKDAY_NAMES[date.today().weekday()]


def _calculate_academic_load(classes_today: int, total_weekly: int) -> str:
    """
    Determine academic load based on today's class count.

    Rules:
    - 4+ classes today → heavy
    - 2-3 classes today → medium
    - 0-1 classes today → light
    """
    if classes_today >= ACADEMIC_LOAD_HEAVY:
        return "heavy"
    elif classes_today >= ACADEMIC_LOAD_MEDIUM:
        return "medium"
    else:
        return "light"


def _calculate_financial_health(monthly_budget: float, remaining: float) -> str:
    """
    Determine financial health status.

    Rules:
    - < 15% remaining → critical
    - < 30% remaining → warning
    - >= 30% remaining → on_track
    - If no budget set (0), default to on_track
    """
    if monthly_budget <= 0:
        return "on_track"

    ratio = remaining / monthly_budget

    if ratio < FINANCIAL_CRITICAL_THRESHOLD:
        return "critical"
    elif ratio < FINANCIAL_WARNING_THRESHOLD:
        return "warning"
    else:
        return "on_track"


def _format_nearest_deadline(events: list[dict], today: date) -> Optional[str]:
    """
    Format the nearest deadline as a human-readable string.

    Examples:
    - "DSA Assignment (tomorrow)"
    - "Math Exam (in 3 days)"
    - "Physics Report (today)"
    """
    if not events:
        return None

    # Events should already be sorted by due_date ascending
    nearest = events[0]
    title = nearest.get("title", "Event")
    due_date_str = nearest.get("due_date", "")

    try:
        due = date.fromisoformat(due_date_str) if isinstance(due_date_str, str) else due_date_str
        days_away = (due - today).days

        if days_away == 0:
            time_label = "today"
        elif days_away == 1:
            time_label = "tomorrow"
        else:
            time_label = f"in {days_away} days"

        return f"{title} ({time_label})"
    except (ValueError, TypeError):
        return f"{title}"


def _compute_cross_domain_signals(
    upcoming_events: list[dict],
    budget_status: "BudgetStatus",
    energy_status: "EnergyStatus",
    free_slots: list["FreeSlotContext"],
    savings_goal_contexts: list["SavingsGoalContext"],
    academic_load: str,
    financial_health: str,
    today: date,
) -> list[str]:
    """
    Compute deterministic cross-domain signals.

    These flags combine information from 2+ context areas to identify
    non-obvious situations the recommendation engine should address.

    Signals are simple string flags — the fallback/AI engine interprets them.
    """
    signals: list[str] = []

    # --- DEADLINE + WELLNESS ---
    # Exam/assignment soon AND student is stressed or tired
    has_urgent_deadline = False
    for event in upcoming_events:
        try:
            due = date.fromisoformat(event.get("due_date", ""))
            days_away = (due - today).days
            if days_away <= 2 and event.get("priority") == "high":
                has_urgent_deadline = True
                break
        except (ValueError, TypeError):
            continue

    if has_urgent_deadline and energy_status.latest_feeling in ("stressed", "tired"):
        signals.append("exam_soon_and_stressed")

    if has_urgent_deadline and energy_status.latest_feeling in ("great", "good"):
        signals.append("exam_soon_energy_good")

    # --- BUDGET + GOALS ---
    # Budget is tight but savings goals exist
    if financial_health in ("warning", "critical") and len(savings_goal_contexts) > 0:
        signals.append("budget_tight_with_active_goals")

    # --- GOALS NEARLY REACHABLE ---
    # A savings goal is >= 80% complete
    for goal in savings_goal_contexts:
        if goal.target_amount > 0:
            progress_pct = goal.current_progress / goal.target_amount
            if progress_pct >= 0.80:
                signals.append("goal_nearly_reachable")
                break

    # --- FREE TIME + NO DEADLINES ---
    # Large free slot today (>= 2 hours) and no urgent deadlines
    has_large_free_slot = False
    for slot in free_slots:
        try:
            start_parts = slot.start.split(":")
            end_parts = slot.end.split(":")
            start_min = int(start_parts[0]) * 60 + int(start_parts[1])
            end_min = int(end_parts[0]) * 60 + int(end_parts[1])
            if (end_min - start_min) >= 120:
                has_large_free_slot = True
                break
        except (ValueError, IndexError):
            continue

    if has_large_free_slot and not has_urgent_deadline:
        signals.append("large_free_slot_no_deadlines")

    if has_large_free_slot and has_urgent_deadline:
        signals.append("free_slot_available_for_deadline")

    # --- ACADEMIC LOAD + WELLNESS ---
    # Heavy academic day and already tired/stressed
    if academic_load == "heavy" and energy_status.latest_feeling in ("stressed", "tired"):
        signals.append("heavy_day_low_energy")

    if academic_load == "light" and energy_status.latest_feeling in ("great", "good"):
        signals.append("light_day_good_energy")

    # --- SPENDING PATTERN ---
    # Spent more than 60% of budget with more than 40% of month remaining
    if budget_status.monthly_budget > 0:
        spent_ratio = budget_status.spent_this_month / budget_status.monthly_budget
        if spent_ratio > 0.60:
            signals.append("high_spending_pace")

    # --- WELLNESS TREND ---
    if energy_status.trend == "declining":
        signals.append("wellness_declining")

    if energy_status.trend == "improving":
        signals.append("wellness_improving")

    return signals


# ============================================================================
# MAIN CONTEXT AGGREGATION
# ============================================================================


async def get_user_context(user_id: str) -> UserContext:
    """
    Aggregate all user context into a normalized object.

    This function:
    1. Fetches data from all domain tables
    2. Computes derived insights
    3. Returns a strongly-typed UserContext

    Handles missing data gracefully — if a user has no expenses, no schedule,
    or no wellness logs, sensible defaults are used.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        Complete UserContext object ready for AI prompt injection.
    """
    client = get_supabase_client()
    today = date.today()
    now = datetime.now(timezone.utc)
    today_day = _get_today_day_enum()

    # ========================================================================
    # 1. PROFILE CONTEXT
    # ========================================================================

    profile_data: dict = {}
    monthly_budget = 0.0

    try:
        profile_response = (
            client.table("profiles")
            .select("*")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
        if profile_response.data:
            profile_data = profile_response.data
            monthly_budget = float(profile_data.get("monthly_budget", 0))
    except Exception as e:
        logger.warning(f"Failed to fetch profile for context (user {user_id}): {e}")

    # ========================================================================
    # 2. SCHEDULE CONTEXT
    # ========================================================================

    today_classes: list[dict] = []
    free_slots: list[FreeSlotContext] = []
    total_weekly_classes = 0

    try:
        # Today's classes
        schedule_response = (
            client.table("schedules")
            .select("*")
            .eq("user_id", user_id)
            .eq("day_of_week", today_day)
            .order("start_time")
            .execute()
        )
        today_classes = schedule_response.data or []

        # Calculate free slots from today's classes
        from app.services.schedule_service import _calculate_free_slots, DAY_START, DAY_END
        raw_free_slots = _calculate_free_slots(today_classes, DAY_START, DAY_END)
        free_slots = [
            FreeSlotContext(
                start=slot.start.strftime("%H:%M"),
                end=slot.end.strftime("%H:%M"),
            )
            for slot in raw_free_slots
        ]

        # Total weekly classes (for load context)
        weekly_response = (
            client.table("schedules")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .execute()
        )
        total_weekly_classes = weekly_response.count or 0

    except Exception as e:
        logger.warning(f"Failed to fetch schedule for context (user {user_id}): {e}")

    # ========================================================================
    # 3. EVENTS CONTEXT
    # ========================================================================

    upcoming_events: list[dict] = []
    upcoming_event_contexts: list[EventContext] = []

    try:
        end_date = today + timedelta(days=7)
        events_response = (
            client.table("events")
            .select("*")
            .eq("user_id", user_id)
            .gte("due_date", today.isoformat())
            .lte("due_date", end_date.isoformat())
            .order("due_date", desc=False)
            .execute()
        )
        upcoming_events = events_response.data or []
        upcoming_event_contexts = [
            EventContext(
                title=e["title"],
                type=e["type"],
                due_date=e["due_date"],
                priority=e["priority"],
            )
            for e in upcoming_events
        ]
    except Exception as e:
        logger.warning(f"Failed to fetch events for context (user {user_id}): {e}")

    # ========================================================================
    # 4. EXPENSE CONTEXT
    # ========================================================================

    total_spent = 0.0

    try:
        month_start = today.replace(day=1)
        expenses_response = (
            client.table("expenses")
            .select("amount")
            .eq("user_id", user_id)
            .gte("date", month_start.isoformat())
            .lte("date", today.isoformat())
            .execute()
        )
        expenses_data = expenses_response.data or []
        total_spent = sum(float(e["amount"]) for e in expenses_data)
    except Exception as e:
        logger.warning(f"Failed to fetch expenses for context (user {user_id}): {e}")

    remaining_budget = monthly_budget - total_spent
    from calendar import monthrange
    _, days_in_month = monthrange(today.year, today.month)
    days_remaining_in_month = max(1, (today.replace(day=days_in_month) - today).days + 1)
    daily_safe_spend = max(0.0, remaining_budget / days_remaining_in_month)

    budget_status = BudgetStatus(
        monthly_budget=monthly_budget,
        spent_this_month=round(total_spent, 2),
        remaining=round(remaining_budget, 2),
        daily_safe_spend=round(daily_safe_spend, 2),
    )

    # ========================================================================
    # 5. WELLNESS CONTEXT
    # ========================================================================

    latest_feeling: Optional[str] = None
    sleep_hours: Optional[float] = None
    wellness_trend = "stable"

    try:
        wellness_response = (
            client.table("energy_logs")
            .select("*")
            .eq("user_id", user_id)
            .order("date", desc=True)
            .limit(5)
            .execute()
        )
        wellness_entries = wellness_response.data or []

        if wellness_entries:
            latest = wellness_entries[0]
            latest_feeling = latest.get("feeling")
            sleep_hours = (
                float(latest["sleep_hours"])
                if latest.get("sleep_hours") is not None
                else None
            )

            # Calculate trend from entries
            if len(wellness_entries) >= 2:
                from app.services.wellness_service import _calc_score, _calc_trend
                wellness_trend = _calc_trend(wellness_entries)

    except Exception as e:
        logger.warning(f"Failed to fetch wellness for context (user {user_id}): {e}")

    energy_status = EnergyStatus(
        latest_feeling=latest_feeling,
        sleep_hours=sleep_hours,
        trend=wellness_trend,
    )

    # ========================================================================
    # 6. SAVINGS GOALS CONTEXT
    # ========================================================================

    savings_goal_contexts: list[SavingsGoalContext] = []

    try:
        goals_response = (
            client.table("savings_goals")
            .select("*")
            .eq("user_id", user_id)
            .order("target_date", desc=False)
            .execute()
        )
        goals_data = goals_response.data or []
        savings_goal_contexts = [
            SavingsGoalContext(
                goal_name=g["goal_name"],
                target_amount=float(g["target_amount"]),
                current_progress=float(g["current_progress"]),
                target_date=g["target_date"],
            )
            for g in goals_data
        ]
    except Exception as e:
        logger.warning(f"Failed to fetch savings goals for context (user {user_id}): {e}")

    # ========================================================================
    # 7. WEATHER CONTEXT (optional, graceful fail)
    # ========================================================================

    weather = WeatherContext(available=False)
    try:
        from app.services.weather_service import get_weather
        user_timezone = profile_data.get("timezone", "Asia/Kolkata")
        weather = await get_weather(user_timezone)
    except Exception as e:
        logger.debug(f"Weather unavailable for context (user {user_id}): {e}")

    # ========================================================================
    # 8. DERIVED INSIGHTS & SUMMARY
    # ========================================================================

    classes_today = len(today_classes)
    academic_load = _calculate_academic_load(classes_today, total_weekly_classes)
    financial_health = _calculate_financial_health(monthly_budget, remaining_budget)
    energy_level = latest_feeling if latest_feeling else "unknown"
    nearest_deadline = _format_nearest_deadline(upcoming_events, today)

    summary = ContextSummary(
        academic_load=academic_load,
        financial_health=financial_health,
        energy_level=energy_level,
        nearest_deadline=nearest_deadline,
    )

    # ========================================================================
    # 9. CROSS-DOMAIN SIGNALS (deterministic flags for recommendation engine)
    # ========================================================================

    cross_domain_signals = _compute_cross_domain_signals(
        upcoming_events=upcoming_events,
        budget_status=budget_status,
        energy_status=energy_status,
        free_slots=free_slots,
        savings_goal_contexts=savings_goal_contexts,
        academic_load=academic_load,
        financial_health=financial_health,
        today=today,
    )

    # ========================================================================
    # ASSEMBLE FINAL CONTEXT
    # ========================================================================

    return UserContext(
        current_time=now,
        day_of_week=_get_today_day_name(),
        free_slots=free_slots,
        budget_status=budget_status,
        energy_status=energy_status,
        upcoming_events=upcoming_event_contexts,
        savings_goals=savings_goal_contexts,
        weather=weather,
        summary=summary,
        cross_domain_signals=cross_domain_signals,
    )
