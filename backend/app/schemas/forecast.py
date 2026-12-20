
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ForecastBase(BaseModel):
    state: str
    district: str
    market: str
    commodity: str

    forecast_horizon: int = Field(
        ge=1,
        le=365
    )

    forecast_origin_date: date
    target_date: date

    predicted_price: float = Field(gt=0)
    actual_price: float | None = None

    model_name: str
    model_version: str | None = None


class ForecastCreate(ForecastBase):
    pass


class ForecastResponse(ForecastBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ForecastRequest(BaseModel):
    state: str
    district: str
    market: str
    commodity: str

    forecast_horizon: int = Field(
        default=7,
        description="Forecast horizon in days: 7, 15 or 30"
    )
