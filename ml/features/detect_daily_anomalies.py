
import pandas as pd
import numpy as np
from pathlib import Path

data_dir = Path("data/processed/cleaned")

files = list(data_dir.glob("*.parquet"))

df = pd.concat(
    [pd.read_parquet(file) for file in files],
    ignore_index=True
)

df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"])

group_cols = [
    "State",
    "District",
    "Market",
    "Commodity_Group"
]

# Aggregate multiple observations into one market-day record.
daily = (
    df.groupby(
        group_cols + ["Arrival_Date"],
        as_index=False
    )
    .agg(
        Daily_Median_Price=("Modal_Price", "median"),
        Daily_Min_Price=("Min_Price", "min"),
        Daily_Max_Price=("Max_Price", "max"),
        Observation_Count=("Modal_Price", "size")
    )
)

daily = daily.sort_values(
    group_cols + ["Arrival_Date"]
).copy()

# Previous and next actual observation dates
daily["Previous_Price"] = (
    daily.groupby(group_cols)["Daily_Median_Price"].shift(1)
)

daily["Next_Price"] = (
    daily.groupby(group_cols)["Daily_Median_Price"].shift(-1)
)

daily["Previous_Date"] = (
    daily.groupby(group_cols)["Arrival_Date"].shift(1)
)

daily["Next_Date"] = (
    daily.groupby(group_cols)["Arrival_Date"].shift(-1)
)

# Exclude observations with gaps greater than 7 days
previous_gap = (
    daily["Arrival_Date"] - daily["Previous_Date"]
).dt.days

next_gap = (
    daily["Next_Date"] - daily["Arrival_Date"]
).dt.days

daily["Neighbour_Median"] = daily[
    ["Previous_Price", "Next_Price"]
].median(axis=1)

daily["Spike_Ratio"] = (
    daily["Daily_Median_Price"] /
    daily["Neighbour_Median"].replace(0, np.nan)
)

daily["Is_Isolated_Spike"] = (
    (daily["Spike_Ratio"] >= 5) &
    (previous_gap <= 7) &
    (next_gap <= 7) &
    daily["Previous_Price"].notna() &
    daily["Next_Price"].notna() &
    (daily["Previous_Price"] < daily["Daily_Median_Price"] / 5) &
    (daily["Next_Price"] < daily["Daily_Median_Price"] / 5)
)

spikes = daily[daily["Is_Isolated_Spike"]].copy()

print("ORIGINAL RECORDS:", len(df))
print("UNIQUE MARKET-DAY RECORDS:", len(daily))
print("DAILY ISOLATED SPIKES:", len(spikes))

print("\nSPIKES BY COMMODITY:")
print(
    spikes.groupby("Commodity_Group")
    .size()
    .sort_values(ascending=False)
)

print("\nTOP 30 DAILY SPIKES:")

columns = [
    "State", "District", "Market",
    "Commodity_Group", "Arrival_Date",
    "Daily_Median_Price",
    "Previous_Price", "Next_Price",
    "Spike_Ratio", "Observation_Count"
]

print(
    spikes.nlargest(30, "Spike_Ratio")[columns]
    .to_string(index=False)
)

output_dir = Path("data/processed/anomaly_reports")
output_dir.mkdir(parents=True, exist_ok=True)

spikes.to_parquet(
    output_dir / "daily_isolated_spikes.parquet",
    index=False
)

print("\nDaily anomaly report saved successfully.")
