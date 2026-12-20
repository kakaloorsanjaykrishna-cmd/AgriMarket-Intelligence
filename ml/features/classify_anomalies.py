
import pandas as pd
import numpy as np
from pathlib import Path

input_file = Path(
    "data/processed/anomaly_reports/isolated_price_spikes.parquet"
)

df = pd.read_parquet(input_file)

# Compare price against both neighbouring observations
df["Neighbour_Max"] = df[
    ["Previous_Price", "Next_Price"]
].max(axis=1)

df["Neighbour_Min"] = df[
    ["Previous_Price", "Next_Price"]
].min(axis=1)

# Price scale comparison
df["Scale_Ratio"] = (
    df["Modal_Price"] /
    df["Neighbour_Median"].replace(0, np.nan)
)

# Classify anomalies
conditions = [
    df["Spike_Ratio"] >= 20,
    df["Spike_Ratio"] >= 5
]

labels = [
    "Extreme_Isolated_Spike",
    "Moderate_Isolated_Spike"
]

df["Anomaly_Type"] = np.select(
    conditions,
    labels,
    default="Other"
)

# Check internal price consistency
df["Price_Range_Valid"] = (
    (df["Min_Price"] <= df["Modal_Price"]) &
    (df["Modal_Price"] <= df["Max_Price"])
)

print("\nANOMALY CLASSIFICATION")
print("=" * 70)

print(df["Anomaly_Type"].value_counts())

print("\nPRICE CONSISTENCY")
print(df["Price_Range_Valid"].value_counts())

print("\nANOMALIES BY COMMODITY AND TYPE")

print(
    df.groupby(
        ["Commodity_Group", "Anomaly_Type"]
    ).size().to_string()
)

print("\nTOP 20 EXTREME ANOMALIES")

columns = [
    "State", "District", "Market",
    "Commodity_Group", "Arrival_Date",
    "Modal_Price", "Previous_Price",
    "Next_Price", "Spike_Ratio",
    "Anomaly_Type", "Price_Range_Valid"
]

print(
    df.nlargest(20, "Spike_Ratio")[columns]
    .to_string(index=False)
)

output_dir = Path("data/processed/anomaly_reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_parquet(
    output_dir / "classified_anomalies.parquet",
    index=False
)

print("\nClassification saved successfully.")
