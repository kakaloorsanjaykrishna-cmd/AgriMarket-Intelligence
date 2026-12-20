
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "cleaned"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "features"
REPORT_DIR = BASE_DIR / "data" / "processed" / "feature_reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

DATE_COLUMN = "Arrival_Date"
TARGET_COLUMN = "Modal_Price"

LAG_PERIODS = [1, 7, 14, 30]
ROLLING_WINDOWS = [7, 14, 30]


# ==================================================
# 2. LOAD CLEANED DATA
# ==================================================

def load_data():

    files = sorted(
        INPUT_DIR.glob("south_india_prices_*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            f"No cleaned Parquet files found in {INPUT_DIR}"
        )

    print(f"Cleaned files found: {len(files)}")

    frames = []

    for file_path in files:

        df_year = pd.read_parquet(file_path)

        print(
            f"Loaded {file_path.name}: "
            f"{len(df_year):,} records"
        )

        frames.append(df_year)

    df = pd.concat(
        frames,
        ignore_index=True
    )

    print(f"\nTotal source records: {len(df):,}")

    return df


# ==================================================
# 3. PREPARE DATA TYPES
# ==================================================

def prepare_data(df):

    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN],
        errors="coerce"
    )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce"
    )

    df = df.dropna(
        subset=SERIES_KEYS + [
            DATE_COLUMN,
            TARGET_COLUMN,
        ]
    ).copy()

    df = df[
        df[TARGET_COLUMN] > 0
    ].copy()

    return df


# ==================================================
# 4. DAILY MARKET PRICE AGGREGATION
# ==================================================

def aggregate_daily_prices(df):

    print("\nAggregating daily market observations...")

    group_columns = SERIES_KEYS + [DATE_COLUMN]

    daily_df = (
        df.groupby(
            group_columns,
            observed=True,
            sort=True
        )
        .agg(
            Modal_Price=("Modal_Price", "median"),
            Min_Price=("Min_Price", "min"),
            Max_Price=("Max_Price", "max"),
            Observation_Count=("Modal_Price", "size"),
            Variety_Count=("Variety", "nunique"),
            Is_Potential_Outlier=(
                "Is_Potential_Outlier",
                "max"
            ),
        )
        .reset_index()
    )

    daily_df = daily_df.sort_values(
        SERIES_KEYS + [DATE_COLUMN]
    ).reset_index(drop=True)

    print(
        f"Daily market observations: "
        f"{len(daily_df):,}"
    )

    return daily_df


# ==================================================
# 5. CALENDAR FEATURES
# ==================================================

def create_calendar_features(df):

    print("\nCreating calendar features...")

    dates = df[DATE_COLUMN]

    df["Year"] = dates.dt.year
    df["Month"] = dates.dt.month
    df["Quarter"] = dates.dt.quarter
    df["Day"] = dates.dt.day
    df["DayOfWeek"] = dates.dt.dayofweek
    df["DayOfYear"] = dates.dt.dayofyear
    df["WeekOfYear"] = (
        dates.dt.isocalendar().week.astype("int16")
    )

    # Cyclical month encoding
    df["Month_Sin"] = np.sin(
        2 * np.pi * df["Month"] / 12
    )

    df["Month_Cos"] = np.cos(
        2 * np.pi * df["Month"] / 12
    )

    # Cyclical weekday encoding
    df["DayOfWeek_Sin"] = np.sin(
        2 * np.pi * df["DayOfWeek"] / 7
    )

    df["DayOfWeek_Cos"] = np.cos(
        2 * np.pi * df["DayOfWeek"] / 7
    )

    # Cyclical day-of-year encoding
    days_in_year = np.where(
        dates.dt.is_leap_year,
        366,
        365
    )

    df["DayOfYear_Sin"] = np.sin(
        2 * np.pi * df["DayOfYear"] / days_in_year
    )

    df["DayOfYear_Cos"] = np.cos(
        2 * np.pi * df["DayOfYear"] / days_in_year
    )

    return df


# ==================================================
# 6. HISTORICAL LAG FEATURES
# ==================================================

def create_lag_features(df):

    print("\nCreating historical lag features...")

    grouped_prices = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    )[TARGET_COLUMN]

    for lag in LAG_PERIODS:

        column_name = f"Lag_{lag}_Observations"

        df[column_name] = grouped_prices.shift(lag)

        print(f"Created: {column_name}")

    return df


# ==================================================
# 7. ROLLING STATISTICS
# ==================================================

