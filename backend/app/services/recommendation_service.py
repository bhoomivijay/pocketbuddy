"""
Recommendation Service — AI-powered recommendations with deterministic fallback.

Flow:
1. Get UserContext from context_service (single source of truth)
2. Try AI generation via Gemini (free tier)
3. Parse and validate structured JSON output
4. On ANY failure: fall back to deterministic rules engine
5. Return RecommendationResponse (frontend cannot distinguish source)

This service NEVER exposes whether AI or fallback was used.
"""

import logging

from app.schemas.context import UserContext
from app.schemas.recommendation import RecommendationResponse
from app.services.context_service import get_user_context
from app.services.fallback_recommendation_service import generate_fallback_recommendation
from app.utils import gemini

logger = logging.getLogger(__name__)


async def generate_recommendation(user_id: str) -> RecommendationResponse:
    """
    Generate today's recommendation for the user.

    Tries AI first, falls back to rule engine on failure.
    Always returns a valid RecommendationResponse.
    """
    context = await get_user_context(user_id)

    try:
        result = _generate_ai_recommendation(context)
        if result is not None:
            logger.info(f"AI recommendation generated for user {user_id}")
            return result
    except Exception as e:
        logger.warning(f"AI recommendation failed for user {user_id}, using fallback: {e}")

    logger.info(f"Using fallback recommendation for user {user_id}")
    return generate_fallback_recommendation(context)


def _generate_ai_recommendation(context: UserContext) -> RecommendationResponse | None:
    """
    Generate a recommendation using Gemini.

    Returns None if the AI is unavailable or the response is invalid,
    so the caller can fall back to deterministic rules.
    """
    context_json = context.model_dump_json(indent=2)
    data = gemini.generate_recommendation(context_json)

    if data is None:
        return None

    # Normalize nullable fields
    for field in ("money_tip", "energy_tip", "cross_domain_insight"):
        if data.get(field) in ("null", "None", ""):
            data[field] = None

    priority = str(data.get("priority", "medium")).lower()
    if priority not in ("high", "medium", "low"):
        priority = "medium"
    data["priority"] = priority

    try:
        return RecommendationResponse(**data)
    except Exception as e:
        logger.warning(f"Failed to validate AI recommendation: {e}")
        return None
