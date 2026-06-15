"""
Demo Data Service — generates realistic sample data for hackathon demos.

Endpoint: POST /api/demo/load
Behavior:
1. Clears ALL existing data for the authenticated user (idempotent)
2. Populates all tables with realistic Indian student data
3. Returns insertion summary

Data generated:
- 1 complete student profile
- 8 schedule entries (weekly classes)
- 3 upcoming events (exam, assignment, project)
- 2 savings goals
- 15 recent expenses across categories
- 5 days of wellness check-ins
"""

import logging
from datetime import date, timedelta, datetime, timezone

from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)


# ============================================================================
# DEMO DATA DEFINITIONS
# ============================================================================

def _get_profile_data(user_id: str) -> dict:
    """Demo profile: 2nd year CS student at IIT Delhi."""
    return {
        "user_id": user_id,
        "name": "Arjun Mehta",
        "university": "IIT Delhi",
        "year_of_study": 2,
        "monthly_budget": 15000.00,
        "currency": "INR",
        "timezone": "Asia/Kolkata",
        "onboarding_completed": True,
    }


def _get_schedule_data(user_id: str) -> list[dict]:
    """8 class slots across a realistic 5-day week."""
    return [
        {
            "user_id": user_id,
            "day_of_week": "mon",
            "start_time": "09:00",
            "end_time": "10:30",
            "title": "Data Structures & Algorithms",
            "location": "LHC 101",
            "type": "class",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "mon",
            "start_time": "14:00",
            "end_time": "15:30",
            "title": "Linear Algebra",
            "location": "LHC 204",
            "type": "class",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "tue",
            "start_time": "10:00",
            "end_time": "11:30",
            "title": "Physics II",
            "location": "Physics Block 3",
            "type": "class",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "tue",
            "start_time": "14:00",
            "end_time": "16:00",
            "title": "DSA Lab",
            "location": "CSC Lab 2",
            "type": "lab",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "wed",
            "start_time": "09:00",
            "end_time": "10:30",
            "title": "Data Structures & Algorithms",
            "location": "LHC 101",
            "type": "class",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "thu",
            "start_time": "10:00",
            "end_time": "11:30",
            "title": "Physics II",
            "location": "Physics Block 3",
            "type": "class",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "thu",
            "start_time": "15:00",
            "end_time": "16:00",
            "title": "Linear Algebra Tutorial",
            "location": "LHC 108",
            "type": "tutorial",
            "semester": "Monsoon 2026",
        },
        {
            "user_id": user_id,
            "day_of_week": "fri",
            "start_time": "09:00",
            "end_time": "10:30",
            "title": "Probability & Statistics",
            "location": "LHC 302",
            "type": "class",
            "semester": "Monsoon 2026",
        },
    ]


def _get_events_data(user_id: str) -> list[dict]:
    """3 upcoming academic events: exam, assignment, project."""
    today = date.today()
    return [
        {
            "user_id": user_id,
            "title": "Linear Algebra Mid-Semester Exam",
            "description": "Covers chapters 1-5: Vector spaces, linear transformations, eigenvalues",
            "type": "exam",
            "due_date": (today + timedelta(days=3)).isoformat(),
            "priority": "high",
        },
        {
            "user_id": user_id,
            "title": "DSA Assignment 4 — Graph Algorithms",
            "description": "Implement BFS, DFS, and Dijkstra's algorithm",
            "type": "assignment",
            "due_date": (today + timedelta(days=1)).isoformat(),
            "priority": "high",
        },
        {
            "user_id": user_id,
            "title": "Physics Lab Report — Optics Experiment",
            "description": "Write up findings from last week's diffraction experiment",
            "type": "project",
            "due_date": (today + timedelta(days=7)).isoformat(),
            "priority": "medium",
        },
    ]


def _get_savings_goals_data(user_id: str) -> list[dict]:
    """2 savings goals: one trip, one gadget."""
    today = date.today()
    return [
        {
            "user_id": user_id,
            "goal_name": "Goa Trip",
            "target_amount": 12000.00,
            "target_date": (today + timedelta(days=50)).isoformat(),
            "current_progress": 4500.00,
        },
        {
            "user_id": user_id,
            "goal_name": "Sony WH-1000XM5 Headphones",
            "target_amount": 25000.00,
            "target_date": (today + timedelta(days=90)).isoformat(),
            "current_progress": 8000.00,
        },
    ]


