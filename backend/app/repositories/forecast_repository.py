
from sqlalchemy.orm import Session

from app.models.forecast import Forecast


def get_by_id(db: Session, forecast_id: int):
    return db.query(Forecast).filter(
        Forecast.id == forecast_id
    ).first()


def get_forecasts(
    db: Session,
    state: str,
    district: str,
    market: str,
    commodity: str,
    horizon: int
):
    return (
        db.query(Forecast)
        .filter(
            Forecast.state == state,
            Forecast.district == district,
            Forecast.market == market,
            Forecast.commodity == commodity,
            Forecast.forecast_horizon == horizon
        )
        .order_by(Forecast.target_date.asc())
        .all()
    )


def get_latest_forecasts(
    db: Session,
    state: str | None = None,
    commodity: str | None = None,
    horizon: int | None = None,
    limit: int = 1000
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
        .limit(limit)
        .all()
    )


def create_forecast(db: Session, forecast_data: dict):
    forecast = Forecast(**forecast_data)

    db.add(forecast)
    db.commit()
    db.refresh(forecast)

    return forecast


def delete_forecast(db: Session, forecast_id: int):
    forecast = get_by_id(db, forecast_id)

    if forecast is None:
        return False

    db.delete(forecast)
    db.commit()

    return True
