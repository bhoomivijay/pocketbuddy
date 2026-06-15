"""
PocketBuddy Backend — FastAPI Application Entry Point

Configures:
- Logging
- CORS middleware
- Route registration
- Startup/shutdown events
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.utils.supabase import get_supabase_client

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # Startup: validate critical dependencies
    logger.info("PocketBuddy API starting up...")

    try:
        # Verify Supabase connection is viable
        client = get_supabase_client()
        logger.info("Supabase client initialized")
    except RuntimeError as e:
        logger.error(f"Startup failed — Supabase unavailable: {e}")
        raise

    logger.info("PocketBuddy API ready")
    yield

    # Shutdown
    logger.info("PocketBuddy API shutting down...")


# Import routers after config is loaded
from app.api import (  # noqa: E402
    profile,
    schedule,
    events,
    expenses,
    wellness,
    savings_goals,
    recommendations,
    chat,
    demo,
)

app = FastAPI(
    title="PocketBuddy API",
    description="AI-powered student life companion backend",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend origin in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict to VITE_API_URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(profile.router, prefix="/api/profile", tags=["Profile"])
app.include_router(schedule.router, prefix="/api/schedule", tags=["Schedule"])
app.include_router(events.router, prefix="/api/events", tags=["Events"])
app.include_router(expenses.router, prefix="/api/expenses", tags=["Expenses"])
app.include_router(wellness.router, prefix="/api/wellness", tags=["Wellness"])
app.include_router(savings_goals.router, prefix="/api/savings-goals", tags=["Savings Goals"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["Recommendations"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(demo.router, prefix="/api/demo", tags=["Demo"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint. Returns 200 if the API is running."""
    return {"status": "ok", "service": "pocketbuddy-api"}
