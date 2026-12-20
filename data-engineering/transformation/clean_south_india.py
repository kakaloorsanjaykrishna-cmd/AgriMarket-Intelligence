
from pathlib import Path
import json

import numpy as np
import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "market_prices"
)

OUTPUT_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "cleaned"
)

REPORT_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "cleaning_reports"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

PRICE_COLUMNS = [
    "Min_Price",
    "Max_Price",
    "Modal_Price",
]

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


# ==================================================
# 2. CLEANING SUMMARY
# ==================================================

summary = {
    "files_processed": 0,
    "input_records": 0,
    "output_records": 0,
    "exact_duplicates_removed": 0,
    "invalid_dates_removed": 0,
    "invalid_modal_prices_removed": 0,
    "invalid_min_prices_set_null": 0,
    "invalid_max_prices_set_null": 0,
    "min_greater_than_max_removed": 0,
    "outlier_records_flagged": 0,
}

yearly_reports = []
state_counts = {}
commodity_counts = {}


# ==================================================
# 3. TEXT STANDARDIZATION
# ==================================================

def standardize_text(df):

    text_columns = [
        "State",
        "District",
        "Market",
        "Commodity",
        "Source_Commodity",
        "Commodity_Group",
        "Variety",
        "Grade",
    ]

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Standardize state names
    df["State"] = df["State"].str.title()

    # Standardize commodity group names
    df["Commodity_Group"] = (
        df["Commodity_Group"].str.title()
    )

    return df


# ==================================================
# 4. DATA TYPE CONVERSION
# ==================================================

def convert_data_types(df):

    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"],
        errors="coerce"
    )

    for column in PRICE_COLUMNS:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df


# ==================================================
# 5. CLEAN INVALID RECORDS
# ==================================================

def clean_invalid_records(df):

    before = len(df)

    # Remove invalid dates
    valid_dates = df["Arrival_Date"].notna()

    invalid_date_count = int((~valid_dates).sum())

    df = df.loc[valid_dates].copy()

    summary["invalid_dates_removed"] += (
        invalid_date_count
    )

    # Invalid modal price cannot be used as forecasting target
    valid_modal = (
        df["Modal_Price"].notna()
        & np.isfinite(df["Modal_Price"])
        & (df["Modal_Price"] > 0)
    )

    invalid_modal_count = int(
        (~valid_modal).sum()
    )

    df = df.loc[valid_modal].copy()

    summary["invalid_modal_prices_removed"] += (
        invalid_modal_count
    )

    # Missing minimum and maximum prices are preserved.
    # Present but invalid values are converted to null.

    invalid_min = (
        df["Min_Price"].notna()
        & (
            ~np.isfinite(df["Min_Price"])
            | (df["Min_Price"] <= 0)
        )
    )

    invalid_max = (
        df["Max_Price"].notna()
        & (
            ~np.isfinite(df["Max_Price"])
            | (df["Max_Price"] <= 0)
        )
    )

    summary["invalid_min_prices_set_null"] += int(
        invalid_min.sum()
    )

    summary["invalid_max_prices_set_null"] += int(
        invalid_max.sum()
    )

    df.loc[invalid_min, "Min_Price"] = np.nan
    df.loc[invalid_max, "Max_Price"] = np.nan

    # Remove records where minimum price exceeds maximum price
    both_present = (
        df["Min_Price"].notna()
        & df["Max_Price"].notna()
    )

    invalid_range = (
        both_present
        & (df["Min_Price"] > df["Max_Price"])
    )

    invalid_range_count = int(
        invalid_range.sum()
    )

    df = df.loc[~invalid_range].copy()

    summary["min_greater_than_max_removed"] += (
        invalid_range_count
    )

    removed = before - len(df)

    return df, removed


# ==================================================
# 6. REMOVE EXACT DUPLICATES
# ==================================================

def remove_duplicates(df):

    before = len(df)

    df = df.drop_duplicates(
        keep="first"
    ).copy()

    removed = before - len(df)

    summary["exact_duplicates_removed"] += (
        removed
    )

    return df, removed


# ==================================================
# 7. OUTLIER DETECTION
# ==================================================

def flag_outliers(df):

    df["Is_Potential_Outlier"] = False

    for commodity, indexes in df.groupby(
        "Commodity_Group"
    ).groups.items():

        prices = df.loc[indexes, "Modal_Price"]

        if len(prices) < 4:
            continue

        q1 = prices.quantile(0.25)
        q3 = prices.quantile(0.75)

        iqr = q3 - q1

        lower_limit = q1 - (1.5 * iqr)
        upper_limit = q3 + (1.5 * iqr)

        outlier_mask = (
            (prices < lower_limit)
            | (prices > upper_limit)
        )

        outlier_indexes = prices.index[outlier_mask]

        df.loc[
            outlier_indexes,
            "Is_Potential_Outlier"
        ] = True

    return df


