"""
Buddy Chat API routes.

Endpoints:
    POST /api/chat/message       — Send a message and get AI response
    GET  /api/chat/history       — Get conversation history
    GET  /api/chat/suggestions   — Get context-aware suggested questions
"""

import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.middleware.auth import CurrentUser
from app.schemas.chat import ChatMessageCreate, ChatMessageResponse, ChatSuggestion
from app.services import chat_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/message", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(data: ChatMessageCreate, user_id: CurrentUser):
    """
    Send a message to Buddy and get a context-aware AI response.

    Flow:
    1. Saves the user's message
    2. Loads recent conversation history
    3. Aggregates user context (schedule, budget, wellness, etc.)
    4. Generates response via Claude Sonnet
    5. Saves and returns assistant response

    If AI is unavailable, returns a friendly unavailable message.
    """
    try:
        response = await chat_service.send_message(user_id, data.content)
        return response
    except Exception as e:
        logger.error(f"Error in chat message: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message",
        )


@router.get("/history", response_model=list[ChatMessageResponse])
async def get_chat_history(
    user_id: CurrentUser,
    limit: int = Query(50, ge=1, le=100, description="Max messages to return"),
):
    """
    Get conversation history, ordered chronologically (oldest first).

    Default: last 50 messages. Max: 100.
    """
    try:
        history = await chat_service.get_chat_history(user_id, limit=limit)
        return history
    except Exception as e:
        logger.error(f"Error fetching chat history: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch chat history",
        )


@router.get("/suggestions", response_model=list[ChatSuggestion])
async def get_suggestions(user_id: CurrentUser):
    """
    Get context-aware suggested questions.

    Returns up to 4 suggestions based on:
    - Upcoming deadlines
    - Budget status
    - Wellness state
    - Savings goals

    These are deterministic (no AI call) and update as context changes.
    """
    try:
        suggestions = await chat_service.get_suggestions(user_id)
        return suggestions
    except Exception as e:
        logger.error(f"Error generating suggestions: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate suggestions",
        )
