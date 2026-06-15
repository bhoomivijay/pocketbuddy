"""
Authentication middleware for FastAPI.

Extracts and verifies Supabase JWT from the Authorization header.
Provides the `get_current_user` dependency for route handlers.

Usage in routes:
    @router.get("/protected")
    async def protected_route(user_id: str = Depends(get_current_user)):
        ...
"""

import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.utils.supabase import verify_token

logger = logging.getLogger(__name__)

# HTTPBearer extracts the token from "Authorization: Bearer <token>" header.
# auto_error=True returns 403 if header is missing (we override to 401 below).
_bearer_scheme = HTTPBearer(
    auto_error=True,
    description="Supabase JWT access token",
)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> str:
    """
    FastAPI dependency that verifies the Supabase JWT and returns the user_id.

    This dependency:
    1. Extracts the Bearer token from the Authorization header
    2. Verifies it against Supabase Auth (checks signature, expiry)
    3. Extracts the user_id (UUID) from the verified token
    4. Attaches user info to request.state for downstream access

    Args:
        request: The incoming FastAPI request object.
        credentials: Automatically extracted Bearer token.

    Returns:
        The authenticated user's UUID as a string.

    Raises:
        HTTPException 401: If the token is missing, invalid, or expired.
    """
    if not credentials or not credentials.credentials:
        logger.warning("Authentication attempt with missing credentials")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        # Verify token with Supabase Auth
        user_data = verify_token(token)
        user_id: str = user_data["id"]

        # Attach to request state for potential downstream use
        request.state.user_id = user_id
        request.state.user_email = user_data.get("email")
        request.state.access_token = token

        logger.debug(f"Authenticated request from user: {user_id}")
        return user_id

    except ValueError as e:
        # Token verification failed (invalid, expired, malformed)
        logger.warning(f"Authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except RuntimeError as e:
        # Supabase client not configured or unreachable
        logger.error(f"Authentication service error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable.",
        )
    except Exception as e:
        # Unexpected error — log full details but don't expose to client
        logger.error(f"Unexpected authentication error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Type alias for cleaner route signatures
CurrentUser = Annotated[str, Depends(get_current_user)]
