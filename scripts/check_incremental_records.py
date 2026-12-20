from pathlib import Path
import pandas as pd

FILE_PATH = Path(
    "data/raw/huggingface/data/mandi_daily_by_year/mandi_daily_2026.parquet"
)

TARGET_STATES = [
    "Andhra Pradesh",
    "Telangana",
    "Karnataka",
    "Tamil Nadu",
]

TARGET_COMMODITIES = [
    "Tomato",
    "Onion",
    "Potato",
    "Paddy (Common)",
    "Paddy (Basmati)",
    "Paddy (Dhan)(Common)",
    "Paddy (Dhan)(Basmati)",
    "Groundnut",
    "Groundnut (Split)",
    "Groundnut pods (raw)",
]

def main():
    print("\nChecking incremental records for 21 April 2026...")

    if not FILE_PATH.exists():
        print(f"Dataset not found: {FILE_PATH}")
        return

    df = pd.read_parquet(FILE_PATH)

    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"], errors="coerce"
    )

    filtered = df[
        df["State"].isin(TARGET_STATES)
        & df["Commodity"].isin(TARGET_COMMODITIES)
    ].copy()

    print(f"\nTotal matching 2026 records: {len(filtered):,}")

    latest = filtered["Arrival_Date"].max()
    print(f"Latest date in selected records: {latest.date()}")

    target_date = pd.Timestamp("2026-04-21")

    new_records = filtered[
        filtered["Arrival_Date"] == target_date
    ]

    print("\nRecords dated 21 April 2026:")
    print(f"Total: {len(new_records):,}")

    if new_records.empty:
        print("No matching records found for 21 April.")
        return

    print("\nState-wise records:")
    print(new_records.groupby("State").size().to_string())

    print("\nCommodity-wise records:")
    print(new_records.groupby("Commodity").size().to_string())

    print("\nSample records:")
    print(
        new_records[
            [
                "State",
                "District",
                "Market",
                "Commodity",
                "Arrival_Date",
                "Modal_Price",
            ]
        ].head(10).to_string(index=False)
    )

if __name__ == "__main__":
    main()