
from datetime import date
from pydantic import BaseModel


class PriceSummary(BaseModel):
    commodity: str
    average_price: float
    minimum_price: float
    maximum_price: float
    latest_price: float
    total_records: int


class MarketComparison(BaseModel):
    state: str
    district: str
    market: str
    commodity: str
    modal_price: float
    arrival_date: date


class PriceTrend(BaseModel):
    arrival_date: date
    modal_price: float


class DashboardSummary(BaseModel):
    total_records: int
    total_markets: int
    total_commodities: int
    total_states: int
    latest_data_date: date | None = None
