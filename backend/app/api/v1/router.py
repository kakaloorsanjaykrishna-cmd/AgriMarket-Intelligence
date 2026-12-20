
from fastapi import APIRouter

from app.api.v1.endpoints import (
    prices,
    forecasts,
    markets,
    analytics,
    auth,
    anomalies,
)

# --------------------------------------------------
# API V1 Router
# --------------------------------------------------

api_router = APIRouter()


# --------------------------------------------------
# Market Prices
# --------------------------------------------------

api_router.include_router(
    prices.router,
    prefix="/prices",
    tags=["Market Prices"],
)


# --------------------------------------------------
# AI Forecasting
# --------------------------------------------------

api_router.include_router(
    forecasts.router,
    prefix="/forecasts",
    tags=["AI Forecasting"],
)


# --------------------------------------------------
# Markets
# --------------------------------------------------

api_router.include_router(
    markets.router,
    prefix="/markets",
    tags=["Markets"],
)


# --------------------------------------------------
# Analytics
# --------------------------------------------------

api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["Analytics"],
)


# --------------------------------------------------
# Authentication
# --------------------------------------------------

api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"],
)


# --------------------------------------------------
# Anomaly Detection
# --------------------------------------------------

api_router.include_router(
    anomalies.router,
    prefix="/anomalies",
    tags=["Anomaly Detection"],
)
