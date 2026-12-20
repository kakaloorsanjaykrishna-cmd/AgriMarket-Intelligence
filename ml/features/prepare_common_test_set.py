
import pandas as pd
from pathlib import Path

BASE = Path("data/processed/experiments/anomaly_treatment")

HORIZONS = [7, 15, 30]

KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
    "Arrival_Date"
]

for horizon in HORIZONS:

    print("\n" + "=" * 75)
    print(f"PREPARING COMMON TEST SET: {horizon} DAYS")
    print("=" * 75)

    # Experiment C defines the common evaluation population.
    c_path = (
        BASE / "C_exclude_93_review_high" /
        f"{horizon}_day" / "test.parquet"
    )

    common = pd.read_parquet(c_path)

    common["Arrival_Date"] = pd.to_datetime(
        common["Arrival_Date"]
    ).dt.normalize()

    common_keys = pd.MultiIndex.from_frame(
        common[KEYS]
    )

    for experiment in [
        "A_original",
        "B_exclude_36_high",
        "C_exclude_93_review_high"
    ]:

        source = (
            BASE / experiment /
            f"{horizon}_day" / "test.parquet"
        )

        data = pd.read_parquet(source)

        data["Arrival_Date"] = pd.to_datetime(
            data["Arrival_Date"]
        ).dt.normalize()

        keys = pd.MultiIndex.from_frame(data[KEYS])

        filtered = data.loc[
            keys.isin(common_keys)
        ].copy()

        output_dir = (
            BASE / experiment /
            f"{horizon}_day" /
            "evaluation"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        output_file = output_dir / "test_common.parquet"

        filtered.to_parquet(
            output_file,
            index=False
        )

        print(
            f"{experiment}: "
            f"{len(filtered):,} common test records"
        )

        if len(filtered) != len(common):
            raise ValueError(
                f"Common test mismatch for {experiment}, "
                f"{horizon} days"
            )

print("\nAll experiments now have identical evaluation sets.")
