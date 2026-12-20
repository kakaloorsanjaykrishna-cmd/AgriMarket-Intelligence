
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "experiments"
    / "price_change"
    / "paddy_7_day"
)

train = pd.read_parquet(DATA_DIR / "train.parquet")
test = pd.read_parquet(DATA_DIR / "test.parquet")

TARGET = "Target_Change"

excluded = {
    TARGET,
    "Target",
    "Arrival_Date",
    "Target_Date",
    "Target_Date_7_Day",
    "Target_Date_15_Day",
    "Target_Date_30_Day",
    "Forecast_Origin_Date",
    "Is_Potential_Outlier",
}

features = [
    col for col in train.columns
    if col not in excluded
]

print("=" * 80)
print("PADDY PRICE CHANGE FEATURE AUDIT")
print("=" * 80)

print("\nFEATURE DEFINITIONS TO INVESTIGATE")

for col in features:
    print(f"- {col}")

print("\nTARGET CORRELATION")

numeric = train[
    features + [TARGET]
].select_dtypes(include="number")

correlations = (
    numeric.corr()[TARGET]
    .drop(TARGET)
    .sort_values(key=abs, ascending=False)
)

print(correlations.head(20).to_string())

print("\nFEATURE AVAILABILITY")

for col in features:

    train_missing = train[col].isna().mean() * 100
    test_missing = test[col].isna().mean() * 100

    print(
        f"{col:35} "
        f"Train missing: {train_missing:7.2f}% "
        f"Test missing: {test_missing:7.2f}%"
    )

print("\nTARGET DISTRIBUTION")

print(
    train[TARGET].describe(
        percentiles=[0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]
    )
)

print("\nTEST TARGET DISTRIBUTION")

print(
    test[TARGET].describe(
        percentiles=[0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]
    )
)

print("\nAUDIT COMPLETED")
