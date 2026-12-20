
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.market_price import MarketPrice


# --------------------------------------------------
# DASHBOARD SUMMARY
# --------------------------------------------------

def get_dashboard_summary(db: Session):
    total_records = (
        db.query(func.count(MarketPrice.id)).scalar() or 0
    )

    total_markets = (
        db.query(func.count(func.distinct(MarketPrice.market))).scalar() or 0
    )

    total_commodities = (
        db.query(
            func.count(func.distinct(MarketPrice.commodity_group))
        )
        .filter(MarketPrice.commodity_group.isnot(None))
        .scalar() or 0
    )

    total_states = (
        db.query(func.count(func.distinct(MarketPrice.state))).scalar() or 0
    )

    latest_data_date = (
        db.query(func.max(MarketPrice.arrival_date)).scalar()
    )

    return {
        "total_records": total_records,
        "total_markets": total_markets,
        "total_commodities": total_commodities,
        "total_states": total_states,
        "latest_data_date": (
            latest_data_date.isoformat() if latest_data_date else None
        )
    }


# --------------------------------------------------
# COMMODITY SUMMARY
# --------------------------------------------------

def get_commodity_summary(
    db: Session,
    commodity: str,
    state: str = None
):
    commodity = commodity.strip()
    state = state.strip() if state else None

    query = db.query(
        func.count(MarketPrice.id).label("total_records"),
        func.avg(MarketPrice.modal_price).label("average_price"),
        func.min(MarketPrice.modal_price).label("minimum_price"),
        func.max(MarketPrice.modal_price).label("maximum_price")
    ).filter(
        MarketPrice.commodity_group == commodity,
        MarketPrice.modal_price.isnot(None)
    )

    if state:
        query = query.filter(MarketPrice.state == state)

    result = query.first()

    latest_query = db.query(
        MarketPrice.modal_price,
        MarketPrice.arrival_date
    ).filter(
        MarketPrice.commodity_group == commodity,
        MarketPrice.modal_price.isnot(None)
    )

    if state:
        latest_query = latest_query.filter(
            MarketPrice.state == state
        )

    latest = (
        latest_query
        .order_by(MarketPrice.arrival_date.desc())
        .first()
    )

    return {
        "commodity": commodity,
        "state": state,
        "total_records": result.total_records or 0,
        "average_price": (
            round(float(result.average_price), 2)
            if result.average_price is not None else 0
        ),
        "minimum_price": (
            float(result.minimum_price)
            if result.minimum_price is not None else 0
        ),
        "maximum_price": (
            float(result.maximum_price)
            if result.maximum_price is not None else 0
        ),
        "latest_price": (
            float(latest.modal_price) if latest else None
        ),
        "latest_date": (
            latest.arrival_date.isoformat() if latest else None
        )
    }


# --------------------------------------------------
# PRICE TREND
# --------------------------------------------------

def get_price_trend(
    db: Session,
    commodity: str,
    state: str = None,
    market: str = None
):
    # Normalize incoming parameters
    commodity = commodity.strip()
    state = state.strip() if state else None
    market = market.strip() if market else None

    query = db.query(
        MarketPrice.arrival_date.label("arrival_date"),
        func.avg(MarketPrice.modal_price).label("modal_price"),
        func.count(MarketPrice.id).label("record_count")
    ).filter(
        MarketPrice.commodity_group == commodity,
        MarketPrice.modal_price.isnot(None)
    )

    if state:
        query = query.filter(
            MarketPrice.state == state
        )

    if market:
        query = query.filter(
            MarketPrice.market == market
        )

    return (
        query
        .group_by(MarketPrice.arrival_date)
        .order_by(MarketPrice.arrival_date.asc())
        .all()
    )


# --------------------------------------------------
# MARKET COMPARISON
# --------------------------------------------------

def compare_markets(
    db: Session,
    commodity: str,
    state: str = None
):
    commodity = commodity.strip()
    state = state.strip() if state else None

    query = db.query(
        MarketPrice.market.label("market"),
        MarketPrice.district.label("district"),
        MarketPrice.state.label("state"),
        func.avg(MarketPrice.modal_price).label("average_price"),
        func.min(MarketPrice.modal_price).label("minimum_price"),
        func.max(MarketPrice.modal_price).label("maximum_price"),
        func.count(MarketPrice.id).label("record_count")
    ).filter(
        MarketPrice.commodity_group == commodity,
        MarketPrice.modal_price.isnot(None)
    )

    if state:
        query = query.filter(
            MarketPrice.state == state
        )

    results = (
        query
        .group_by(
            MarketPrice.market,
            MarketPrice.district,
            MarketPrice.state
        )
        .order_by(
            func.avg(MarketPrice.modal_price).asc()
        )
        .limit(20)
        .all()
    )

    return [
        {
            "market": row.market,
            "district": row.district,
            "state": row.state,
            "average_price": round(float(row.average_price), 2),
            "minimum_price": float(row.minimum_price),
            "maximum_price": float(row.maximum_price),
            "record_count": row.record_count
        }
        for row in results
    ]
