
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.v1.router import api_router


# --------------------------------------------------
# FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "Agricultural Commodity Price Forecasting "
        "and Market Intelligence Platform"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)


# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://agri-market-intelligence-eight.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# API Router Registration
# --------------------------------------------------

app.include_router(
    api_router,
    prefix=settings.API_V1_PREFIX
)


# --------------------------------------------------
# Root Endpoint
# --------------------------------------------------

@app.get("/", tags=["System"])
def root():
    return {
        "application": settings.PROJECT_NAME,
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "AgriMarket Intelligence API"
    }


# --------------------------------------------------
# Application Information
# --------------------------------------------------

@app.get("/api/info", tags=["System"])
def application_info():
    return {
        "project": settings.PROJECT_NAME,
        "api_version": settings.API_V1_PREFIX,
        "available_modules": [
            "Market Prices",
            "AI Forecasting",
            "Markets",
            "Analytics",
            "Authentication"
        ]
    }
