
import pandas as pd
import numpy as np
from pathlib import Path

input_file = Path(
    "data/processed/anomaly_reports/anomaly_investigation_report.parquet"
)

df = pd.read_parquet(input_file)

# Classify candidates by historical ratio
conditions = [
    df["Historical_Ratio"].isna(),
    df["Historical_Ratio"] < 5,
    df["Historical_Ratio"] < 10,
    df["Historical_Ratio"] >= 10
]

labels = [
    "Insufficient_History",
    "Lower_Concern",
    "Review_Required",
    "High_Concern"
]

df["Treatment_Category"] = np.select(
    conditions,
    labels,
    default="Insufficient_History"
)

# Assign treatment recommendations, without changing prices
treatment = {
    "Insufficient_History": "Manual_Review",
    "Lower_Concern": "Retain_Flag",
    "Review_Required": "Manual_Review",
    "High_Concern": "Quarantine_Pending_Verification"
}

df["Recommended_Treatment"] = (
    df["Treatment_Category"].map(treatment)
)

print("\nANOMALY TREATMENT SUMMARY")
print("=" * 70)

print(
    df["Treatment_Category"]
    .value_counts()
    .to_string()
)

print("\nRECOMMENDED TREATMENT:")

print(
    df["Recommended_Treatment"]
    .value_counts()
    .to_string()
)

print("\nBY COMMODITY:")

print(
    df.groupby(
        ["Commodity_Group", "Treatment_Category"]
    ).size().to_string()
)

output_dir = Path("data/processed/anomaly_reports")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_parquet(
    output_dir / "anomaly_treatment_report.parquet",
    index=False
)

df.to_csv(
    output_dir / "anomaly_treatment_report.csv",
    index=False
)

print("\nTreatment report saved successfully.")
print("Original cleaned dataset remains unchanged.")
