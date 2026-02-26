"""
Property Insight Engine — FastAPI Application Entry Point.

Teaching: This is the "main" file that wires everything together.
FastAPI uses decorators (@app.get, @app.post) to map URLs to Python functions.
We use "routers" to organize endpoints into separate files by feature.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routers import search, decide, workflow
from services.graph_service import graph_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Teaching: 'lifespan' runs code at startup and shutdown.

    Startup: Connect to Neo4j, verify xAI API key exists.
    Shutdown: Close database connections cleanly.

    This is better than @app.on_event("startup") which is deprecated.
    The 'yield' splits startup (before) and shutdown (after).
    """
    # --- STARTUP ---
    print(f"Starting {settings.app_name}...")

    if not settings.xai_api_key:
        print("WARNING: XAI_API_KEY not set. AI features will fail.")

    # Connect to Neo4j (will silently skip if Neo4j isn't running)
    try:
        graph_service.connect()
        print("Connected to Neo4j.")
    except Exception as e:
        print(f"Neo4j not available: {e}. Running without graph features.")

    yield  # App is running, serving requests

    # --- SHUTDOWN ---
    print("Shutting down...")
    graph_service.close()


app = FastAPI(
    title=settings.app_name,
    description=(
        "An AI-powered real estate decision engine — conversational search, "
        "decision summaries, and guided workflows."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# --- CORS Middleware ---
# Teaching: CORS (Cross-Origin Resource Sharing) is a browser security feature.
# Without this, your React app (localhost:3000) can't call your API (localhost:8000)
# because they're on different "origins" (different ports = different origin).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (CloudFront, localhost, etc.)
    allow_credentials=True,
    allow_methods=["*"],     # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],     # Allow all headers
)

# --- Register Routers ---
# Teaching: Routers let you split endpoints into separate files.
# prefix="/api/v1" means all routes in search.py start with /api/v1
# tags help organize the auto-generated docs at /docs
app.include_router(search.router, prefix="/api/v1", tags=["Search"])
app.include_router(decide.router, prefix="/api/v1", tags=["Decide"])
app.include_router(workflow.router, prefix="/api/v1", tags=["Workflow"])


@app.get("/health")
async def health_check():
    """
    Teaching: Health check endpoints are standard practice.
    Load balancers, Docker, and Kubernetes use them to verify the app is alive.
    """
    return {
        "status": "healthy",
        "service": settings.app_name,
        "neo4j_connected": graph_service.is_connected(),
    }


# --- Lambda Handler ---
# Teaching: AWS Lambda doesn't speak HTTP natively. It sends events (JSON dicts).
# Mangum translates Lambda events into ASGI requests that FastAPI understands.
# When running locally with uvicorn, this is ignored — it only activates on Lambda.
from mangum import Mangum  # noqa: E402

handler = Mangum(app)
