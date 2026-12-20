
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.market_price import MarketPrice


def get_historical_prices(
    db: Session,
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = 1,
    page_size: int = 50
):
    query = db.query(MarketPrice)

    if state:
        query = query.filter(MarketPrice.state == state)

    if district:
        query = query.filter(MarketPrice.district == district)

    if market:
        query = query.filter(MarketPrice.market == market)

    if commodity:
        query = query.filter(
            MarketPrice.commodity_group == commodity
        )

    if start_date:
        query = query.filter(
            MarketPrice.arrival_date >= start_date
        )

    if end_date:
        query = query.filter(
            MarketPrice.arrival_date <= end_date
        )

    total = query.count()

    records = (
        query
        .order_by(MarketPrice.arrival_date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": records
    }


def get_available_commodities(db: Session):
    return [
        row[0]
        for row in (
            db.query(MarketPrice.commodity_group)
            .filter(MarketPrice.commodity_group.isnot(None))
            .distinct()
            .order_by(MarketPrice.commodity_group)
            .all()
        )
    ]


def get_available_states(db: Session):
    return [
        row[0]
        for row in (
            db.query(MarketPrice.state)
            .distinct()
            .order_by(MarketPrice.state)
            .all()
        )
    ]


def get_latest_price(
    db: Session,
    state: str,
    market: str,
    commodity: str
):
    return (
        db.query(MarketPrice)
        .filter(
            MarketPrice.state == state,
            MarketPrice.market == market,
            MarketPrice.commodity_group == commodity
        )
        .order_by(MarketPrice.arrival_date.desc())
        .first()
    )
