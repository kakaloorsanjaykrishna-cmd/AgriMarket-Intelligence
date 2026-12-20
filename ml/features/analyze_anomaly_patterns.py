
import pandas as pd
import numpy as np
from pathlib import Path

input_file = Path(
    "data/processed/anomaly_reports/daily_isolated_spikes.parquet"
)

daily = pd.read_parquet(input_file)

data_dir = Path("data/processed/cleaned")

df = pd.concat(
    [pd.read_parquet(file) for file in data_dir.glob("*.parquet")],
    ignore_index=True
)

df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"])
daily["Arrival_Date"] = pd.to_datetime(daily["Arrival_Date"])

keys = [
    "State", "District", "Market", "Commodity_Group"
]

# Historical market price distribution
history = (
    df.groupby(keys + ["Arrival_Date"], as_index=False)
    .agg(Daily_Price=("Modal_Price", "median"))
)

results = []

for _, row in daily.iterrows():

    market_history = history[
        (history["State"] == row["State"]) &
        (history["District"] == row["District"]) &
        (history["Market"] == row["Market"]) &
        (history["Commodity_Group"] == row["Commodity_Group"]) &
        (history["Arrival_Date"] != row["Arrival_Date"])
    ]

    historical_prices = market_history["Daily_Price"]

    if len(historical_prices) == 0:
        historical_median = np.nan
        historical_max = np.nan
        historical_count = 0
    else:
        historical_median = historical_prices.median()
        historical_max = historical_prices.max()
        historical_count = len(historical_prices)

    results.append({
        **row.to_dict(),
        "Historical_Median": historical_median,
        "Historical_Max": historical_max,
        "Historical_Records": historical_count,
        "Historical_Ratio": (
            row["Daily_Median_Price"] / historical_median
            if pd.notna(historical_median) and historical_median > 0
            else np.nan
        )
    })

report = pd.DataFrame(results)

print("\nANOMALY INVESTIGATION SUMMARY")
print("=" * 80)

print("Total candidates:", len(report))

print("\nHISTORICAL DATA AVAILABILITY:")
print(
    report["Historical_Records"]
    .describe()
    .round(2)
)

print("\nHISTORICAL PRICE COMPARISON:")
print(
    report[
        [
            "Commodity_Group",
            "Daily_Median_Price",
            "Historical_Median",
            "Historical_Max",
            "Historical_Ratio"
        ]
    ]
    .sort_values("Historical_Ratio", ascending=False)
    .head(30)
    .to_string(index=False)
)

print("\nCANDIDATES BY HISTORICAL RATIO:")

print(
    pd.cut(
        report["Historical_Ratio"],
        bins=[0, 2, 5, 10, 20, np.inf],
        labels=[
            "Below 2x",
            "2x to 5x",
            "5x to 10x",
            "10x to 20x",
            "Above 20x"
        ]
    ).value_counts().sort_index()
)

output_dir = Path("data/processed/anomaly_reports")
output_dir.mkdir(parents=True, exist_ok=True)

report.to_parquet(
    output_dir / "anomaly_investigation_report.parquet",
    index=False
)

report.to_csv(
    output_dir / "anomaly_investigation_report.csv",
    index=False
)

print("\nInvestigation reports saved successfully.")