def _get_expenses_data(user_id: str) -> list[dict]:
    """15 recent expenses across categories — realistic Indian student spending."""
    today = date.today()
    return [
        # Food (7 entries)
        {
            "user_id": user_id,
            "amount": 180.00,
            "category": "food",
            "description": "Lunch at hostel mess",
            "date": (today - timedelta(days=0)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 350.00,
            "category": "food",
            "description": "Swiggy — Domino's pizza",
            "date": (today - timedelta(days=1)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 60.00,
            "category": "food",
            "description": "Tea + samosa at canteen",
            "date": (today - timedelta(days=1)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 450.00,
            "category": "food",
            "description": "Zomato — Biryani dinner",
            "date": (today - timedelta(days=2)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 180.00,
            "category": "food",
            "description": "Mess lunch",
            "date": (today - timedelta(days=3)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 120.00,
            "category": "food",
            "description": "Maggi + cold coffee at night canteen",
            "date": (today - timedelta(days=4)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 280.00,
            "category": "food",
            "description": "Swiggy — South Indian thali",
            "date": (today - timedelta(days=5)).isoformat(),
        },
        # Transport (3 entries)
        {
            "user_id": user_id,
            "amount": 250.00,
            "category": "transport",
            "description": "Uber to Connaught Place",
            "date": (today - timedelta(days=2)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 150.00,
            "category": "transport",
            "description": "Metro recharge",
            "date": (today - timedelta(days=6)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 180.00,
            "category": "transport",
            "description": "Rapido bike to South Campus",
            "date": (today - timedelta(days=4)).isoformat(),
        },
        # Entertainment (2 entries)
        {
            "user_id": user_id,
            "amount": 500.00,
            "category": "entertainment",
            "description": "Movie — PVR Select City",
            "date": (today - timedelta(days=3)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 199.00,
            "category": "entertainment",
            "description": "Spotify Premium monthly",
            "date": (today - timedelta(days=8)).isoformat(),
        },
        # Academic (2 entries)
        {
            "user_id": user_id,
            "amount": 350.00,
            "category": "academic",
            "description": "Photocopy — DSA notes",
            "date": (today - timedelta(days=5)).isoformat(),
        },
        {
            "user_id": user_id,
            "amount": 890.00,
            "category": "academic",
            "description": "CLRS textbook (used)",
            "date": (today - timedelta(days=10)).isoformat(),
        },
        # Other (1 entry)
        {
            "user_id": user_id,
            "amount": 200.00,
            "category": "other",
            "description": "Haircut",
            "date": (today - timedelta(days=7)).isoformat(),
        },
    ]


def _get_wellness_data(user_id: str) -> list[dict]:
    """5 days of wellness check-ins — realistic mixed pattern."""
    today = date.today()
    return [
        {
            "user_id": user_id,
            "date": (today - timedelta(days=0)).isoformat(),
            "feeling": "good",
            "sleep_hours": 7.0,
            "activity_level": "medium",
            "notes": "Productive morning, finished half the DSA assignment",
        },
        {
            "user_id": user_id,
            "date": (today - timedelta(days=1)).isoformat(),
            "feeling": "stressed",
            "sleep_hours": 5.5,
            "activity_level": "low",
            "notes": "Exam prep keeping me up late",
        },
        {
            "user_id": user_id,
            "date": (today - timedelta(days=2)).isoformat(),
            "feeling": "tired",
            "sleep_hours": 6.0,
            "activity_level": "low",
            "notes": "Heavy class day, didn't exercise",
        },
        {
            "user_id": user_id,
            "date": (today - timedelta(days=3)).isoformat(),
            "feeling": "great",
            "sleep_hours": 8.0,
            "activity_level": "high",
            "notes": "Morning run + light class day",
        },
        {
            "user_id": user_id,
            "date": (today - timedelta(days=4)).isoformat(),
            "feeling": "neutral",
            "sleep_hours": 7.0,
            "activity_level": "medium",
            "notes": None,
        },
    ]


# ============================================================================
# MAIN SERVICE FUNCTION
# ============================================================================

async def load_demo_data(user_id: str) -> dict:
    """
    Populate the authenticated user's account with demo data.

    Idempotent: deletes all existing user data before inserting fresh demo data.
    Order of operations matters due to no FK dependencies between app tables
    (all reference auth.users directly).

    Args:
        user_id: The authenticated user's UUID.

    Returns:
        Summary dict with counts of inserted records per table.
    """
    client = get_supabase_client()
    summary: dict[str, int] = {}

    try:
        # Step 1: Clear existing data (order doesn't matter, no inter-table FKs)
        logger.info(f"Clearing existing data for user: {user_id}")

        tables_to_clear = [
            "chat_messages",
            "energy_logs",
            "expenses",
            "savings_goals",
            "events",
            "schedules",
            "profiles",
        ]

        for table in tables_to_clear:
            client.table(table).delete().eq("user_id", user_id).execute()

        logger.info(f"Cleared all data for user: {user_id}")

        # Step 2: Insert demo data
        # Profile first (other data references same user_id, not profile FK)
        profile_data = _get_profile_data(user_id)
        client.table("profiles").insert(profile_data).execute()
        summary["profiles"] = 1

        # Schedules
        schedule_data = _get_schedule_data(user_id)
        client.table("schedules").insert(schedule_data).execute()
        summary["schedules"] = len(schedule_data)

        # Events
        events_data = _get_events_data(user_id)
        client.table("events").insert(events_data).execute()
        summary["events"] = len(events_data)

        # Savings goals
        goals_data = _get_savings_goals_data(user_id)
        client.table("savings_goals").insert(goals_data).execute()
        summary["savings_goals"] = len(goals_data)

        # Expenses
        expenses_data = _get_expenses_data(user_id)
        client.table("expenses").insert(expenses_data).execute()
        summary["expenses"] = len(expenses_data)

        # Wellness logs
        wellness_data = _get_wellness_data(user_id)
        client.table("energy_logs").insert(wellness_data).execute()
        summary["wellness_logs"] = len(wellness_data)

        logger.info(f"Demo data loaded for user {user_id}: {summary}")
        return summary

    except Exception as e:
        logger.error(f"Failed to load demo data for user {user_id}: {e}", exc_info=True)
        raise
