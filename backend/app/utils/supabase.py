"""
Supabase client initialization and management.

Provides two client types:
1. Service client (service_role key) — bypasses RLS for backend operations.
2. User client (per-request) — respects RLS, used for user-scoped queries.

The service client is a singleton created once at startup.
User clients are created per-request with the user's JWT.
"""

import logging
from typing import Optional

from supabase import create_client, Client

from app.config import settings

logger = logging.getLogger(__name__)

# Singleton service client (bypasses RLS)
_service_client: Optional[Client] = None


def get_supabase_client() -> Client:
    """
    Return the singleton Supabase service client.

    This client uses the service_role key and bypasses Row Level Security.
    Use for backend operations where RLS should not apply (e.g., demo data loading).
    
    For user-scoped operations, prefer get_user_client() which respects RLS.
    """
    global _service_client

    if _service_client is None:
        if not settings.supabase_url or not settings.supabase_service_key:
            logger.error("Supabase URL or service key not configured")
            raise RuntimeError(
                "Supabase configuration missing. "
                "Set SUPABASE_URL and SUPABASE_SERVICE_KEY environment variables."
            )

        try:
            _service_client = create_client(
                supabase_url=settings.supabase_url,
                supabase_key=settings.supabase_service_key,
            )
            logger.info("Supabase service client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}")
            raise RuntimeError(f"Supabase client initialization failed: {e}")

    return _service_client


def get_user_client(access_token: str) -> Client:
    """
    Create a Supabase client authenticated as a specific user.

    This client respects RLS policies because it uses the user's JWT
    rather than the service role key.

    Args:
        access_token: The user's Supabase JWT access token.

    Returns:
        A Supabase client scoped to the authenticated user.
    """
    if not settings.supabase_url:
        raise RuntimeError("Supabase URL not configured")

    try:
        client = create_client(
            supabase_url=settings.supabase_url,
            supabase_key=settings.supabase_service_key,
        )
        # Set the auth token so RLS applies for this user
        client.auth.set_session(access_token=access_token, refresh_token="")
        return client
    except Exception as e:
        logger.error(f"Failed to create user-scoped Supabase client: {e}")
        raise


def verify_token(access_token: str) -> dict:
    """
    Verify a Supabase JWT and return the user object.

    Makes a direct HTTP call to GoTrue's /auth/v1/user endpoint with explicit
    headers (apikey + Authorization). This avoids supabase-py auth quirks where
    the service key can be rejected as an invalid apikey.

    Args:
        access_token: Bearer token from the Authorization header.

    Returns:
        Dict with user information including 'id', 'email', etc.

    Raises:
        ValueError: If the token is invalid or expired.
    """
    import httpx

    url = f"{settings.supabase_url}/auth/v1/user"
    headers = {
        "apikey": settings.supabase_service_key,
        "Authorization": f"Bearer {access_token}",
    }

    try:
        response = httpx.get(url, headers=headers, timeout=10.0)

        if response.status_code != 200:
            logger.warning(
                f"Token verification failed: {response.status_code} {response.text}"
            )
            raise ValueError(f"Invalid or expired token (status {response.status_code})")

        user = response.json()

        if not user or "id" not in user:
            raise ValueError("Token verification returned no user")

        logger.debug(f"Token verified for user: {user['id']}")
        return {
            "id": user["id"],
            "email": user.get("email"),
            "role": user.get("role"),
            "created_at": user.get("created_at"),
        }

    except ValueError:
        raise
    except Exception as e:
        logger.warning(f"Token verification failed: {e}")
        raise ValueError(f"Invalid or expired token: {e}")
