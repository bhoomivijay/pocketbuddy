"""
Shared enum definitions matching database enums.
Used for validation and type safety.
"""

from enum import Enum


class DayOfWeek(str, Enum):
    mon = "mon"
    tue = "tue"
    wed = "wed"
    thu = "thu"
    fri = "fri"
    sat = "sat"
    sun = "sun"


class ScheduleType(str, Enum):
    class_ = "class"
    lab = "lab"
    tutorial = "tutorial"


class EventType(str, Enum):
    exam = "exam"
    assignment = "assignment"
    project = "project"
    event = "event"


class PriorityLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class ExpenseCategory(str, Enum):
    food = "food"
    transport = "transport"
    entertainment = "entertainment"
    academic = "academic"
    other = "other"


class FeelingType(str, Enum):
    great = "great"
    good = "good"
    neutral = "neutral"
    tired = "tired"
    stressed = "stressed"


class ActivityLevel(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class ChatRole(str, Enum):
    user = "user"
    assistant = "assistant"
