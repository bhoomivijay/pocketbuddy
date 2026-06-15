"""
Amazon Bedrock integration — Claude Sonnet client.

Provides three AI capabilities:
1. generate_recommendation(context) — structured JSON recommendation
2. generate_chat_response(context, message, history) — conversational response
3. extract_timetable(image_bytes, media_type) — multimodal schedule extraction

Features:
- Singleton client with lazy initialization
- Automatic retries (3 attempts with exponential backoff)
- Timeout handling
- JSON extraction from Claude responses
- Structured logging
- Graceful failure (returns None, never raises to callers)
"""

import base64
import json
import logging
import time
from typing import Optional

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

from app.config import settings
from app.prompts.buddy_chat import BUDDY_CHAT_SYSTEM, BUDDY_CHAT_USER
from app.prompts.recommendation import RECOMMENDATION_SYSTEM, RECOMMENDATION_USER
from app.prompts.timetable_extraction import (
    TIMETABLE_EXTRACTION_SYSTEM,
    TIMETABLE_EXTRACTION_USER,
)

logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION
# ============================================================================

MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0  # seconds (exponential: 1s, 2s, 4s)
REQUEST_TIMEOUT = 30  # seconds
MAX_TOKENS_RECOMMENDATION = 1024
MAX_TOKENS_CHAT = 512
MAX_TOKENS_TIMETABLE = 4096
TEMPERATURE_RECOMMENDATION = 0.7
TEMPERATURE_CHAT = 0.8
TEMPERATURE_TIMETABLE = 0.2  # Low temperature for structured extraction

# Retryable error codes from Bedrock
RETRYABLE_ERRORS = (
    "ThrottlingException",
    "ModelTimeoutException",
    "ServiceUnavailableException",
    "InternalServerException",
)

# ============================================================================
# SINGLETON CLIENT
# ============================================================================

_bedrock_client = None


def get_bedrock_client():
    """
    Return a singleton Bedrock runtime client.

    Configured with:
    - Read timeout for long inference calls
    - Max retry attempts at the boto3 level (belt + suspenders with our own retries)
    """
    global _bedrock_client

    if _bedrock_client is None:
        if not settings.aws_access_key_id or not settings.aws_secret_access_key:
            logger.warning("Bedrock credentials not configured — AI features disabled")
            return None

        boto_config = BotoConfig(
            read_timeout=REQUEST_TIMEOUT,
            connect_timeout=10,
            retries={"max_attempts": 1, "mode": "standard"},
        )

        _bedrock_client = boto3.client(
            "bedrock-runtime",
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
            config=boto_config,
        )
        logger.info(
            f"Bedrock client initialized (region={settings.aws_region}, "
            f"model={settings.bedrock_model_id})"
        )

    return _bedrock_client


# ============================================================================
# CORE INVOKE WITH RETRIES
# ============================================================================


def _invoke_model(
    system: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
) -> Optional[str]:
    """
    Invoke Claude via Bedrock with retry logic.

    Args:
        system: System prompt.
        messages: List of message dicts with role and content.
        max_tokens: Maximum tokens in response.
        temperature: Sampling temperature.

    Returns:
        Extracted text response, or None on failure.
    """
    client = get_bedrock_client()
    if client is None:
        logger.debug("Bedrock client not available")
        return None

    request_body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": messages,
    })

    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start_time = time.time()

            response = client.invoke_model(
                modelId=settings.bedrock_model_id,
                contentType="application/json",
                accept="application/json",
                body=request_body,
            )

            elapsed = time.time() - start_time
            logger.debug(f"Bedrock call succeeded in {elapsed:.2f}s (attempt {attempt})")

            # Parse response body
            response_body = json.loads(response["body"].read())
            content_blocks = response_body.get("content", [])

            # Extract text from content blocks
            text_parts: list[str] = []
            for block in content_blocks:
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))

            result = "".join(text_parts).strip()

            if not result:
                logger.warning("Bedrock returned empty response")
                return None

            return result

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            last_error = e

            if error_code in RETRYABLE_ERRORS and attempt < MAX_RETRIES:
                delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
                logger.warning(
                    f"Bedrock error {error_code} (attempt {attempt}/{MAX_RETRIES}), "
                    f"retrying in {delay:.1f}s"
                )
                time.sleep(delay)
                continue
            else:
                logger.error(f"Bedrock error {error_code} (attempt {attempt}/{MAX_RETRIES}): {e}")
                break

        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES:
                delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
                logger.warning(
                    f"Bedrock unexpected error (attempt {attempt}/{MAX_RETRIES}), "
                    f"retrying in {delay:.1f}s: {e}"
                )
                time.sleep(delay)
                continue
            else:
                logger.error(f"Bedrock failed after {MAX_RETRIES} attempts: {e}")
                break

    logger.error(f"Bedrock invoke_model failed completely: {last_error}")
    return None


# ============================================================================
# JSON EXTRACTION
# ============================================================================


def _extract_json_object(text: str) -> Optional[dict]:
    """
    Extract a JSON object from Claude's response text.

    Handles cases where the response may include explanation text
    before or after the JSON block.
    """
    text = text.strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find JSON object between outermost braces
    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass

    logger.warning("Could not extract JSON object from response")
    return None


def _extract_json_array(text: str) -> Optional[list]:
    """
    Extract a JSON array from Claude's response text.

    Used for timetable extraction which returns a list of entries.
    """
    text = text.strip()

    # Try direct parse
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass

    # Try to find JSON array between brackets
    start = text.find("[")
    end = text.rfind("]")

    if start != -1 and end != -1 and end > start:
        try:
            result = json.loads(text[start:end + 1])
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass

    logger.warning("Could not extract JSON array from response")
    return None


