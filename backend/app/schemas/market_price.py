
from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class MarketPriceBase(BaseModel):
    state: str
    district: str
    market: str
    commodity: str
    commodity_group: str | None = None
    variety: str | None = None
    grade: str | None = None
    arrival_date: date
    min_price: float | None = None
    max_price: float | None = None
    modal_price: float = Field(gt=0)
    commodity_code: str | None = None


class MarketPriceResponse(MarketPriceBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class MarketPriceFilter(BaseModel):
    state: str | None = None
    district: str | None = None
    market: str | None = None
    commodity: str | None = None
    start_date: date | None = None
    end_date: date | None = None

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=1000)
