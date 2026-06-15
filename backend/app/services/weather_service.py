"""
Weather service — optional external weather data.

Weather is NEVER required. Graceful degradation:
- If API fails → returns unavailable status
- If no API key → returns unavailable status
- Recommendation generation proceeds regardless.
"""

from app.schemas.context import WeatherContext


async def get_weather(timezone: str) -> WeatherContext:
    """
    Fetch current weather conditions.
    Returns WeatherContext with available=False on any failure.
    """
    try:
        # TODO: Implement weather API call
        return WeatherContext(available=False)
    except Exception:
        return WeatherContext(available=False)
