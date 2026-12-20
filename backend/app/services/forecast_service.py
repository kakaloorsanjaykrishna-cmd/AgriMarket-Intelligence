
from datetime import date, timedelta
import math

from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from app.models.forecast import Forecast
from app.models.market_price import MarketPrice


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SUPPORTED_HORIZONS = [7, 15, 30]
MAX_DATA_AGE_DAYS = 30


# --------------------------------------------------
# CUSTOM EXCEPTION
# --------------------------------------------------

class StaleMarketDataError(Exception):
    """Raised when the latest market observation is too old."""


# --------------------------------------------------
# GET FORECASTS
# --------------------------------------------------

def get_forecasts(
    db: Session,
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int,
):
    return (
        db.query(Forecast)
        .filter(
            Forecast.state == state,
            Forecast.district == district,
            Forecast.market == market,
            Forecast.commodity == commodity,
            Forecast.forecast_horizon == horizon,
        )
        .order_by(Forecast.target_date.asc())
        .all()
    )


# --------------------------------------------------
# GET LATEST FORECASTS
# --------------------------------------------------

def get_latest_forecasts(
    db: Session,
    state: str | None = None,
    commodity: str | None = None,
    horizon: int | None = None,
):
    query = db.query(Forecast)

    if state:
        query = query.filter(Forecast.state == state)

    if commodity:
        query = query.filter(Forecast.commodity == commodity)

    if horizon:
        query = query.filter(
            Forecast.forecast_horizon == horizon
        )

    return (
        query
        .order_by(Forecast.created_at.desc())
        .limit(1000)
        .all()
    )


# --------------------------------------------------
# GENERATE PERSISTENCE FORECAST
# --------------------------------------------------

def generate_persistence_forecast(
    db: Session,
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int,
):
    if horizon not in SUPPORTED_HORIZONS:
        raise ValueError(
            "Forecast horizon must be 7, 15 or 30 days."
        )

    latest_price = (
        db.query(MarketPrice)
        .filter(
            MarketPrice.state == state,
            MarketPrice.district == district,
            MarketPrice.market == market,
            or_(
                MarketPrice.commodity_group == commodity,
                MarketPrice.commodity == commodity,
            ),
            MarketPrice.modal_price.isnot(None),
            MarketPrice.modal_price > 0,
        )
        .order_by(
            MarketPrice.arrival_date.desc(),
            MarketPrice.id.desc(),
        )
        .first()
    )

    if latest_price is None:
        return None

    origin_date = latest_price.arrival_date
    current_price = float(latest_price.modal_price)

    today = date.today()

    data_age_days = (today - origin_date).days

    if data_age_days < 0:
        raise StaleMarketDataError(
            "Market observation date is in the future."
        )

    if data_age_days > MAX_DATA_AGE_DAYS:
        raise StaleMarketDataError(
            f"Market data is {data_age_days} days old. "
            f"Maximum allowed age is {MAX_DATA_AGE_DAYS} days."
        )

    # Persistence baseline:
    # Future price is assumed equal to the latest observed price.
    predicted_price = current_price

    target_date = origin_date + timedelta(days=horizon)

    forecast_data = {
        "state": state,
        "district": district,
        "market": market,
        "commodity": commodity,
        "forecast_horizon": horizon,
        "forecast_origin_date": origin_date,
        "target_date": target_date,
        "predicted_price": predicted_price,
        "actual_price": None,
        "model_name": "PersistenceBaseline",
        "model_version": "1.0",
    }

    forecast = Forecast(**forecast_data)

    db.add(forecast)
    db.commit()
    db.refresh(forecast)

    return forecast


# --------------------------------------------------
# SAVE FORECAST
# --------------------------------------------------

def save_forecast(
    db: Session,
    forecast_data: dict,
):
    forecast = Forecast(**forecast_data)

    db.add(forecast)
    db.commit()
    db.refresh(forecast)

    return forecast


# --------------------------------------------------
# HISTORICAL WALK-FORWARD BACKTESTING
# --------------------------------------------------