# ============================================================================
# PUBLIC API: RECOMMENDATION
# ============================================================================


def generate_recommendation(context_json: str) -> Optional[dict]:
    """
    Generate a structured recommendation using Claude.

    Args:
        context_json: Serialized UserContext JSON string.

    Returns:
        Parsed recommendation dict matching the schema, or None on failure.
    """
    logger.info("Generating AI recommendation")

    user_message = RECOMMENDATION_USER.format(context=context_json)

    messages = [
        {"role": "user", "content": user_message},
    ]

    response_text = _invoke_model(
        system=RECOMMENDATION_SYSTEM,
        messages=messages,
        max_tokens=MAX_TOKENS_RECOMMENDATION,
        temperature=TEMPERATURE_RECOMMENDATION,
    )

    if response_text is None:
        return None

    result = _extract_json_object(response_text)
    if result is None:
        logger.warning("Failed to parse recommendation response as JSON")
        return None

    # Validate required fields
    if not result.get("summary") or not result.get("recommendation"):
        logger.warning("Recommendation response missing required fields")
        return None

    logger.info("AI recommendation generated successfully")
    return result


# ============================================================================
# PUBLIC API: CHAT
# ============================================================================


def generate_chat_response(
    context_json: str,
    message: str,
    history: list[dict],
) -> Optional[str]:
    """
    Generate a context-aware chat response using Claude.

    Args:
        context_json: Serialized UserContext JSON string.
        message: The user's current message.
        history: Recent conversation history (list of {"role": ..., "content": ...}).

    Returns:
        Assistant's response text, or None on failure.
    """
    logger.info("Generating AI chat response")

    # Format history for the prompt
    history_text = ""
    if history:
        for msg in history[-10:]:  # Last 10 messages
            role_label = "Student" if msg.get("role") == "user" else "PocketBuddy"
            history_text += f"{role_label}: {msg.get('content', '')}\n"

    user_message = BUDDY_CHAT_USER.format(
        context=context_json,
        history=history_text if history_text else "(No previous conversation)",
        message=message,
    )

    messages = [
        {"role": "user", "content": user_message},
    ]

    response_text = _invoke_model(
        system=BUDDY_CHAT_SYSTEM,
        messages=messages,
        max_tokens=MAX_TOKENS_CHAT,
        temperature=TEMPERATURE_CHAT,
    )

    if response_text is None:
        return None

    logger.info("AI chat response generated successfully")
    return response_text


# ============================================================================
# PUBLIC API: TIMETABLE EXTRACTION
# ============================================================================


def extract_timetable(image_bytes: bytes, media_type: str = "image/png") -> Optional[list[dict]]:
    """
    Extract structured timetable data from an image using Claude multimodal.

    Args:
        image_bytes: Raw image bytes (PNG, JPEG, WebP).
        media_type: MIME type of the image (e.g., "image/png", "image/jpeg").

    Returns:
        List of schedule entry dicts, or None on failure.

    Each entry in the returned list has:
    - day_of_week: "mon"–"sun"
    - start_time: "HH:MM"
    - end_time: "HH:MM"
    - title: class name
    - location: room/building (or null)
    - type: "class" | "lab" | "tutorial"
    """
    logger.info(f"Extracting timetable from image ({media_type}, {len(image_bytes)} bytes)")

    # Validate image size (max 5MB for Bedrock)
    max_size = 5 * 1024 * 1024
    if len(image_bytes) > max_size:
        logger.warning(f"Image too large ({len(image_bytes)} bytes, max {max_size})")
        return None

    # Validate media type
    supported_types = ("image/png", "image/jpeg", "image/webp", "image/gif")
    if media_type not in supported_types:
        logger.warning(f"Unsupported media type: {media_type}")
        return None

    # Encode image as base64
    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    # Build multimodal message
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_b64,
                    },
                },
                {
                    "type": "text",
                    "text": TIMETABLE_EXTRACTION_USER,
                },
            ],
        },
    ]

    response_text = _invoke_model(
        system=TIMETABLE_EXTRACTION_SYSTEM,
        messages=messages,
        max_tokens=MAX_TOKENS_TIMETABLE,
        temperature=TEMPERATURE_TIMETABLE,
    )

    if response_text is None:
        return None

    entries = _extract_json_array(response_text)
    if entries is None:
        logger.warning("Failed to parse timetable extraction response as JSON array")
        return None

    # Basic validation: ensure entries have required fields
    valid_entries: list[dict] = []
    valid_days = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
    valid_types = {"class", "lab", "tutorial"}

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        day = entry.get("day_of_week", "").lower()
        start = entry.get("start_time", "")
        end = entry.get("end_time", "")
        title = entry.get("title", "")

        # Validate required fields
        if day not in valid_days or not start or not end or not title:
            logger.debug(f"Skipping invalid timetable entry: {entry}")
            continue

        # Normalize type
        entry_type = entry.get("type", "class").lower()
        if entry_type not in valid_types:
            entry_type = "class"

        valid_entries.append({
            "day_of_week": day,
            "start_time": start,
            "end_time": end,
            "title": title.strip(),
            "location": entry.get("location"),
            "type": entry_type,
        })

    logger.info(f"Timetable extraction: {len(valid_entries)} valid entries from {len(entries)} parsed")
    return valid_entries if valid_entries else None
