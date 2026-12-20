
from pathlib import Path

import pandas as pd
import numpy as np


# ============================================================
# AGRIMARKET INTELLIGENCE
# PADDY 7-DAY PRICE CHANGE DATA PREPARATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "experiments"
    / "anomaly_treatment"
    / "A_original"
    / "7_day"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "experiments"
    / "price_change"
    / "paddy_7_day"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

COMMODITY = "Paddy"

TARGET_COLUMN = "Target"
CURRENT_PRICE_COLUMN = "Modal_Price"
NEW_TARGET_COLUMN = "Target_Change"


# ============================================================
# 1. PREPARE ONE DATASET
# ============================================================

def prepare_dataset(df, dataset_name):

    print(f"\nPreparing {dataset_name} dataset...")

    original_count = len(df)

    # Select Paddy records only.
    df = df[
        df["Commodity_Group"] == COMMODITY
    ].copy()

    print(
        f"Paddy records before validation: {len(df):,}"
    )

    # Convert price columns to numeric.
    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce"
    )

    df[CURRENT_PRICE_COLUMN] = pd.to_numeric(
        df[CURRENT_PRICE_COLUMN],
        errors="coerce"
    )

    # Remove invalid target/current prices.
    valid_mask = (
        np.isfinite(df[TARGET_COLUMN])
        & np.isfinite(df[CURRENT_PRICE_COLUMN])
        & (df[CURRENT_PRICE_COLUMN] >= 0)
        & (df[TARGET_COLUMN] >= 0)
    )

    df = df.loc[valid_mask].copy()

    # Create price-change target.
    df[NEW_TARGET_COLUMN] = (
        df[TARGET_COLUMN]
        - df[CURRENT_PRICE_COLUMN]
    )

    # Ensure target is finite.
    df = df[
        np.isfinite(df[NEW_TARGET_COLUMN])
    ].copy()

    if df.empty:
        raise ValueError(
            f"No valid Paddy records in {dataset_name}."
        )

    print(
        f"Original records: {original_count:,}"
    )

    print(
        f"Valid Paddy records: {len(df):,}"
    )

    print(
        f"Removed records: "
        f"{original_count - len(df):,}"
    )

    print(
        f"Mean price change: "
        f"{df[NEW_TARGET_COLUMN].mean():.2f}"
    )

    print(
        f"Mean absolute price change: "
        f"{df[NEW_TARGET_COLUMN].abs().mean():.2f}"
    )

    print(
        f"Price change standard deviation: "
        f"{df[NEW_TARGET_COLUMN].std():.2f}"
    )

    print(
        f"Increase percentage: "
        f"{(df[NEW_TARGET_COLUMN] > 0).mean() * 100:.2f}%"
    )

    print(
        f"Decrease percentage: "
        f"{(df[NEW_TARGET_COLUMN] < 0).mean() * 100:.2f}%"
    )

    return df


# ============================================================
# 2. MAIN
# ============================================================

def main():

    print("=" * 75)
    print("AGRIMARKET INTELLIGENCE")
    print("PADDY 7-DAY PRICE CHANGE DATA PREPARATION")
    print("=" * 75)

    train_path = SOURCE_DIR / "train.parquet"

    test_path = (
        SOURCE_DIR
        / "evaluation"
        / "test_common.parquet"
    )

    if not train_path.exists():
        raise FileNotFoundError(train_path)

    if not test_path.exists():
        raise FileNotFoundError(test_path)

    train_df = pd.read_parquet(train_path)

    test_df = pd.read_parquet(test_path)

    train_prepared = prepare_dataset(
        train_df,
        "TRAIN"
    )

    test_prepared = prepare_dataset(
        test_df,
        "TEST"
    )

    # Verify only Paddy records remain.
    assert (
        train_prepared["Commodity_Group"]
        .eq(COMMODITY)
        .all()
    )

    assert (
        test_prepared["Commodity_Group"]
        .eq(COMMODITY)
        .all()
    )

    # Save datasets.
    train_output = (
        OUTPUT_DIR / "train.parquet"
    )

    test_output = (
        OUTPUT_DIR / "test.parquet"
    )

    train_prepared.to_parquet(
        train_output,
        index=False
    )

    test_prepared.to_parquet(
        test_output,
        index=False
    )

    # Save preparation report.
    report = {

        "commodity": COMMODITY,

        "horizon_days": 7,

        "target_column": NEW_TARGET_COLUMN,

        "formula": "Target - Modal_Price",

        "training_records": len(train_prepared),

        "testing_records": len(test_prepared),

        "training_mean_absolute_change": float(
            train_prepared[NEW_TARGET_COLUMN].abs().mean()
        ),

        "testing_mean_absolute_change": float(
            test_prepared[NEW_TARGET_COLUMN].abs().mean()
        ),

        "training_mean_change": float(
            train_prepared[NEW_TARGET_COLUMN].mean()
        ),

        "testing_mean_change": float(
            test_prepared[NEW_TARGET_COLUMN].mean()
        ),

        "training_date_start": str(
            train_prepared["Arrival_Date"].min().date()
        ),

        "training_date_end": str(
            train_prepared["Arrival_Date"].max().date()
        ),

        "testing_date_start": str(
            test_prepared["Arrival_Date"].min().date()
        ),

        "testing_date_end": str(
            test_prepared["Arrival_Date"].max().date()
        ),

        "train_path": str(train_output),

        "test_path": str(test_output),
    }

    import json

    report_path = (
        OUTPUT_DIR / "preparation_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    print("\n" + "=" * 75)
    print("DATA PREPARATION COMPLETED")
    print("=" * 75)

    print(
        f"Training records: {len(train_prepared):,}"
    )

    print(
        f"Testing records: {len(test_prepared):,}"
    )

    print(f"\nSaved: {train_output}")
    print(f"Saved: {test_output}")
    print(f"Saved: {report_path}")


if __name__ == "__main__":
    main()
