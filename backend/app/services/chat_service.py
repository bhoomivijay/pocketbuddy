"""
Chat service — Buddy conversational interface.

Flow:
1. Save user message to chat_messages table
2. Load last 10 messages for history
3. Get UserContext from Context Service
4. Call Claude via Bedrock (generate_chat_response)
5. Save assistant response to chat_messages table
6. Return assistant response

If Bedrock is unavailable, returns a friendly unavailable message.
No fallback rules for chat — AI or nothing.
"""

import logging

from app.schemas.chat import ChatMessageResponse, ChatSuggestion
from app.services.context_service import get_user_context
from app.utils.gemini import generate_chat_response
from app.utils.supabase import get_supabase_client

logger = logging.getLogger(__name__)

TABLE = "chat_messages"

# Message shown when AI is unavailable
UNAVAILABLE_MESSAGE = (
    "I'm having trouble connecting to my brain right now. "
    "Try again in a moment — I'll be back shortly!"
)


async def send_message(user_id: str, content: str) -> ChatMessageResponse:
    """
    Process a user message and return an AI-generated response.

    Steps:
    1. Save user message
    2. Load recent history (last 10)
    3. Aggregate user context
    4. Generate AI response via Bedrock
    5. Save assistant response
    6. Return assistant message

    Args:
        user_id: Authenticated user's UUID.
        content: The user's message text.

    Returns:
        ChatMessageResponse for the assistant's reply.
    """
    client = get_supabase_client()

    # Step 1: Save user message
    user_msg_data = {
        "user_id": user_id,
        "role": "user",
        "content": content,
        "context_snapshot": None,
    }

    user_msg_response = client.table(TABLE).insert(user_msg_data).execute()

    if not user_msg_response.data:
        raise Exception("Failed to save user message")

    logger.debug(f"User message saved for {user_id}")

    # Step 2: Load last 10 messages for history (before current message)
    history_response = (
        client.table(TABLE)
        .select("role, content")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(10)
        .execute()
    )

    # Reverse to chronological order (oldest first)
    history = list(reversed(history_response.data)) if history_response.data else []

    # Step 3: Get user context
    try:
        context = await get_user_context(user_id)
        context_json = context.model_dump_json(indent=2)
    except Exception as e:
        logger.warning(f"Failed to get context for chat (user {user_id}): {e}")
        context_json = "{}"

    # Step 4: Generate AI response
    assistant_content: str
    try:
        ai_response = generate_chat_response(
            context_json=context_json,
            message=content,
            history=history,
        )

        if ai_response is not None:
            assistant_content = ai_response
            logger.info(f"AI chat response generated for user {user_id}")
        else:
            assistant_content = UNAVAILABLE_MESSAGE
            logger.warning(f"Bedrock returned None for chat (user {user_id})")

    except Exception as e:
        logger.error(f"Chat AI generation failed for user {user_id}: {e}")
        assistant_content = UNAVAILABLE_MESSAGE

    # Step 5: Save assistant response
    assistant_msg_data = {
        "user_id": user_id,
        "role": "assistant",
        "content": assistant_content,
        "context_snapshot": None,
    }

    assistant_msg_response = client.table(TABLE).insert(assistant_msg_data).execute()

    if not assistant_msg_response.data:
        raise Exception("Failed to save assistant message")

    logger.debug(f"Assistant message saved for user {user_id}")

    # Step 6: Return assistant message
    return ChatMessageResponse(**assistant_msg_response.data[0])


async def get_chat_history(user_id: str, limit: int = 50) -> list[ChatMessageResponse]:
    """
    Get recent chat messages, ordered chronologically (oldest first).

    Args:
        user_id: Authenticated user's UUID.
        limit: Maximum messages to return (default 50).

    Returns:
        List of ChatMessageResponse in chronological order.
    """
    try:
        client = get_supabase_client()

        response = (
            client.table(TABLE)
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        messages = response.data or []

        # Reverse to chronological order (oldest first)
        messages.reverse()

        return [ChatMessageResponse(**msg) for msg in messages]

    except Exception as e:
        logger.error(f"Failed to fetch chat history for user {user_id}: {e}")
        raise


async def get_suggestions(user_id: str) -> list[ChatSuggestion]:
    """
    Get context-aware suggested questions for the user.

    Uses the context summary to generate relevant starter questions.
    These are deterministic — no AI call needed.

    Args:
        user_id: Authenticated user's UUID.

    Returns:
        List of ChatSuggestion objects.
    """
    try:
        context = await get_user_context(user_id)
    except Exception:
        # Fallback suggestions if context fails
        return [
            ChatSuggestion(text="What should I do right now?"),
            ChatSuggestion(text="How's my budget looking?"),
            ChatSuggestion(text="Am I managing my time well?"),
        ]

    suggestions: list[ChatSuggestion] = []

    # Deadline-aware suggestions
    if context.upcoming_events:
        nearest = context.upcoming_events[0]
        suggestions.append(
            ChatSuggestion(text=f"How should I prepare for {nearest.title}?")
        )

    # Budget-aware suggestions
    if context.summary.financial_health == "critical":
        suggestions.append(ChatSuggestion(text="How can I save money this week?"))
    elif context.summary.financial_health == "warning":
        suggestions.append(ChatSuggestion(text="Can I afford eating out today?"))
    else:
        suggestions.append(ChatSuggestion(text="How's my spending this month?"))

    # Wellness-aware suggestions
    if context.energy_status.latest_feeling in ("stressed", "tired"):
        suggestions.append(ChatSuggestion(text="I'm feeling tired. What should I do?"))
    else:
        suggestions.append(ChatSuggestion(text="What's the best use of my free time?"))

    # Goals-aware suggestions
    if context.savings_goals:
        goal_name = context.savings_goals[0].goal_name
        suggestions.append(
            ChatSuggestion(text=f"How close am I to my {goal_name} goal?")
        )

    # Always include a general one
    if len(suggestions) < 4:
        suggestions.append(ChatSuggestion(text="What should I focus on today?"))

    return suggestions[:4]  # Max 4 suggestions
