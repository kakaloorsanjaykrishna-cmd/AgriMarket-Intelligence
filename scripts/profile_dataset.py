
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/raw/huggingface")

TARGET_STATES = [
    "ANDHRA PRADESH",
    "TELANGANA",
    "KARNATAKA",
    "TAMIL NADU"
]

KEYWORDS = [
    "TOMATO",
    "ONION",
    "POTATO",
    "PADDY",
    "RICE",
    "GROUNDNUT",
    "PEANUT"
]


def main():

    files = sorted(DATA_DIR.rglob("*.parquet"))

    if not files:
        print("No Parquet files found!")
        return

    total_records = 0
    state_counts = {}
    commodity_counts = {}
    missing_counts = {}
    all_commodities = set()
    all_states = set()

    earliest_date = None
    latest_date = None

    print(f"Total files: {len(files)}")

    for file in files:

        print(f"\nProcessing: {file.name}")

        df = pd.read_parquet(file)

        total_records += len(df)

        # State statistics
        for state, count in df["State"].value_counts().items():
            state_counts[state] = (
                state_counts.get(state, 0) + int(count)
            )

        # Commodity statistics
        for commodity, count in df["Commodity"].value_counts().items():
            commodity_counts[commodity] = (
                commodity_counts.get(commodity, 0) + int(count)
            )

        all_states.update(df["State"].dropna().unique())
        all_commodities.update(
            df["Commodity"].dropna().unique()
        )

        # Missing values
        for column, count in df.isnull().sum().items():
            missing_counts[column] = (
                missing_counts.get(column, 0) + int(count)
            )

        # Date range
        dates = pd.to_datetime(
            df["Arrival_Date"],
            errors="coerce"
        )

        file_min = dates.min()
        file_max = dates.max()

        if pd.notna(file_min):
            earliest_date = (
                file_min if earliest_date is None
                else min(earliest_date, file_min)
            )

        if pd.notna(file_max):
            latest_date = (
                file_max if latest_date is None
                else max(latest_date, file_max)
            )

    print("\n" + "=" * 55)
    print("AGRIMARKET - COMPLETE DATASET PROFILE")
    print("=" * 55)

    print("\nTotal records:", f"{total_records:,}")
    print("Total Parquet files:", len(files))

    print("\nDate range:")
    print("Start:", earliest_date)
    print("End:", latest_date)

    print("\nSTATE DISTRIBUTION")

    for state, count in sorted(
        state_counts.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        if state.upper() in TARGET_STATES:
            print(f"{state}: {count:,}")

    print("\nTOTAL UNIQUE STATES:", len(all_states))

    print("\nCOMMODITY MATCHES")

    for keyword in KEYWORDS:

        matches = [
            c for c in all_commodities
            if keyword in str(c).upper()
        ]

        print(f"\n{keyword}:")

        for commodity in sorted(matches):
            print(" -", commodity)

    print("\nTOTAL UNIQUE COMMODITIES:", len(all_commodities))

    print("\nMISSING VALUES")

    for column, count in missing_counts.items():
        print(f"{column}: {count:,}")

    print("\nPROFILE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