def create_rolling_features(df):

    print("\nCreating rolling statistics...")

    grouped_prices = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    )[TARGET_COLUMN]

    for window in ROLLING_WINDOWS:

        # Shift by one observation first.
        # This prevents current target leakage.

        previous_prices = grouped_prices.transform(
            lambda series: series.shift(1)
        )

        grouped_previous = previous_prices.groupby(
            [
                df[column]
                for column in SERIES_KEYS
            ],
            sort=False,
            observed=True
        )

        df[f"Rolling_Mean_{window}"] = (
            grouped_previous.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=3
                ).mean()
            )
        )

        df[f"Rolling_Std_{window}"] = (
            grouped_previous.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=3
                ).std()
            )
        )

        df[f"Rolling_Median_{window}"] = (
            grouped_previous.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=3
                ).median()
            )
        )

        print(f"Created rolling window: {window}" )

    return df


# ==================================================
# 8. PRICE MOVEMENT FEATURES
# ==================================================

def create_price_movement_features(df):

    print("\nCreating price movement features...")

    grouped_prices = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    )[TARGET_COLUMN]

    previous_price = grouped_prices.shift(1)

    df["Previous_Price"] = previous_price

    df["Price_Change"] = (
        df[TARGET_COLUMN] - previous_price
    )

    df["Price_Change_Percent"] = (
        (df[TARGET_COLUMN] - previous_price)
        / previous_price.replace(0, np.nan)
    ) * 100

    # Difference from previous available observation
    grouped_dates = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    )[DATE_COLUMN]

    previous_date = grouped_dates.shift(1)

    df["Days_Since_Previous_Observation"] = (
        df[DATE_COLUMN] - previous_date
    ).dt.days

    return df


# ==================================================
# 9. FINAL FEATURE PREPARATION
# ==================================================

def finalize_features(df):

    # Remove infinite values
    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    # Keep chronological order
    df = df.sort_values(
        SERIES_KEYS + [DATE_COLUMN]
    ).reset_index(drop=True)

    return df


# ==================================================
# 10. SAVE YEARLY FEATURE FILES
# ==================================================

def save_feature_files(df):

    print("\nSaving yearly feature datasets...")

    df["Year"] = df[DATE_COLUMN].dt.year

    yearly_counts = {}

    for year, yearly_df in df.groupby(
        "Year",
        sort=True
    ):

        output_file = (
            OUTPUT_DIR
            / f"market_price_features_{year}.parquet"
        )

        yearly_df.to_parquet(
            output_file,
            index=False,
            compression="snappy"
        )

        yearly_counts[str(int(year))] = len(yearly_df)

        print(
            f"Saved {output_file.name}: "
            f"{len(yearly_df):,} records"
        )

    return yearly_counts


# ==================================================
# 11. GENERATE FEATURE REPORT
# ==================================================

def generate_report(df, source_count, yearly_counts):

    feature_columns = [
        column
        for column in df.columns
        if column not in SERIES_KEYS
        + [DATE_COLUMN, TARGET_COLUMN]
    ]

    report = {
        "source_records": int(source_count),
        "daily_market_observations": int(len(df)),
        "unique_series": int(
            df.groupby(SERIES_KEYS, observed=True).ngroups
        ),
        "feature_count": len(feature_columns),
        "feature_columns": feature_columns,
        "date_range": {
            "start": str(df[DATE_COLUMN].min()),
            "end": str(df[DATE_COLUMN].max()),
        },
        "yearly_record_counts": yearly_counts,
        "missing_feature_values": {
            column: int(df[column].isna().sum())
            for column in feature_columns
        },
    }

    report_path = (
        REPORT_DIR / "feature_engineering_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    return report_path, feature_columns


# ==================================================
# 12. MAIN PIPELINE
# ==================================================

def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("TIME SERIES FEATURE ENGINEERING")
    print("=" * 65)

    # Load source data
    df = load_data()

    source_count = len(df)

    # Prepare data
    df = prepare_data(df)

    # Aggregate same-day market observations
    df = aggregate_daily_prices(df)

    # Calendar features
    df = create_calendar_features(df)

    # Historical price features
    df = create_lag_features(df)

    # Rolling statistics
    df = create_rolling_features(df)

    # Price movement features
    df = create_price_movement_features(df)

    # Final preparation
    df = finalize_features(df)

    # Save outputs
    yearly_counts = save_feature_files(df)

    report_path, feature_columns = generate_report(
        df,
        source_count,
        yearly_counts
    )

    # Final summary
    print("\n" + "=" * 65)
    print("FEATURE ENGINEERING COMPLETED")
    print("=" * 65)

    print(f"Source records: {source_count:,}")

    print(
        f"Daily market observations: {len(df):,}"
    )

    print(
        "Unique market-commodity series:",
        df.groupby(SERIES_KEYS, observed=True).ngroups
    )

    print(f"Features generated: {len(feature_columns)}")

    print("\nFEATURE COLUMNS")

    for column in feature_columns:
        print(f" - {column}")

    print(f"\nOutput directory: {OUTPUT_DIR}")
    print(f"Feature report: {report_path}")

    print("\nFeature engineering finished successfully!")


if __name__ == "__main__":
    main()
