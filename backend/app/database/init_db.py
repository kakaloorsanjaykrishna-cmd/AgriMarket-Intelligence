
from app.database.base import Base
from app.database.session import engine

# Import models here so SQLAlchemy registers them.
from app.models.market_price import MarketPrice


def init_db():
    """
    Create database tables that do not already exist.
    """
    Base.metadata.create_all(bind=engine)

    print("Database tables initialized successfully!")


if __name__ == "__main__":
    init_db()
