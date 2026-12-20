
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import forecast_service
from app.schemas.forecast import ForecastRequest, ForecastResponse
from sqlalchemy import func
from app.models.market_price import MarketPrice


# --------------------------------------------------
# ROUTER
# --------------------------------------------------

router = APIRouter()


# --------------------------------------------------
# HISTORICAL BACKTEST REQUEST
# --------------------------------------------------

class HistoricalBacktestRequest(BaseModel):
    state: str
    district: str
    market: str
    commodity: str

    forecast_horizon: int = Field(
        default=7,
        description="Historical evaluation horizon: 7, 15 or 30 days",
    )

    tolerance_days: int = Field(
        default=7,
        ge=0,
        le=7,
        description="Maximum days after target date to find actual price",
    )


# --------------------------------------------------
# GENERATE FORECAST
# --------------------------------------------------

@router.post(
    "/generate",
    response_model=ForecastResponse,
)
def generate_forecast(
    request: ForecastRequest,
    db: Session = Depends(get_db),
):
    if request.forecast_horizon not in [7, 15, 30]:
        raise HTTPException(
            status_code=400,
            detail="Forecast horizon must be 7, 15 or 30 days.",
        )

    try:
        forecast = forecast_service.generate_persistence_forecast(
            db=db,
            state=request.state,
            district=request.district,
            market=request.market,
            commodity=request.commodity,
            horizon=request.forecast_horizon,
        )

        if forecast is None:
            raise HTTPException(
                status_code=404,
                detail="No valid market price found for the selected market.",
            )

        return forecast

    except forecast_service.StaleMarketDataError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

    except HTTPException:
        raise

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Forecast generation failed: {str(exc)}",
        )


# --------------------------------------------------
# GET FORECASTS FOR A SELECTED MARKET
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[ForecastResponse],
)
def get_forecasts(
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int,
    db: Session = Depends(get_db),
):
    if horizon not in [7, 15, 30]:
        raise HTTPException(
            status_code=400,
            detail="Forecast horizon must be 7, 15 or 30 days.",
        )

    return forecast_service.get_forecasts(
        db=db,
        state=state,
        district=district,
        market=market,
        commodity=commodity,
        horizon=horizon,
    )


# --------------------------------------------------
# GET LATEST FORECASTS
# --------------------------------------------------

@router.get(
    "/latest",
    response_model=list[ForecastResponse],
)
def get_latest_forecasts(
    state: str | None = None,
    commodity: str | None = None,
    horizon: int | None = None,
    db: Session = Depends(get_db),
):
    if horizon is not None and horizon not in [7, 15, 30]:
        raise HTTPException(
            status_code=400,
            detail="Forecast horizon must be 7, 15 or 30 days.",
        )

    return forecast_service.get_latest_forecasts(
        db=db,
        state=state,
        commodity=commodity,
        horizon=horizon,
    )


# --------------------------------------------------
# HISTORICAL WALK-FORWARD BACKTEST
# --------------------------------------------------

@router.post("/backtest")
def historical_backtest(
    request: HistoricalBacktestRequest,
    db: Session = Depends(get_db),
):
    if request.forecast_horizon not in [7, 15, 30]:
        raise HTTPException(
            status_code=400,
            detail="Backtest horizon must be 7, 15 or 30 days.",
        )

    try:
        result = forecast_service.run_historical_backtest(
            db=db,
            state=request.state,
            district=request.district,
            market=request.market,
            commodity=request.commodity,
            horizon=request.forecast_horizon,
            tolerance_days=request.tolerance_days,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Historical backtesting failed: {str(exc)}",
        )
