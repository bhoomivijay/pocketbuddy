"""
Fallback Recommendation Service — deterministic rules engine.

Used when Amazon Bedrock is unavailable or fails.
Produces the SAME output schema as the AI engine.
Frontend cannot distinguish between AI and fallback responses.

Rules evaluate cross_domain_signals and context data to generate
meaningful, specific recommendations without any AI.
"""

import logging
from typing import Optional

from app.schemas.context import UserContext
from app.schemas.recommendation import RecommendationPriority, RecommendationResponse

logger = logging.getLogger(__name__)


def generate_fallback_recommendation(context: UserContext) -> RecommendationResponse:
    """
    Evaluate deterministic rules against user context.
    Returns structured recommendation matching AI output schema.

    Rule priority (first match wins for primary recommendation):
    1. Urgent deadline + free slot available
    2. Urgent deadline (no free slot)
    3. Heavy day + low energy
    4. Budget critical
    5. Large free slot + no deadlines
    6. Wellness declining
    7. Default: general suggestion
    """
    signals = context.cross_domain_signals
    summary = _build_summary(context)
    priority = RecommendationPriority.medium

    # Primary recommendation (first matching rule wins)
    recommendation: str
    money_tip: Optional[str] = None
    energy_tip: Optional[str] = None
    cross_domain_insight: Optional[str] = None

    # ========================================================================
    # RULE 1: Urgent deadline + free slot available
    # ========================================================================
    if "free_slot_available_for_deadline" in signals:
        nearest_event = context.upcoming_events[0] if context.upcoming_events else None
        event_title = nearest_event.title if nearest_event else "your deadline"
        free_slot = context.free_slots[0] if context.free_slots else None
        slot_time = f"{free_slot.start}–{free_slot.end}" if free_slot else "your free time"

        recommendation = (
            f"Use your {slot_time} slot to work on {event_title}. "
            f"Start with the hardest part while you have focus."
        )
        priority = RecommendationPriority.high

    # ========================================================================
    # RULE 2: Urgent deadline, no specific free slot
    # ========================================================================
    elif "exam_soon_and_stressed" in signals:
        nearest_event = context.upcoming_events[0] if context.upcoming_events else None
        event_title = nearest_event.title if nearest_event else "your upcoming deadline"

        recommendation = (
            f"{event_title} is coming up and you're feeling stressed. "
            f"Take a 15-minute break, then do a focused study session."
        )
        energy_tip = (
            "You reported feeling stressed. Short breaks between study blocks "
            "will help you retain more and avoid burnout."
        )
        priority = RecommendationPriority.high
        cross_domain_insight = (
            "Exam pressure + stress can hurt performance. "
            "Prioritize rest tonight for better recall tomorrow."
        )

    elif "exam_soon_energy_good" in signals:
        nearest_event = context.upcoming_events[0] if context.upcoming_events else None
        event_title = nearest_event.title if nearest_event else "your deadline"

        recommendation = (
            f"Your energy is good and {event_title} is approaching. "
            f"This is the ideal time for a deep study session."
        )
        priority = RecommendationPriority.high

    # ========================================================================
    # RULE 3: Heavy academic day + low energy
    # ========================================================================
    elif "heavy_day_low_energy" in signals:
        recommendation = (
            "Heavy class day ahead and your energy is low. "
            "Focus on attending classes and save demanding work for tomorrow."
        )
        energy_tip = (
            "With low energy and a packed schedule, avoid additional cognitive load. "
            "Prioritize sleep tonight."
        )
        priority = RecommendationPriority.medium

    # ========================================================================
    # RULE 4: Budget critical
    # ========================================================================
    elif context.summary.financial_health == "critical":
        remaining = context.budget_status.remaining
        daily = context.budget_status.daily_safe_spend

        recommendation = (
            f"Your budget is running very low (₹{remaining:.0f} remaining). "
            f"Stick to ₹{daily:.0f}/day to make it through the month."
        )
        money_tip = (
            "Avoid food delivery and transport apps today. "
            "Hostel mess and walking will save the most."
        )
        priority = RecommendationPriority.high

        # Cross-domain: tie to savings goals if any
        if context.savings_goals:
            goal_name = context.savings_goals[0].goal_name
            cross_domain_insight = (
                f"Budget is critical, which also slows your {goal_name} progress. "
                f"Reducing discretionary spending helps both."
            )

    # ========================================================================
    # RULE 5: Large free slot + no deadlines = productive or self-care
    # ========================================================================
    elif "large_free_slot_no_deadlines" in signals:
        if "light_day_good_energy" in signals:
            recommendation = (
                "You have a large free block and no deadlines. "
                "Great time for a personal project, exercise, or getting ahead on coursework."
            )
            priority = RecommendationPriority.low
        else:
            recommendation = (
                "You have free time and no pressing deadlines. "
                "Use it for something that recharges you — a walk, a hobby, or light reading."
            )
            priority = RecommendationPriority.low

    # ========================================================================
    # RULE 6: Wellness declining
    # ========================================================================
    elif "wellness_declining" in signals:
        recommendation = (
            "Your wellness trend is declining over the past few days. "
            "Consider an early night and lighter activities tomorrow."
        )
        energy_tip = (
            "A declining energy trend often precedes burnout. "
            "Prioritize 7+ hours of sleep tonight."
        )
        priority = RecommendationPriority.medium

    # ========================================================================
    # RULE 7: Default
    # ========================================================================
    else:
        if context.free_slots:
            slot = context.free_slots[0]
            recommendation = (
                f"You have free time at {slot.start}. "
                f"Use it to review today's material or take a short walk."
            )
        else:
            recommendation = (
                "Stay on track today. Focus on your immediate tasks "
                "and check in on your wellness later."
            )
        priority = RecommendationPriority.low

    # ========================================================================
    # MONEY TIP (if not already set)
    # ========================================================================
    if money_tip is None:
        if "budget_tight_with_active_goals" in signals:
            goal_name = context.savings_goals[0].goal_name if context.savings_goals else "your goal"
            money_tip = (
                f"Budget is tight and you have active savings goals. "
                f"Skipping one food delivery today moves you closer to {goal_name}."
            )
        elif "high_spending_pace" in signals:
            daily = context.budget_status.daily_safe_spend
            money_tip = (
                f"You're spending faster than your monthly pace allows. "
                f"Try to keep today under ₹{daily:.0f}."
            )
        elif "goal_nearly_reachable" in signals:
            for goal in context.savings_goals:
                if goal.target_amount > 0 and (goal.current_progress / goal.target_amount) >= 0.80:
                    remaining_for_goal = goal.target_amount - goal.current_progress
                    money_tip = (
                        f"Your {goal.goal_name} goal is almost done! "
                        f"Just ₹{remaining_for_goal:.0f} more to go."
                    )
                    break

    # ========================================================================
    # ENERGY TIP (if not already set)
    # ========================================================================
    if energy_tip is None:
        feeling = context.energy_status.latest_feeling
        if feeling == "stressed":
            energy_tip = "You're feeling stressed. A 10-minute walk or breathing exercise can help reset."
        elif feeling == "tired":
            energy_tip = "You're feeling tired. Avoid heavy cognitive work if possible and aim for early sleep."
        elif feeling == "great":
            energy_tip = "Energy is great today — perfect for tackling challenging tasks."

    # ========================================================================
    # CROSS-DOMAIN INSIGHT (if not already set)
    # ========================================================================
    if cross_domain_insight is None:
        if "heavy_day_low_energy" in signals:
            cross_domain_insight = (
                "Heavy class schedule + low energy is a tough combo. "
                "Lighter meals and short walks between classes will help."
            )
        elif "light_day_good_energy" in signals and context.savings_goals:
            cross_domain_insight = (
                "Light day with good energy — a perfect opportunity to cook instead of ordering, "
                "saving money toward your goals."
            )
        elif "wellness_improving" in signals and context.upcoming_events:
            cross_domain_insight = (
                "Your energy trend is improving, and you have deadlines ahead. "
                "Good momentum — channel it into preparation."
            )

    return RecommendationResponse(
        summary=summary,
        recommendation=recommendation,
        money_tip=money_tip,
        energy_tip=energy_tip,
        cross_domain_insight=cross_domain_insight,
        priority=priority,
    )


def _build_summary(context: UserContext) -> str:
    """Build a factual summary sentence from context data."""
    parts: list[str] = []

    # Schedule
    num_classes = len([e for e in context.upcoming_events]) if not context.free_slots else None
    if context.free_slots:
        parts.append(f"{len(context.free_slots)} free slot(s) today")

    # Deadlines
    if context.upcoming_events:
        nearest = context.upcoming_events[0]
        parts.append(f"{nearest.title} due {nearest.due_date}")

    # Budget
    remaining = context.budget_status.remaining
    if context.budget_status.monthly_budget > 0:
        parts.append(f"₹{remaining:.0f} budget remaining")

    # Wellness
    if context.energy_status.latest_feeling:
        parts.append(f"feeling {context.energy_status.latest_feeling}")

    if parts:
        return ". ".join(parts) + "."
    else:
        return "No specific context available today."
