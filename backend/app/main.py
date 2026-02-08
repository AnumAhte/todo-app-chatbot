import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import create_db_and_tables

# Export OPENAI_API_KEY to os.environ so the OpenAI Agents SDK can find it.
# pydantic-settings loads it from .env but doesn't set it in os.environ.
if settings.OPENAI_API_KEY:
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY


# Configure logging infrastructure
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S%z"
)

# Configure auth logger specifically
auth_logger = logging.getLogger("auth")
auth_logger.setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Create database tables
    - Shutdown: Cleanup (if needed)
    """
    # Startup: create tables
    await create_db_and_tables()
    yield
    # Shutdown: cleanup (none required currently)


# Create FastAPI application
app = FastAPI(
    title="Todo API - Phase III",
    description="Multi-user Todo application with AI chatbot, MCP tools, and JWT authentication",
    version="3.0.0",
    lifespan=lifespan
)

# Configure CORS middleware using environment variable
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Import routers
from app.routers import tasks
from app.routers import chat


# Root endpoint
@app.get("/", tags=["health"])
async def root():
    """Health check endpoint."""
    return {"status": "ok"}


# Mount routers
app.include_router(tasks.router)
app.include_router(chat.router)