def run_historical_backtest(
    db: Session,
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int,
    tolerance_days: int = 7,
):
    """
    Evaluate the PersistenceBaseline using historical observations.

    Predictions use only observations available on or before
    the forecast origin date.

    Actual prices are matched to the first available observation
    on or after the target date, within the allowed tolerance.

    Historical backtest results are not saved as live forecasts.
    """

    if horizon not in SUPPORTED_HORIZONS:
        raise ValueError(
            "Horizon must be 7, 15 or 30 days."
        )

    if not 0 <= tolerance_days <= 7:
        raise ValueError(
            "Tolerance must be between 0 and 7 days."
        )

    # Retrieve daily average prices for the selected market.
    daily_prices = (
        db.query(
            MarketPrice.arrival_date.label("observation_date"),
            func.avg(
                MarketPrice.modal_price
            ).label("average_price"),
        )
        .filter(
            MarketPrice.state == state,
            MarketPrice.district == district,
            MarketPrice.market == market,
            or_(
                MarketPrice.commodity_group == commodity,
                MarketPrice.commodity == commodity,
            ),
            MarketPrice.modal_price.isnot(None),
            MarketPrice.modal_price > 0,
        )
        .group_by(MarketPrice.arrival_date)
        .order_by(MarketPrice.arrival_date.asc())
        .all()
    )

    observations = [
        {
            "date": row.observation_date,
            "price": float(row.average_price),
        }
        for row in daily_prices
        if row.average_price is not None
    ]

    if len(observations) < 3:
        raise ValueError(
            "Insufficient historical observations for backtesting."
        )

    errors = []
    percentage_errors = []
    predictions = []

    # Walk-forward evaluation.
    for index, origin in enumerate(observations):

        origin_date = origin["date"]
        origin_price = origin["price"]

        target_date = origin_date + timedelta(days=horizon)

        # Find the first actual observation on or after target date.
        # Only observations after the forecast origin are considered.
        actual = next(
            (
                observation
                for observation in observations[index + 1:]
                if (
                    target_date
                    <= observation["date"]
                    <= target_date + timedelta(days=tolerance_days)
                )
            ),
            None,
        )

        if actual is None:
            continue

        predicted_price = origin_price
        actual_price = actual["price"]

        error = predicted_price - actual_price

        errors.append(error)

        if actual_price > 0:
            percentage_errors.append(
                abs(error) / actual_price * 100
            )

        predictions.append(
            {
                "forecast_origin_date": origin_date,
                "target_date": target_date,
                "actual_observation_date": actual["date"],
                "effective_horizon_days": (
                    actual["date"] - origin_date
                ).days,
                "predicted_price": round(predicted_price, 2),
                "actual_price": round(actual_price, 2),
                "absolute_error": round(abs(error), 2),
            }
        )

    if not errors:
        raise ValueError(
            "No matching historical prediction and actual-price "
            "pairs were found for this market and horizon."
        )

    # --------------------------------------------------
    # EVALUATION METRICS
    # --------------------------------------------------

    mae = (
        sum(abs(error) for error in errors)
        / len(errors)
    )

    rmse = math.sqrt(
        sum(error ** 2 for error in errors)
        / len(errors)
    )

    mape = (
        sum(percentage_errors) / len(percentage_errors)
        if percentage_errors
        else None
    )

    return {
        "state": state,
        "district": district,
        "market": market,
        "commodity": commodity,
        "forecast_horizon": horizon,
        "model_name": "PersistenceBaseline",
        "evaluation_type": "Historical Walk-Forward Backtest",
        "is_live_forecast": False,
        "tolerance_days": tolerance_days,
        "total_observations": len(observations),
        "evaluated_forecasts": len(predictions),
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": (
            round(mape, 2)
            if mape is not None
            else None
        ),
        "evaluation_start": predictions[0][
            "forecast_origin_date"
        ],
        "evaluation_end": predictions[-1][
            "actual_observation_date"
        ],
        "predictions": predictions,
    }