# ==================================================
# 8. STANDARDIZE FINAL COLUMN ORDER
# ==================================================

def prepare_final_dataset(df):

    final_columns = REQUIRED_COLUMNS + [
        "Is_Potential_Outlier"
    ]

    return df[final_columns].copy()


# ==================================================
# 9. PROCESS ONE YEARLY FILE
# ==================================================

def process_file(file_path):

    print(f"\nProcessing: {file_path.name}")

    df = pd.read_parquet(file_path)

    input_records = len(df)

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns in {file_path.name}: "
            f"{missing_columns}"
        )

    report = {
        "file": file_path.name,
        "input_records": input_records,
        "output_records": 0,
        "duplicates_removed": 0,
        "invalid_records_removed": 0,
        "outliers_flagged": 0,
    }

    # Step 1: Standardize text
    df = standardize_text(df)

    # Step 2: Convert data types
    df = convert_data_types(df)

    # Step 3: Remove invalid records
    df, invalid_removed = clean_invalid_records(df)

    # Step 4: Remove exact duplicates
    df, duplicates_removed = remove_duplicates(df)

    # Step 5: Detect potential outliers
    df = flag_outliers(df)

    outlier_count = int(
        df["Is_Potential_Outlier"].sum()
    )

    # Step 6: Final column order
    df = prepare_final_dataset(df)

    # Step 7: Sort records
    df = df.sort_values(
        [
            "Arrival_Date",
            "State",
            "Market",
            "Commodity_Group",
        ],
        kind="stable"
    ).reset_index(drop=True)

    # Step 8: Save cleaned Parquet file
    output_file = (
        OUTPUT_DIR / file_path.name
    )

    df.to_parquet(
        output_file,
        index=False,
        compression="snappy"
    )

    # Update report
    report["output_records"] = len(df)

    report["duplicates_removed"] = (
        duplicates_removed
    )

    report["invalid_records_removed"] = (
        invalid_removed
    )

    report["outliers_flagged"] = (
        outlier_count
    )

    summary["files_processed"] += 1

    summary["input_records"] += input_records

    summary["output_records"] += len(df)

    summary["outlier_records_flagged"] += (
        outlier_count
    )

    # State distribution
    for state, count in df["State"].value_counts().items():

        state_counts[state] = (
            state_counts.get(state, 0) + int(count)
        )

    # Commodity distribution
    for commodity, count in (
        df["Commodity_Group"].value_counts().items()
    ):

        commodity_counts[commodity] = (
            commodity_counts.get(commodity, 0)
            + int(count)
        )

    yearly_reports.append(report)

    print(f"  Input records: {input_records:,}")
    print(f"  Output records: {len(df):,}")
    print(f"  Invalid records removed: {invalid_removed:,}")
    print(f"  Duplicates removed: {duplicates_removed:,}")
    print(f"  Potential outliers flagged: {outlier_count:,}")
    print(f"  Saved: {output_file.name}")


# ==================================================
# 10. GENERATE CLEANING REPORT
# ==================================================

def generate_report():

    final_report = {
        "cleaning_summary": summary,
        "state_distribution": state_counts,
        "commodity_distribution": commodity_counts,
        "yearly_reports": yearly_reports,
    }

    json_path = (
        REPORT_DIR / "cleaning_report.json"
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

    csv_path = (
        REPORT_DIR / "yearly_cleaning_report.csv"
    )

    pd.DataFrame(yearly_reports).to_csv(
        csv_path,
        index=False
    )

    return json_path, csv_path


# ==================================================
# 11. PRINT FINAL SUMMARY
# ==================================================

def print_summary(json_path, csv_path):

    print("\n" + "=" * 65)
    print("DATA CLEANING COMPLETED")
    print("=" * 65)

    for key, value in summary.items():

        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value:,}"
        )

    print("\nSTATE DISTRIBUTION")

    for state, count in state_counts.items():

        print(f"{state}: {count:,}")

    print("\nCOMMODITY DISTRIBUTION")

    for commodity, count in commodity_counts.items():

        print(f"{commodity}: {count:,}")

    print("\nGENERATED REPORTS")

    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")

    print(f"\nCleaned data directory: {OUTPUT_DIR}")

    print("\nCleaning pipeline finished successfully!")


# ==================================================
# 12. MAIN FUNCTION
# ==================================================

def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("SOUTH INDIA DATA CLEANING")
    print("=" * 65)

    files = sorted(
        INPUT_DIR.glob("*.parquet")
    )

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

        process_file(file_path)

    json_path, csv_path = generate_report()

    print_summary(
        json_path,
        csv_path
    )


# ==================================================
# 13. EXECUTION
# ==================================================

if __name__ == "__main__":
    main()
