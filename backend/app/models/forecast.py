
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Float,
    DateTime,
    Index,
    func
)

from app.database.base import Base


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)

    state = Column(String(100), nullable=False, index=True)
    district = Column(String(150), nullable=False)
    market = Column(String(200), nullable=False)

    commodity = Column(String(100), nullable=False)
    forecast_horizon = Column(Integer, nullable=False)

    forecast_origin_date = Column(Date, nullable=False)
    target_date = Column(Date, nullable=False)

    predicted_price = Column(Float, nullable=False)
    actual_price = Column(Float, nullable=True)

    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        Index(
            "idx_forecast_lookup",
            "state",
            "commodity",
            "forecast_horizon",
            "target_date"
        ),
    )