def run_historical_backtest(
    db: Session,
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int,
    tolerance_days: int = 7,
):
    """
    Historical walk-forward backtesting for PersistenceBaseline.

    Uses historical observations only.
    Does not apply the live forecast freshness restriction.
    Does not save historical predictions as live forecasts.
    """

    if horizon not in SUPPORTED_HORIZONS:
        raise ValueError("Horizon must be 7, 15 or 30 days.")

    if not 0 <= tolerance_days <= 7:
        raise ValueError("Tolerance must be between 0 and 7 days.")

    # Normalize user-supplied filters.
    state_value = state.strip().lower()
    district_value = district.strip().lower()
    market_value = market.strip().lower()
    commodity_value = commodity.strip().lower()

    # Match exact commodity OR commodity group.
    commodity_filter = or_(
        func.lower(func.trim(MarketPrice.commodity)) == commodity_value,
        func.lower(func.trim(MarketPrice.commodity_group)) == commodity_value,
    )

    daily_prices = (
        db.query(
            MarketPrice.arrival_date.label("observation_date"),
            func.avg(MarketPrice.modal_price).label("average_price"),
        )
        .filter(
            func.lower(func.trim(MarketPrice.state)) == state_value,
            func.lower(func.trim(MarketPrice.district)) == district_value,
            func.lower(func.trim(MarketPrice.market)) == market_value,
            commodity_filter,
            MarketPrice.arrival_date.isnot(None),
            MarketPrice.modal_price.isnot(None),
            MarketPrice.modal_price > 0,
        )
        .group_by(MarketPrice.arrival_date)
        .order_by(MarketPrice.arrival_date.asc())
        .all()
    )

    observations = [
        {
            "date": row.observation_date,
            "price": float(row.average_price),
        }
        for row in daily_prices
        if row.average_price is not None
    ]

    if len(observations) < 3:
        raise ValueError(
            f"Only {len(observations)} valid historical observations found. "
            f"Filters: state='{state}', district='{district}', "
            f"market='{market}', commodity='{commodity}'. "
            "At least 3 observations are required."
        )

    predictions = []
    errors = []
    percentage_errors = []

    # Walk-forward evaluation.
    for index, origin in enumerate(observations):
        origin_date = origin["date"]
        origin_price = origin["price"]

        target_date = origin_date + timedelta(days=horizon)

        # Find the first available actual observation within tolerance.
        actual = next(
            (
                observation
                for observation in observations[index + 1:]
                if target_date
                <= observation["date"]
                <= target_date + timedelta(days=tolerance_days)
            ),
            None,
        )

        if actual is None:
            continue

        predicted_price = origin_price
        actual_price = actual["price"]

        error = predicted_price - actual_price
        absolute_error = abs(error)

        errors.append(error)

        if actual_price > 0:
            percentage_errors.append(
                absolute_error / actual_price * 100
            )

        predictions.append({
            "forecast_origin_date": origin_date,
            "target_date": target_date,
            "actual_observation_date": actual["date"],
            "effective_horizon_days": (
                actual["date"] - origin_date
            ).days,
            "predicted_price": round(predicted_price, 2),
            "actual_price": round(actual_price, 2),
            "absolute_error": round(absolute_error, 2),
        })

    if not predictions:
        raise ValueError(
            f"Found {len(observations)} historical observations, "
            f"but no matching prediction/actual pairs. "
            f"Horizon={horizon} days, tolerance={tolerance_days} days. "
            "Try a longer tolerance or a different horizon."
        )

    mae = sum(abs(error) for error in errors) / len(errors)

    rmse = math.sqrt(
        sum(error ** 2 for error in errors) / len(errors)
    )

    mape = (
        sum(percentage_errors) / len(percentage_errors)
        if percentage_errors
        else None
    )

    return {
        "state": state,
        "district": district,
        "market": market,
        "commodity": commodity,
        "forecast_horizon": horizon,
        "model_name": "PersistenceBaseline",
        "evaluation_type": "Historical Walk-Forward Backtest",
        "is_live_forecast": False,
        "tolerance_days": tolerance_days,
        "total_observations": len(observations),
        "evaluated_forecasts": len(predictions),
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2) if mape is not None else None,
        "evaluation_start": predictions[0]["forecast_origin_date"],
        "evaluation_end": predictions[-1]["actual_observation_date"],
        "predictions": predictions,
    }

