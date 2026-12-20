
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "features"
REPORT_DIR = BASE_DIR / "data" / "processed" / "feature_reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

DATE_COLUMN = "Arrival_Date"
TARGET_COLUMN = "Modal_Price"

REQUIRED_FEATURES = [
    "Lag_1_Observations",
    "Lag_7_Observations",
    "Lag_14_Observations",
    "Lag_30_Observations",
    "Rolling_Mean_7",
    "Rolling_Mean_14",
    "Rolling_Mean_30",
    "Rolling_Std_7",
    "Rolling_Std_14",
    "Rolling_Std_30",
    "Previous_Price",
    "Price_Change",
    "Price_Change_Percent",
    "Days_Since_Previous_Observation",
    "Month_Sin",
    "Month_Cos",
]


# ==================================================
# VALIDATION FUNCTIONS
# ==================================================

def validate_file(file_path):

    print(f"\nChecking: {file_path.name}")

    df = pd.read_parquet(file_path)

    report = {
        "file": file_path.name,
        "records": len(df),
        "missing_columns": [],
        "duplicate_records": 0,
        "invalid_dates": 0,
        "invalid_prices": 0,
        "unsorted_records": 0,
        "invalid_calendar_features": 0,
        "infinite_values": 0,
        "lag_mismatches": 0,
        "rolling_mean_mismatches": 0,
        "status": "PASS",
    }

    # ----------------------------------------------
    # 1. Required columns
    # ----------------------------------------------

    required_columns = (
        SERIES_KEYS
        + [DATE_COLUMN, TARGET_COLUMN]
        + REQUIRED_FEATURES
    )

    report["missing_columns"] = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if report["missing_columns"]:
        report["status"] = "FAIL"
        print("Missing required columns!")
        return report

    # ----------------------------------------------
    # 2. Invalid dates and prices
    # ----------------------------------------------

    dates = pd.to_datetime(
        df[DATE_COLUMN],
        errors="coerce"
    )

    report["invalid_dates"] = int(dates.isna().sum())

    prices = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce"
    )

    report["invalid_prices"] = int(
        (prices.isna() | (prices <= 0)).sum()
    )

    # ----------------------------------------------
    # 3. Duplicate market-date observations
    # ----------------------------------------------

    duplicate_keys = SERIES_KEYS + [DATE_COLUMN]

    report["duplicate_records"] = int(
        df.duplicated(
            subset=duplicate_keys,
            keep=False
        ).sum()
    )

    # ----------------------------------------------
    # 4. Chronological ordering
    # ----------------------------------------------

    sorted_df = df.sort_values(
        SERIES_KEYS + [DATE_COLUMN]
    )

    report["unsorted_records"] = int(
        not df.index.equals(sorted_df.index)
    )

    # ----------------------------------------------
    # 5. Calendar feature validation
    # ----------------------------------------------

    expected_month = dates.dt.month

    report["invalid_calendar_features"] = int(
        (
            df["Month"].notna()
            & (df["Month"] != expected_month)
        ).sum()
    )

    # ----------------------------------------------
    # 6. Infinite numeric values
    # ----------------------------------------------

    numeric_df = df.select_dtypes(
        include=[np.number]
    )

    report["infinite_values"] = int(
        np.isinf(numeric_df.to_numpy()).sum()
    )

    # ----------------------------------------------
    # 7. Lag feature consistency
    # ----------------------------------------------

    grouped = df.groupby(
        SERIES_KEYS,
        sort=False,
        observed=True
    )

    previous_price = grouped[TARGET_COLUMN].shift(1)

    lag_1 = df["Lag_1_Observations"]

    comparable = (
        previous_price.notna()
        & lag_1.notna()
    )

    mismatches = ~np.isclose(
        previous_price[comparable].to_numpy(),
        lag_1[comparable].to_numpy(),
        rtol=1e-5,
        atol=1e-5
    )

    report["lag_mismatches"] = int(mismatches.sum())

    # ----------------------------------------------
    # 8. Rolling mean consistency
    # ----------------------------------------------

    expected_rolling_mean = grouped[TARGET_COLUMN].transform(
        lambda series: series.shift(1).rolling(
            window=7,
            min_periods=3
        ).mean()
    )

    actual_rolling_mean = df["Rolling_Mean_7"]

    comparable = (
        expected_rolling_mean.notna()
        & actual_rolling_mean.notna()
    )

    rolling_mismatches = ~np.isclose(
        expected_rolling_mean[comparable].to_numpy(),
        actual_rolling_mean[comparable].to_numpy(),
        rtol=1e-5,
        atol=1e-5
    )

    report["rolling_mean_mismatches"] = int(
        rolling_mismatches.sum()
    )

    # ----------------------------------------------
    # 9. Overall status
    # ----------------------------------------------

    checks = [
        report["invalid_dates"],
        report["invalid_prices"],
        report["duplicate_records"],
        report["unsorted_records"],
        report["invalid_calendar_features"],
        report["infinite_values"],
        report["lag_mismatches"],
        report["rolling_mean_mismatches"],
    ]

    if any(check > 0 for check in checks):
        report["status"] = "FAIL"

    print(f"Records: {report['records']:,}")
    print(f"Duplicate records: {report['duplicate_records']}")
    print(f"Invalid dates: {report['invalid_dates']}")
    print(f"Invalid prices: {report['invalid_prices']}")
    print(f"Lag mismatches: {report['lag_mismatches']}")
    print(
        "Rolling mean mismatches:",
        report["rolling_mean_mismatches"]
    )
    print(f"Status: {report['status']}")

    return report


# ==================================================
# MAIN
# ==================================================

def main():

    print("=" * 60)
    print("AGRIMARKET INTELLIGENCE")
    print("FEATURE DATASET VALIDATION")
    print("=" * 60)

    files = sorted(
        INPUT_DIR.glob("market_price_features_*.parquet")
    )

    if not files:
        raise FileNotFoundError(
            f"No feature files found in {INPUT_DIR}. "
            "Run build_features.py first."
        )

    reports = []

    for file_path in files:

        report = validate_file(file_path)
        reports.append(report)

    total_records = sum(
        report["records"]
        for report in reports
    )

    passed_files = sum(
        report["status"] == "PASS"
        for report in reports
    )

    failed_files = len(reports) - passed_files

    final_report = {
        "files_processed": len(reports),
        "total_records": total_records,
        "passed_files": passed_files,
        "failed_files": failed_files,
        "overall_status": (
            "PASS" if failed_files == 0 else "FAIL"
        ),
        "file_reports": reports,
    }

    report_path = (
        REPORT_DIR / "feature_validation_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_report,
            file,
            indent=4
        )

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    print(f"Files processed: {len(reports)}")
    print(f"Total records: {total_records:,}")
    print(f"Passed files: {passed_files}")
    print(f"Failed files: {failed_files}")

    print(
        f"Overall status: {final_report['overall_status']}"
    )

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    main()
