from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import analytics_service


router = APIRouter()


@router.get("/dashboard")
def dashboard_summary(
    db: Session = Depends(get_db)
):
    return analytics_service.get_dashboard_summary(db)


@router.get("/commodity-summary")
def commodity_summary(
    commodity: str,
    state: str | None = None,
    db: Session = Depends(get_db)
):
    return analytics_service.get_commodity_summary(
        db,
        commodity,
        state
    )


@router.get("/price-trend")
def price_trend(
    commodity: str,
    state: str | None = None,
    market: str | None = None,
    db: Session = Depends(get_db)
):
    rows = analytics_service.get_price_trend(
        db,
        commodity,
        state,
        market
    )

    return [
        {
            "arrival_date": row.arrival_date,
            "modal_price": float(row.modal_price),
            "record_count": row.record_count
        }
        for row in rows
    ]