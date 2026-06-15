"""
Google Gemini integration — free-tier AI provider.

Mirrors the bedrock.py interface so services can use either:
1. generate_recommendation(context_json) -> dict | None
2. generate_chat_response(context_json, message, history) -> str | None
3. extract_timetable(image_bytes, media_type) -> list[dict] | None

Uses the Gemini REST API via httpx (no extra SDK needed).
Returns None on any failure so callers can fall back gracefully.
"""

import base64
import json
import logging
import time
from typing import Optional

import httpx

from app.config import settings
from app.prompts.buddy_chat import BUDDY_CHAT_SYSTEM, BUDDY_CHAT_USER
from app.prompts.recommendation import RECOMMENDATION_SYSTEM, RECOMMENDATION_USER
from app.prompts.timetable_extraction import (
    TIMETABLE_EXTRACTION_SYSTEM,
    TIMETABLE_EXTRACTION_USER,
)

logger = logging.getLogger(__name__)

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0
REQUEST_TIMEOUT = 30.0


def _is_configured() -> bool:
    return bool(settings.gemini_api_key)


def _call_gemini(
    system: str,
    parts: list[dict],
    temperature: float,
    max_tokens: int,
    json_mode: bool = False,
) -> Optional[str]:
    """
    Make a generateContent call to Gemini.

    Args:
        system: System instruction text.
        parts: List of content parts (text and/or inline_data for images).
        temperature: Sampling temperature.
        max_tokens: Max output tokens.
        json_mode: If True, request JSON response.

    Returns:
        Generated text, or None on failure.
    """
    if not _is_configured():
        logger.debug("Gemini API key not configured")
        return None

    url = f"{API_BASE}/{settings.gemini_model}:generateContent"

    generation_config: dict = {
        "temperature": temperature,
        "maxOutputTokens": max_tokens,
    }
    if json_mode:
        generation_config["responseMimeType"] = "application/json"

    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": generation_config,
    }

    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start = time.time()
            response = httpx.post(
                url,
                params={"key": settings.gemini_api_key},
                json=payload,
                timeout=REQUEST_TIMEOUT,
            )

            if response.status_code == 429:
                # Rate limited — back off and retry
                delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
                logger.warning(f"Gemini rate limited (attempt {attempt}), retrying in {delay}s")
                time.sleep(delay)
                continue

            if response.status_code != 200:
                logger.error(f"Gemini error {response.status_code}: {response.text[:300]}")
                return None

            data = response.json()
            elapsed = time.time() - start
            logger.debug(f"Gemini call succeeded in {elapsed:.2f}s (attempt {attempt})")

            candidates = data.get("candidates", [])
            if not candidates:
                logger.warning("Gemini returned no candidates")
                return None

            content_parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in content_parts).strip()

            if not text:
                logger.warning("Gemini returned empty text")
                return None

            return text

        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES:
                delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
                logger.warning(f"Gemini call failed (attempt {attempt}), retrying in {delay}s: {e}")
                time.sleep(delay)
                continue

    logger.error(f"Gemini call failed after {MAX_RETRIES} attempts: {last_error}")
    return None


# ============================================================================
# JSON EXTRACTION HELPERS
# ============================================================================


def _extract_json_object(text: str) -> Optional[dict]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass
    return None


def _extract_json_array(text: str) -> Optional[list]:
    text = text.strip()
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
        # Gemini sometimes wraps in {"entries": [...]}
        if isinstance(result, dict):
            for v in result.values():
                if isinstance(v, list):
                    return v
    except json.JSONDecodeError:
        pass
    start, end = text.find("["), text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            r = json.loads(text[start:end + 1])
            if isinstance(r, list):
                return r
        except json.JSONDecodeError:
            pass
    return None


# ============================================================================
# PUBLIC API
# ============================================================================


def generate_recommendation(context_json: str) -> Optional[dict]:
    """Generate a structured recommendation via Gemini."""
    logger.info("Generating Gemini recommendation")
    user_message = RECOMMENDATION_USER.format(context=context_json)

    text = _call_gemini(
        system=RECOMMENDATION_SYSTEM,
        parts=[{"text": user_message}],
        temperature=0.7,
        max_tokens=1024,
        json_mode=True,
    )
    if text is None:
        return None

    result = _extract_json_object(text)
    if result is None:
        logger.warning("Failed to parse Gemini recommendation as JSON")
        return None

    if not result.get("summary") or not result.get("recommendation"):
        logger.warning("Gemini recommendation missing required fields")
        return None

    logger.info("Gemini recommendation generated successfully")
    return result


def generate_chat_response(
    context_json: str,
    message: str,
    history: list[dict],
) -> Optional[str]:
    """Generate a context-aware chat response via Gemini."""
    logger.info("Generating Gemini chat response")

    history_text = ""
    if history:
        for msg in history[-10:]:
            role_label = "Student" if msg.get("role") == "user" else "PocketBuddy"
            history_text += f"{role_label}: {msg.get('content', '')}\n"

    user_message = BUDDY_CHAT_USER.format(
        context=context_json,
        history=history_text if history_text else "(No previous conversation)",
        message=message,
    )

    text = _call_gemini(
        system=BUDDY_CHAT_SYSTEM,
        parts=[{"text": user_message}],
        temperature=0.8,
        max_tokens=512,
    )
    if text is None:
        return None

    logger.info("Gemini chat response generated successfully")
    return text


def extract_timetable(image_bytes: bytes, media_type: str = "image/png") -> Optional[list[dict]]:
    """Extract structured timetable data from an image via Gemini multimodal."""
    logger.info(f"Extracting timetable via Gemini ({media_type}, {len(image_bytes)} bytes)")

    max_size = 5 * 1024 * 1024
    if len(image_bytes) > max_size:
        logger.warning(f"Image too large ({len(image_bytes)} bytes)")
        return None

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    parts = [
        {"text": TIMETABLE_EXTRACTION_USER},
        {"inline_data": {"mime_type": media_type, "data": image_b64}},
    ]

    text = _call_gemini(
        system=TIMETABLE_EXTRACTION_SYSTEM,
        parts=parts,
        temperature=0.2,
        max_tokens=4096,
        json_mode=True,
    )
    if text is None:
        return None

    entries = _extract_json_array(text)
    if entries is None:
        logger.warning("Failed to parse Gemini timetable response as JSON array")
        return None

    valid_entries: list[dict] = []
    valid_days = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
    valid_types = {"class", "lab", "tutorial"}

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        day = str(entry.get("day_of_week", "")).lower()[:3]
        start = entry.get("start_time", "")
        end = entry.get("end_time", "")
        title = entry.get("title", "")

        if day not in valid_days or not start or not end or not title:
            continue

        entry_type = str(entry.get("type", "class")).lower()
        if entry_type not in valid_types:
            entry_type = "class"

        valid_entries.append({
            "day_of_week": day,
            "start_time": start,
            "end_time": end,
            "title": str(title).strip(),
            "location": entry.get("location"),
            "type": entry_type,
        })

    logger.info(f"Gemini timetable: {len(valid_entries)} valid entries from {len(entries)} parsed")
    return valid_entries if valid_entries else None
