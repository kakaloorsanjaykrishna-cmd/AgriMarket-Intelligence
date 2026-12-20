
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.market_price import MarketPrice


def get_by_id(db: Session, price_id: int):
    return db.query(MarketPrice).filter(
        MarketPrice.id == price_id
    ).first()


def get_prices(
    db: Session,
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    skip: int = 0,
    limit: int = 50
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

    return (
        query
        .order_by(MarketPrice.arrival_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def count_prices(
    db: Session,
    state: str | None = None,
    commodity: str | None = None
):
    query = db.query(func.count(MarketPrice.id))

    if state:
        query = query.filter(MarketPrice.state == state)

    if commodity:
        query = query.filter(
            MarketPrice.commodity_group == commodity
        )

    return query.scalar() or 0


def get_commodities(db: Session):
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


def get_states(db: Session):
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


def get_distinct_markets(
    db: Session,
    state: str | None = None
):
    query = db.query(
        MarketPrice.state,
        MarketPrice.district,
        MarketPrice.market
    )

    if state:
        query = query.filter(MarketPrice.state == state)

    return query.distinct().order_by(
        MarketPrice.state,
        MarketPrice.district,
        MarketPrice.market
    ).all()
