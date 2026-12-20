
import sys
import argparse
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, inspect, text

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
DATA_DIR = PROJECT_ROOT / "data" / "processed" / "cleaned"

sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.models import MarketPrice

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BATCH_SIZE = 5000

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)

# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def clean_value(value):
    """Convert Pandas missing values into Python None."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def get_commodity_group(commodity):
    """Normalize commodity names into five groups."""

    if commodity is None:
        return None

    name = str(commodity).strip().lower()

    if "tomato" in name:
        return "Tomato"

    if "onion" in name:
        return "Onion"

    if "potato" in name and "sweet" not in name:
        return "Potato"

    if "paddy" in name:
        return "Paddy"

    if "groundnut" in name:
        return "Groundnut"

    return str(commodity).strip()


def prepare_records(dataframe):
    """Convert a DataFrame batch into database records."""

    records = []

    for row in dataframe.to_dict(orient="records"):

        commodity = clean_value(row.get("Commodity"))

        arrival_date = pd.to_datetime(
            row.get("Arrival_Date"),
            errors="coerce"
        )

        if pd.isna(arrival_date):
            raise ValueError("Invalid Arrival_Date found during import.")

        record = {
            "state": clean_value(row.get("State")),
            "district": clean_value(row.get("District")),
            "market": clean_value(row.get("Market")),
            "commodity": commodity,
            "commodity_group": clean_value(
                row.get("Commodity_Group")
            ) or get_commodity_group(commodity),
            "variety": clean_value(row.get("Variety")),
            "grade": clean_value(row.get("Grade")),
            "arrival_date": arrival_date.date(),
            "min_price": clean_value(row.get("Min_Price")),
            "max_price": clean_value(row.get("Max_Price")),
            "modal_price": clean_value(row.get("Modal_Price")),
            "commodity_code": clean_value(row.get("Commodity_Code")),
        }

        records.append(record)

    return records


# --------------------------------------------------
# IMPORT PIPELINE
# --------------------------------------------------

def import_market_prices(truncate=False):

    files = sorted(DATA_DIR.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {DATA_DIR}"
        )

    table = MarketPrice.__table__

    existing_columns = {
        column["name"]
        for column in inspect(engine).get_columns(table.name)
    }

    required_columns = {
        "state",
        "district",
        "market",
        "commodity",
        "commodity_group",
        "variety",
        "grade",
        "arrival_date",
        "min_price",
        "max_price",
        "modal_price",
        "commodity_code",
    }

    missing_columns = required_columns - existing_columns

    if missing_columns:
        raise RuntimeError(
            f"Database table is missing columns: {missing_columns}"
        )

    with engine.connect() as connection:
        existing_count = connection.execute(
            text("SELECT COUNT(*) FROM market_prices")
        ).scalar_one()

    if existing_count > 0 and not truncate:
        raise RuntimeError(
            f"market_prices already contains {existing_count:,} rows. "
            "Use --truncate only if you intentionally want to replace "
            "the existing imported data."
        )

    if truncate:
        print("Clearing existing market_prices records...")

        with engine.begin() as connection:
            connection.execute(
                text("TRUNCATE TABLE market_prices RESTART IDENTITY")
            )

    total_imported = 0

    print("\nAGRI MARKET INTELLIGENCE")
    print("Starting Parquet to PostgreSQL import")
    print(f"Files found: {len(files)}")
    print(f"Batch size: {BATCH_SIZE:,}\n")

    for file_index, file_path in enumerate(files, start=1):

        print(
            f"[{file_index}/{len(files)}] "
            f"Processing {file_path.name}"
        )

        dataframe = pd.read_parquet(file_path)

        file_rows = len(dataframe)
        file_imported = 0

        for start in range(0, file_rows, BATCH_SIZE):

            batch = dataframe.iloc[
                start:start + BATCH_SIZE
            ]

            records = prepare_records(batch)

            # Each batch is committed atomically.
            with engine.begin() as connection:
                connection.execute(
                    table.insert(),
                    records
                )

            batch_count = len(records)
            file_imported += batch_count
            total_imported += batch_count

            print(
                f"    Imported: {file_imported:,}/{file_rows:,}",
                end="\r"
            )

        print(
            f"    Completed: {file_imported:,} records"
        )

        del dataframe

    print("\n" + "=" * 55)
    print("IMPORT COMPLETED")
    print("=" * 55)

    with engine.connect() as connection:
        database_count = connection.execute(
            text("SELECT COUNT(*) FROM market_prices")
        ).scalar_one()

    print(f"Total records imported: {total_imported:,}")
    print(f"Total database records: {database_count:,}")

    if database_count != total_imported:
        raise RuntimeError(
            "Import verification failed: database count "
            "does not match imported count."
        )

    print("\nSUCCESS: Database row count verified!")


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Import cleaned agricultural market prices."
    )

    parser.add_argument(
        "--truncate",
        action="store_true",
        help="Clear existing market_prices records before importing."
    )

    args = parser.parse_args()

    try:
        import_market_prices(truncate=args.truncate)

    except Exception as error:
        print(f"\nIMPORT FAILED: {error}")
        raise

    finally:
        engine.dispose()
