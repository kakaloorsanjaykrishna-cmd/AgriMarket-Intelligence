
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Float,
    Index
)

from app.database.base import Base


class MarketPrice(Base):
    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, index=True)

    state = Column(String(100), nullable=False, index=True)
    district = Column(String(150), nullable=False, index=True)
    market = Column(String(200), nullable=False, index=True)

    commodity = Column(String(100), nullable=False, index=True)
    commodity_group = Column(String(100), nullable=True, index=True)

    variety = Column(String(150), nullable=True)
    grade = Column(String(100), nullable=True)

    arrival_date = Column(Date, nullable=False, index=True)

    min_price = Column(Float, nullable=True)
    max_price = Column(Float, nullable=True)
    modal_price = Column(Float, nullable=False)

    commodity_code = Column(String(50), nullable=True)

    __table_args__ = (
        Index(
            "idx_market_price_lookup",
            "state",
            "commodity_group",
            "arrival_date"
        ),
        Index(
            "idx_market_location",
            "state",
            "district",
            "market"
        ),
    )
