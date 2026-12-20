
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = BASE_DIR / "data" / "processed" / "market_prices"

REPORT_DIR = (
    BASE_DIR / "data" / "processed" / "validation_reports"
)

REPORT_DIR.mkdir(parents=True, exist_ok=True)

REQUIRED_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity",
    "Source_Commodity",
    "Commodity_Group",
    "Variety",
    "Grade",
    "Arrival_Date",
    "Min_Price",
    "Max_Price",
    "Modal_Price",
]

PRICE_COLUMNS = [
    "Min_Price",
    "Max_Price",
    "Modal_Price",
]


# ==================================================
# 2. GLOBAL VALIDATION SUMMARY
# ==================================================

summary = {
    "files_processed": 0,
    "total_records": 0,
    "missing_values": {},
    "invalid_dates": 0,
    "invalid_modal_prices": 0,
    "invalid_min_prices": 0,
    "invalid_max_prices": 0,
    "min_greater_than_max": 0,
    "modal_below_min": 0,
    "modal_above_max": 0,
    "exact_duplicate_rows": 0,
    "outlier_records": 0,
}

state_counts = {}
commodity_counts = {}
year_counts = {}

file_reports = []

commodity_prices = {}


# ==================================================
# 3. VALIDATE INDIVIDUAL PARQUET FILE
# ==================================================

def validate_file(file_path):

    print(f"\nValidating: {file_path.name}")

    df = pd.read_parquet(file_path)

    report = {
        "file": file_path.name,
        "records": len(df),
        "missing_values": {},
        "invalid_dates": 0,
        "invalid_modal_prices": 0,
        "invalid_min_prices": 0,
        "invalid_max_prices": 0,
        "min_greater_than_max": 0,
        "modal_below_min": 0,
        "modal_above_max": 0,
        "exact_duplicate_rows": 0,
    }

    # Check required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns in {file_path.name}: "
            f"{missing_columns}"
        )

    # Missing values
    for column in REQUIRED_COLUMNS:

        count = int(df[column].isna().sum())

        report["missing_values"][column] = count

        summary["missing_values"][column] = (
            summary["missing_values"].get(column, 0)
            + count
        )

    # Convert dates
    dates = pd.to_datetime(
        df["Arrival_Date"],
        errors="coerce"
    )

    invalid_dates = dates.isna()

    report["invalid_dates"] = int(
        invalid_dates.sum()
    )

    # Convert prices to numeric
    for column in PRICE_COLUMNS:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Invalid modal prices
    invalid_modal = (
        df["Modal_Price"].isna()
        | (df["Modal_Price"] <= 0)
    )

    # Invalid minimum and maximum prices
    invalid_min = (
        df["Min_Price"].notna()
        & (df["Min_Price"] <= 0)
    )

    invalid_max = (
        df["Max_Price"].notna()
        & (df["Max_Price"] <= 0)
    )

    report["invalid_modal_prices"] = int(
        invalid_modal.sum()
    )

    report["invalid_min_prices"] = int(
        invalid_min.sum()
    )

    report["invalid_max_prices"] = int(
        invalid_max.sum()
    )

    # Min price greater than max price
    both_present = (
        df["Min_Price"].notna()
        & df["Max_Price"].notna()
    )

    min_greater = (
        both_present
        & (df["Min_Price"] > df["Max_Price"])
    )

    report["min_greater_than_max"] = int(
        min_greater.sum()
    )

    # Modal price consistency
    modal_below = (
        both_present
        & (df["Modal_Price"] < df["Min_Price"])
    )

    modal_above = (
        both_present
        & (df["Modal_Price"] > df["Max_Price"])
    )

    report["modal_below_min"] = int(
        modal_below.sum()
    )

    report["modal_above_max"] = int(
        modal_above.sum()
    )

    # Exact duplicates within this file
    report["exact_duplicate_rows"] = int(
        df.duplicated().sum()
    )

    # State distribution
    for state, count in df["State"].value_counts(
        dropna=False
    ).items():

        key = str(state)

        state_counts[key] = (
            state_counts.get(key, 0) + int(count)
        )

    # Commodity distribution
    for commodity, count in df[
        "Commodity_Group"
    ].value_counts(dropna=False).items():

        key = str(commodity)

        commodity_counts[key] = (
            commodity_counts.get(key, 0) + int(count)
        )

    # Year distribution
    for year, count in dates.dropna().dt.year.value_counts().items():

        key = str(int(year))

        year_counts[key] = (
            year_counts.get(key, 0) + int(count)
        )

    # Collect valid modal prices for outlier analysis
    valid_prices = df.loc[
        ~invalid_modal,
        ["Commodity_Group", "Modal_Price"]
    ]

    for commodity, group in valid_prices.groupby(
        "Commodity_Group"
    ):

        key = str(commodity)

        commodity_prices.setdefault(key, []).append(
            group["Modal_Price"].to_numpy()
        )

    # Update global summary
    summary["files_processed"] += 1
    summary["total_records"] += len(df)

    validation_keys = [
        "invalid_dates",
        "invalid_modal_prices",
        "invalid_min_prices",
        "invalid_max_prices",
        "min_greater_than_max",
        "modal_below_min",
        "modal_above_max",
        "exact_duplicate_rows",
    ]

    for key in validation_keys:
        summary[key] += report[key]

    file_reports.append(report)

    print(f"  Records: {len(df):,}")
    print(f"  Invalid dates: {report['invalid_dates']:,}")
    print(
        f"  Invalid modal prices: "
        f"{report['invalid_modal_prices']:,}"
    )
    print(
        f"  Exact duplicates: "
        f"{report['exact_duplicate_rows']:,}"
    )


