
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import price_service
from app.schemas.market_price import MarketPriceResponse

router = APIRouter()


@router.get("/", summary="Get historical commodity prices")
def get_prices(
    state: str | None = None,
    district: str | None = None,
    market: str | None = None,
    commodity: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    return price_service.get_historical_prices(
        db=db,
        state=state,
        district=district,
        market=market,
        commodity=commodity,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size
    )


@router.get("/commodities")
def get_commodities(db: Session = Depends(get_db)):
    return price_service.get_available_commodities(db)


@router.get("/states")
def get_states(db: Session = Depends(get_db)):
    return price_service.get_available_states(db)


@router.get("/latest", response_model=MarketPriceResponse)
def get_latest_price(
    state: str,
    market: str,
    commodity: str,
    db: Session = Depends(get_db)
):
    from fastapi import HTTPException

    result = price_service.get_latest_price(
        db, state, market, commodity
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No matching market price found"
        )

    return result
