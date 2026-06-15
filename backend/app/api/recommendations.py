"""
Recommendations API routes.

Endpoints:
    GET /api/recommendations/today — Generate today's recommendation dynamically

The recommendation is generated fresh on each request using:
1. Context Service (aggregates all user data)
2. AI (Claude via Bedrock) with fallback to deterministic rules

Frontend receives the same schema regardless of source.
"""

import logging

from fastapi import APIRouter, HTTPException, status

from app.middleware.auth import CurrentUser
from app.schemas.recommendation import RecommendationResponse
from app.services import recommendation_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/today", response_model=RecommendationResponse)
async def get_today_recommendation(user_id: CurrentUser):
    """
    Generate today's personalized recommendation.

    Flow:
    1. Aggregates user context (schedule, budget, wellness, events, goals)
    2. Attempts AI generation via Claude Sonnet
    3. Falls back to deterministic rules if AI is unavailable
    4. Returns structured recommendation

    The response always contains:
    - summary: factual snapshot of current state
    - recommendation: primary action suggestion
    - money_tip: financial insight (nullable)
    - energy_tip: wellness suggestion (nullable)
    - cross_domain_insight: multi-domain connection (nullable)
    - priority: high/medium/low
    """
    try:
        recommendation = await recommendation_service.generate_recommendation(user_id)
        return recommendation
    except Exception as e:
        logger.error(f"Recommendation generation failed completely: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate recommendation",
        )