# ==================================================
# 4. IQR OUTLIER DETECTION
# ==================================================

def detect_outliers():

    print("\nRunning IQR outlier analysis...")

    outlier_summary = {}

    for commodity, price_arrays in commodity_prices.items():

        prices = np.concatenate(price_arrays)

        if len(prices) < 4:
            continue

        q1 = float(np.percentile(prices, 25))
        q3 = float(np.percentile(prices, 75))

        iqr = q3 - q1

        lower_limit = q1 - (1.5 * iqr)
        upper_limit = q3 + (1.5 * iqr)

        outliers = (
            (prices < lower_limit)
            | (prices > upper_limit)
        )

        count = int(outliers.sum())

        summary["outlier_records"] += count

        outlier_summary[commodity] = {
            "records_analyzed": int(len(prices)),
            "q1": round(q1, 2),
            "q3": round(q3, 2),
            "iqr": round(iqr, 2),
            "lower_limit": round(lower_limit, 2),
            "upper_limit": round(upper_limit, 2),
            "outlier_count": count,
        }

    return outlier_summary


# ==================================================
# 5. SAVE VALIDATION REPORTS
# ==================================================

def save_reports(outlier_summary):

    final_report = {
        "validation_summary": summary,
        "state_distribution": state_counts,
        "commodity_distribution": commodity_counts,
        "year_distribution": year_counts,
        "outlier_analysis": outlier_summary,
        "file_reports": file_reports,
    }

    # JSON report
    json_path = (
        REPORT_DIR / "validation_report.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_report,
            file,
            indent=4,
            allow_nan=False
        )

    # File-wise CSV report
    csv_path = (
        REPORT_DIR / "file_validation_report.csv"
    )

    csv_df = pd.DataFrame(file_reports).drop(
        columns=["missing_values"]
    )

    csv_df.to_csv(
        csv_path,
        index=False
    )

    return json_path, csv_path


# ==================================================
# 6. PRINT FINAL REPORT
# ==================================================

def print_final_report(outlier_summary):

    print("\n" + "=" * 65)
    print("DATA VALIDATION COMPLETED")
    print("=" * 65)

    print(
        f"Files processed: "
        f"{summary['files_processed']:,}"
    )

    print(
        f"Total records: "
        f"{summary['total_records']:,}"
    )

    print("\nDATA QUALITY ISSUES")
    print("-" * 45)

    # Correctly handle nested missing_values dictionary
    for key, value in summary.items():

        if key in ["files_processed", "total_records"]:
            continue

        if isinstance(value, dict):

            print(f"\n{key.replace('_', ' ').upper()}")

            for column, count in value.items():

                print(f"  {column}: {count:,}")

        else:

            print(f"{key}: {value:,}")

    print("\nSTATE DISTRIBUTION")
    print("-" * 45)

    for state, count in state_counts.items():

        print(f"{state}: {count:,}")

    print("\nCOMMODITY DISTRIBUTION")
    print("-" * 45)

    for commodity, count in commodity_counts.items():

        print(f"{commodity}: {count:,}")

    print("\nYEAR DISTRIBUTION")
    print("-" * 45)

    for year, count in sorted(year_counts.items()):

        print(f"{year}: {count:,}")

    print("\nOUTLIER ANALYSIS")
    print("-" * 45)

    for commodity, details in outlier_summary.items():

        print(
            f"{commodity}: "
            f"{details['outlier_count']:,} potential outliers"
        )

    print("\nREPORTS GENERATED")
    print("-" * 45)


# ==================================================
# 7. MAIN FUNCTION
# ==================================================

def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("SOUTH INDIA DATA VALIDATION")
    print("=" * 65)

    files = sorted(INPUT_DIR.glob("*.parquet"))

    if not files:

        raise FileNotFoundError(
            f"No Parquet files found in {INPUT_DIR}"
        )

    print(f"\nFiles found: {len(files)}")

    for index, file_path in enumerate(
        files,
        start=1
    ):

        print(f"\n[{index}/{len(files)}]")

        validate_file(file_path)

    # Outlier analysis
    outlier_summary = detect_outliers()

    # Save reports
    json_path, csv_path = save_reports(
        outlier_summary
    )

    # Display final report
    print_final_report(outlier_summary)

    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")

    print("\nValidation finished successfully!")


# ==================================================
# 8. EXECUTION
# ==================================================

if __name__ == "__main__":
    main()
