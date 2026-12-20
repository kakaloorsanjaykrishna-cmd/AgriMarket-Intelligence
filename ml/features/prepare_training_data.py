
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "features"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "training"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

DATE_COLUMN = "Arrival_Date"
TARGET_COLUMN = "Modal_Price"

HORIZONS = [7, 15, 30]

# First available observation within this many
# days after the forecast target date.
MAX_DELAY_DAYS = 3

TRAIN_RATIO = 0.80


# ==================================================
# 1. LOAD FEATURE DATA
# ==================================================

def load_features():

    files = sorted(
        INPUT_DIR.glob("market_price_features_*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            "Feature files not found. "
            "Run build_features.py first."
        )

    print(f"Feature files found: {len(files)}")

    frames = []

    for file in files:

        df = pd.read_parquet(file)

        print(
            f"Loaded {file.name}: {len(df):,} records"
        )

        frames.append(df)

    df = pd.concat(
        frames,
        ignore_index=True
    )

    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN]
    )

    df = df.sort_values(
        SERIES_KEYS + [DATE_COLUMN]
    ).reset_index(drop=True)

    print(f"\nTotal feature records: {len(df):,}")

    return df


# ==================================================
# 2. CREATE FUTURE PRICE TARGETS
# ==================================================

def create_future_targets(df):

    print("\nCreating future forecasting targets...")

    for horizon in HORIZONS:

        target_name = f"Target_{horizon}_Day"
        date_name = f"Target_Date_{horizon}_Day"

        df[target_name] = np.nan

        df[date_name] = pd.NaT

    grouped = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    ).indices

    dates = df[DATE_COLUMN].to_numpy(
        dtype="datetime64[ns]"
    )

    prices = df[TARGET_COLUMN].to_numpy(
        dtype="float64"
    )

    for group_number, positions in enumerate(
        grouped.values(), start=1
    ):

        positions = np.asarray(positions)

        group_dates = dates[positions]
        group_prices = prices[positions]

        for horizon in HORIZONS:

            desired_dates = (
                group_dates
                + np.timedelta64(horizon, "D")
            )

            future_indices = np.searchsorted(
                group_dates,
                desired_dates,
                side="left"
            )

            valid = future_indices < len(group_dates)

            safe_indices = np.minimum(
                future_indices,
                len(group_dates) - 1
            )

            actual_dates = group_dates[safe_indices]

            max_allowed_dates = (
                desired_dates
                + np.timedelta64(MAX_DELAY_DAYS, "D")
            )

            valid &= actual_dates <= max_allowed_dates

            # Avoid matching the current observation
            valid &= actual_dates > group_dates

            target_values = np.full(
                len(positions),
                np.nan
            )

            target_dates = np.full(
                len(positions),
                np.datetime64("NaT"),
                dtype="datetime64[ns]"
            )

            target_values[valid] = (
                group_prices[safe_indices[valid]]
            )

            target_dates[valid] = (
                actual_dates[valid]
            )

            df.loc[
                positions,
                f"Target_{horizon}_Day"
            ] = target_values

            df.loc[
                positions,
                f"Target_Date_{horizon}_Day"
            ] = target_dates

        if group_number % 500 == 0:
            print(
                f"Processed {group_number:,} market series"
            )

    print("Future targets generated.")

    return df


# ==================================================
# 3. SELECT MODEL FEATURES
# ==================================================

def select_model_features(df):

    excluded_columns = [
        DATE_COLUMN,
        "Target_7_Day",
        "Target_15_Day",
        "Target_30_Day",
        "Target_Date_7_Day",
        "Target_Date_15_Day",
        "Target_Date_30_Day",
    ]

    # Keep the current Modal_Price as an input feature.
    # It is known at the forecast origin.

    feature_columns = [
        column
        for column in df.columns
        if column not in excluded_columns
    ]

    return feature_columns


# ==================================================
# 4. CHRONOLOGICAL TRAIN / TEST SPLIT
# ==================================================

def split_dataset(df, feature_columns, horizon):

    target_column = f"Target_{horizon}_Day"
    target_date_column = f"Target_Date_{horizon}_Day"

    working_df = df[
        feature_columns
        + [
            DATE_COLUMN,
            target_column,
            target_date_column,
        ]
    ].copy()

    working_df = working_df.dropna(
        subset=[
            target_column,
            target_date_column,
        ]
    )

    if working_df.empty:
        raise ValueError(
            f"No usable records for {horizon}-day target."
        )

    unique_dates = np.sort(
        working_df[DATE_COLUMN].unique()
    )

    if len(unique_dates) < 2:
        raise ValueError(
            "Not enough unique dates for chronological split."
        )

    split_index = int(
        len(unique_dates) * TRAIN_RATIO
    )

    split_index = min(
        max(split_index, 1),
        len(unique_dates) - 1
    )

    split_date = unique_dates[split_index]

    # Training: both feature date and target date
    # must occur before the split date.
    train_df = working_df[
        (working_df[DATE_COLUMN] < split_date)
        & (working_df[target_date_column] < split_date)
    ].copy()

    # Testing: forecast origin begins on or after
    # the split date.
    test_df = working_df[
        working_df[DATE_COLUMN] >= split_date
    ].copy()

    if train_df.empty or test_df.empty:
        raise ValueError(
            f"Empty train/test split for {horizon}-day target."
        )

    # Rename target to a consistent name.
    train_df = train_df.rename(
        columns={target_column: "Target"}
    )

    test_df = test_df.rename(
        columns={target_column: "Target"}
    )

    return train_df, test_df, split_date


# ==================================================
# 5. SAVE DATASETS
# ==================================================

def save_datasets(df, feature_columns):

    report = {
        "forecast_horizons": {},
        "feature_count": len(feature_columns),
        "feature_columns": feature_columns,
        "max_target_delay_days": MAX_DELAY_DAYS,
        "training_ratio": TRAIN_RATIO,
    }

    for horizon in HORIZONS:

        print(
            f"\nPreparing {horizon}-day forecasting dataset..."
        )

        train_df, test_df, split_date = split_dataset(
            df,
            feature_columns,
            horizon
        )

        horizon_dir = (
            OUTPUT_DIR / f"{horizon}_day"
        )

        horizon_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        train_path = (
            horizon_dir / "train.parquet"
        )

        test_path = (
            horizon_dir / "test.parquet"
        )

        train_df.to_parquet(
            train_path,
            index=False
        )

        test_df.to_parquet(
            test_path,
            index=False
        )

        report["forecast_horizons"][str(horizon)] = {
            "training_records": len(train_df),
            "testing_records": len(test_df),
            "split_date": str(pd.Timestamp(split_date)),
            "training_start": str(train_df[DATE_COLUMN].min()),
            "training_end": str(train_df[DATE_COLUMN].max()),
            "testing_start": str(test_df[DATE_COLUMN].min()),
            "testing_end": str(test_df[DATE_COLUMN].max()),
            "training_file": str(train_path),
            "testing_file": str(test_path),
        }

        print(f"Training records: {len(train_df):,}")
        print(f"Testing records: {len(test_df):,}")
        print(f"Split date: {pd.Timestamp(split_date)}")

    report_path = (
        OUTPUT_DIR / "training_dataset_report.json"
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

    print(f"\nReport saved: {report_path}")


# ==================================================
# 6. MAIN
# ==================================================

def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("SUPERVISED DATASET PREPARATION")
    print("=" * 65)

    df = load_features()

    df = create_future_targets(df)

    feature_columns = select_model_features(df)

    save_datasets(
        df,
        feature_columns
    )

    print("\n" + "=" * 65)
    print("TRAINING DATASET PREPARATION COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
