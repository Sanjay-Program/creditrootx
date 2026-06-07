"""
CREDITROOT X — FastAPI Backend
Main application entry point.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import uvicorn

from config.settings import settings
from api.routes import credit, loans, attestations, users, analytics, governance
from api.middleware.rate_limiter import RateLimiterMiddleware
from api.middleware.auth import AuthMiddleware
import importlib.util
import os
import sys

# Dynamically import the local graphql schema to prevent shadowing the third-party graphql library
graphql_dir = os.path.dirname(os.path.abspath(__file__))
schema_path = os.path.join(graphql_dir, "graphql", "schema.py")
spec = importlib.util.spec_from_file_location("local_graphql_schema", schema_path)
local_graphql_schema = importlib.util.module_from_spec(spec)
sys.modules["local_graphql_schema"] = local_graphql_schema
spec.loader.exec_module(local_graphql_schema)
graphql_app = local_graphql_schema.graphql_app


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup / shutdown lifecycle."""
    print(f"🚀 CREDITROOT X API starting on {settings.HOST}:{settings.PORT}")
    print(f"   Environment: {settings.ENVIRONMENT}")
    print(f"   Database:    {settings.DATABASE_URL[:40]}...")
    yield
    print("🛑 CREDITROOT X API shutting down...")


app = FastAPI(
    title="CREDITROOT X API",
    description=(
        "Decentralized Financial Identity & Undercollateralized Lending Protocol. "
        "AI-powered credit scoring, soulbound identities, and community attestations."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# =========================================================
# MIDDLEWARE
# =========================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# =========================================================
# ROUTERS
# =========================================================
API_PREFIX = "/api/v1"

app.include_router(users.router,        prefix=f"{API_PREFIX}/users",        tags=["Users"])
app.include_router(credit.router,       prefix=f"{API_PREFIX}/credit",       tags=["Credit Scoring"])
app.include_router(loans.router,        prefix=f"{API_PREFIX}/loans",        tags=["Lending"])
app.include_router(attestations.router, prefix=f"{API_PREFIX}/attestations", tags=["Attestations"])
app.include_router(analytics.router,    prefix=f"{API_PREFIX}/analytics",    tags=["Analytics"])
app.include_router(governance.router,   prefix=f"{API_PREFIX}/governance",   tags=["Governance"])

# GraphQL endpoint
app.include_router(graphql_app, prefix="/graphql", tags=["GraphQL"])


# =========================================================
# HEALTH CHECK
# =========================================================
@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "creditrootx-api",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "name":        "CREDITROOT X API",
        "version":     "1.0.0",
        "description": "Decentralized Financial Identity Protocol",
        "docs":        "/docs",
        "graphql":     "/graphql",
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.ENVIRONMENT == "development",
        workers=1 if settings.ENVIRONMENT == "development" else 4,
    )
