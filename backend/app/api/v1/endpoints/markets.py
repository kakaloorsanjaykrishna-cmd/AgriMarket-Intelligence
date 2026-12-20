
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.market_price import MarketPrice
from app.services.analytics_service import compare_markets

router = APIRouter()


@router.get("/")
def get_markets(
    state: str | None = None,
    commodity: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(
        MarketPrice.state,
        MarketPrice.district,
        MarketPrice.market
    )

    if state:
        query = query.filter(MarketPrice.state == state)

    if commodity:
        query = query.filter(
            MarketPrice.commodity_group == commodity
        )

    rows = (
        query
        .distinct()
        .order_by(
            MarketPrice.state,
            MarketPrice.district,
            MarketPrice.market
        )
        .limit(1000)
        .all()
    )

    return [
        {
            "state": row.state,
            "district": row.district,
            "market": row.market
        }
        for row in rows
    ]


@router.get("/compare")
def compare_market_prices(
    commodity: str,
    state: str | None = None,
    db: Session = Depends(get_db)
):
    return compare_markets(
        db,
        commodity,
        state
    )
