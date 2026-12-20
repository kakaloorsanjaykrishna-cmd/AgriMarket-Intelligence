
from pathlib import Path
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# =====================================================
# AGRIMARKET INTELLIGENCE
# SOUTH INDIA AGRICULTURAL DATA EXTRACTION
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = BASE_DIR / "data" / "raw" / "huggingface"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "market_prices"

BATCH_SIZE = 250_000

TARGET_STATES = {
    "ANDHRA PRADESH",
    "TELANGANA",
    "KARNATAKA",
    "TAMIL NADU"
}

COMMODITY_MAPPING = {
    "Tomato": "Tomato",
    "Onion": "Onion",
    "Potato": "Potato",

    "Paddy (Common)": "Paddy",
    "Paddy (Basmati)": "Paddy",
    "Paddy (Dhan)(Common)": "Paddy",
    "Paddy (Dhan)(Basmati)": "Paddy",

    "Groundnut": "Groundnut",
    "Groundnut (Split)": "Groundnut",
    "Groundnut pods (raw)": "Groundnut"
}

COMMODITY_LOOKUP = {
    key.upper(): value
    for key, value in COMMODITY_MAPPING.items()
}

PRICE_COLUMNS = [
    "Min_Price",
    "Max_Price",
    "Modal_Price"
]

REQUIRED_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity",
    "Arrival_Date",
    *PRICE_COLUMNS
]


def normalize_commodity(value):
    """Standardize source commodity names."""

    if pd.isna(value):
        return None

    return COMMODITY_LOOKUP.get(
        str(value).strip().upper()
    )


def extract_batch(batch):
    """Filter and transform a single Arrow batch."""

    df = batch.to_pandas()

    # Validate source schema
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing source columns: {missing_columns}"
        )

    # Filter South Indian states
    state_values = (
        df["State"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df = df.loc[
        state_values.isin(TARGET_STATES)
    ].copy()

    if df.empty:
        return None

    # Preserve original commodity names
    df["Source_Commodity"] = df["Commodity"]

    # Standardize commodity groups
    df["Commodity_Group"] = (
        df["Commodity"]
        .map(normalize_commodity)
    )

    df = df.dropna(
        subset=["Commodity_Group"]
    ).copy()

    if df.empty:
        return None

    # Standardize state names
    df["State"] = (
        df["State"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    # Convert arrival dates
    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["Arrival_Date"]
    ).copy()

    # Convert prices to numeric values
    for column in PRICE_COLUMNS:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Modal price is required for the initial
    # forecasting dataset.
    df = df[
        df["Modal_Price"].notna()
        & (df["Modal_Price"] > 0)
    ].copy()

    # Validate optional minimum and maximum prices.
    # Missing values are preserved.
    valid_min = (
        df["Min_Price"].isna()
        | (df["Min_Price"] > 0)
    )

    valid_max = (
        df["Max_Price"].isna()
        | (df["Max_Price"] > 0)
    )

    valid_range = (
        df["Min_Price"].isna()
        | df["Max_Price"].isna()
        | (df["Min_Price"] <= df["Max_Price"])
    )

    df = df[
        valid_min & valid_max & valid_range
    ].copy()

    # Retain records with missing min/max prices.
    # If both exist, modal price should be within range.
    valid_modal = (
        df["Min_Price"].isna()
        | df["Max_Price"].isna()
        | (
            (df["Modal_Price"] >= df["Min_Price"])
            & (df["Modal_Price"] <= df["Max_Price"])
        )
    )

    df = df[valid_modal].copy()

    # Preserve source columns and add standardized fields
    return df


def process_file(file_path):
    """Process one yearly Parquet file."""

    print(f"\nProcessing: {file_path.name}")

    parquet_file = pq.ParquetFile(file_path)

    year = file_path.stem[-4:]

    output_path = (
        OUTPUT_DIR /
        f"south_india_prices_{year}.parquet"
    )

    writer = None
    total_records = 0

    state_counts = {}
    commodity_counts = {}

    try:
        for batch in parquet_file.iter_batches(
            batch_size=BATCH_SIZE
        ):

            cleaned = extract_batch(batch)

            if cleaned is None or cleaned.empty:
                continue

            # Collect summary statistics
            for state, count in (
                cleaned["State"].value_counts().items()
            ):
                state_counts[state] = (
                    state_counts.get(state, 0) + int(count)
                )

            for commodity, count in (
                cleaned["Commodity_Group"].value_counts().items()
            ):
                commodity_counts[commodity] = (
                    commodity_counts.get(commodity, 0)
                    + int(count)
                )

            table = pa.Table.from_pandas(
                cleaned,
                preserve_index=False
            )

            if writer is None:
                writer = pq.ParquetWriter(
                    output_path,
                    table.schema,
                    compression="snappy"
                )

            writer.write_table(table)

            total_records += len(cleaned)

            print(
                f"  Processed batch: "
                f"{total_records:,} matching records"
            )

    finally:
        if writer is not None:
            writer.close()

    if writer is None:
        print("No matching records for this year.")
        return 0, state_counts, commodity_counts

    print(f"Extracted records: {total_records:,}")
    print(f"Saved file: {output_path.name}")

    return total_records, state_counts, commodity_counts


def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("SOUTH INDIA DATA EXTRACTION")
    print("=" * 65)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    files = sorted(
        RAW_DIR.rglob("*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            f"No Parquet files found in {RAW_DIR}"
        )

    print(f"\nSource files found: {len(files)}")
    print(f"Batch size: {BATCH_SIZE:,}")

    grand_total = 0
    successful_files = 0

    total_states = {}
    total_commodities = {}

    for index, file_path in enumerate(files, start=1):

        print(
            f"\n[{index}/{len(files)}] "
            f"Starting extraction"
        )

        count, states, commodities = process_file(
            file_path
        )

        grand_total += count
        successful_files += 1

        for state, value in states.items():
            total_states[state] = (
                total_states.get(state, 0) + value
            )

        for commodity, value in commodities.items():
            total_commodities[commodity] = (
                total_commodities.get(commodity, 0)
                + value
            )

    # Final summary
    print("\n" + "=" * 65)
    print("EXTRACTION COMPLETED")
    print("=" * 65)

    print(f"Files processed: {successful_files}/{len(files)}")
    print(f"Total extracted records: {grand_total:,}")

    print("\nSTATE-WISE RECORDS")

    for state, count in sorted(total_states.items()):
        print(f"{state}: {count:,}")

    print("\nCOMMODITY-WISE RECORDS")

    for commodity, count in sorted(total_commodities.items()):
        print(f"{commodity}: {count:,}")

    print(f"\nOutput directory: {OUTPUT_DIR}")
    print("\nAgriMarket extraction finished successfully!")


if __name__ == "__main__":
    main()
