"""
Post-Deployment Sentry - FastAPI Backend

Listens for GitHub Actions workflow events via webhook and queues them for processing.
Provides REST API for incident management and file upload analysis.
"""

from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import os

from .webhook_handler import handle_github_webhook
from .redis_queue import test_redis_connection
from .database import init_database, test_connection as test_db_connection
from .incidents import router as incidents_router
from .upload import router as upload_router
from .analysis import router as analysis_router
from .logs import router as logs_router
from .projects import router as projects_router
from .ingest import router as ingest_router

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - startup and shutdown events."""
    # Startup
    logger.info("Starting Post-Deployment Sentry...")
    
    # Test Redis connection
    if test_redis_connection():
        logger.info("✅ Redis connection established")
    else:
        logger.warning("⚠️ Redis connection failed - events will not be queued")
    
    # Initialize database
    try:
        init_database()
        if test_db_connection():
            logger.info("✅ Database connection established")
        else:
            logger.warning("⚠️ Database connection failed")
    except Exception as e:
        logger.error(f"Database initialization error: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Post-Deployment Sentry...")


app = FastAPI(
    title="Post-Deployment Sentry",
    description="Monitors GitHub Actions deployments and detects post-deployment issues",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(incidents_router)
app.include_router(upload_router)
app.include_router(analysis_router)
app.include_router(logs_router)
app.include_router(projects_router)
app.include_router(ingest_router)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "Post-Deployment Sentry",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check with Redis and Database status."""
    redis_ok = test_redis_connection()
    db_ok = test_db_connection()
    
    all_ok = redis_ok and db_ok
    
    return {
        "status": "healthy" if all_ok else "degraded",
        "redis": "connected" if redis_ok else "disconnected",
        "database": "connected" if db_ok else "disconnected"
    }


@app.post("/webhook/github")
async def github_webhook(
    request: Request,
    x_github_event: str = Header(None, alias="X-GitHub-Event")
):
    """
    GitHub webhook endpoint for workflow_run events.
    
    Receives workflow events from GitHub Actions and queues
    deployment metadata for processing.
    """
    return await handle_github_webhook(request, x_github_event)


# Run with: uvicorn app.main:app --reload --port 8000