
from pathlib import Path

import pandas as pd
import numpy as np


# ============================================================
# AGRIMARKET INTELLIGENCE
# PRICE CHANGE ANALYSIS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "experiments"
    / "anomaly_treatment"
    / "A_original"
)

REPORT_DIR = (
    BASE_DIR
    / "reports"
    / "model_evaluation"
    / "price_change_analysis"
)

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

HORIZONS = [7, 15, 30]

PRICE_COLUMN = "Modal_Price"
TARGET_COLUMN = "Target"

GROUP_COLUMN = "Commodity_Group"


# ============================================================
# 1. ANALYSE ONE DATASET
# ============================================================

def analyse_dataset(df, horizon, dataset_name):

    df = df.copy()

    df["Price_Change"] = (
        df[TARGET_COLUMN] - df[PRICE_COLUMN]
    )

    df["Percentage_Change"] = np.where(
        df[PRICE_COLUMN] != 0,
        (
            df["Price_Change"]
            / df[PRICE_COLUMN]
        ) * 100,
        np.nan
    )

    results = []

    groups = [
        ("ALL_COMMODITIES", df)
    ]

    groups.extend(
        df.groupby(GROUP_COLUMN)
    )

    for commodity, group in groups:

        change = group[
            "Price_Change"
        ].dropna()

        percentage = group[
            "Percentage_Change"
        ].dropna()

        if len(change) == 0:
            continue

        increase_count = (change > 0).sum()
        decrease_count = (change < 0).sum()
        unchanged_count = (change == 0).sum()

        results.append({

            "Horizon_Days": horizon,

            "Dataset": dataset_name,

            "Commodity": commodity,

            "Records": len(change),

            "Mean_Current_Price": (
                group[PRICE_COLUMN].mean()
            ),

            "Mean_Future_Price": (
                group[TARGET_COLUMN].mean()
            ),

            "Mean_Price_Change": change.mean(),

            "Median_Price_Change": change.median(),

            "Std_Price_Change": change.std(),

            "Mean_Absolute_Change": (
                change.abs().mean()
            ),

            "Price_Change_MAE_Baseline": (
                change.abs().mean()
            ),

            "Mean_Percentage_Change": (
                percentage.mean()
            ),

            "Median_Percentage_Change": (
                percentage.median()
            ),

            "Increase_Percent": (
                increase_count / len(change) * 100
            ),

            "Decrease_Percent": (
                decrease_count / len(change) * 100
            ),

            "Unchanged_Percent": (
                unchanged_count / len(change) * 100
            ),

            "Change_P05": change.quantile(0.05),

            "Change_P25": change.quantile(0.25),

            "Change_P75": change.quantile(0.75),

            "Change_P95": change.quantile(0.95),

            "Minimum_Change": change.min(),

            "Maximum_Change": change.max(),
        })

    return results


# ============================================================
# 2. MAIN
# ============================================================

def main():

    print("=" * 75)
    print("AGRIMARKET INTELLIGENCE")
    print("PRICE CHANGE ANALYSIS")
    print("=" * 75)

    all_results = []

    for horizon in HORIZONS:

        print("\n" + "=" * 75)
        print(f"ANALYSING {horizon}-DAY FORECAST")
        print("=" * 75)

        folder = DATA_DIR / f"{horizon}_day"

        train_path = folder / "train.parquet"

        test_path = (
            folder
            / "evaluation"
            / "test_common.parquet"
        )

        if not train_path.exists():
            raise FileNotFoundError(train_path)

        if not test_path.exists():
            raise FileNotFoundError(test_path)

        train_df = pd.read_parquet(train_path)

        test_df = pd.read_parquet(test_path)

        required_columns = [
            PRICE_COLUMN,
            TARGET_COLUMN,
            GROUP_COLUMN,
        ]

        for column in required_columns:

            if column not in train_df.columns:
                raise ValueError(
                    f"Missing training column: {column}"
                )

            if column not in test_df.columns:
                raise ValueError(
                    f"Missing test column: {column}"
                )

        print(
            f"Training records: {len(train_df):,}"
        )

        print(
            f"Common test records: {len(test_df):,}"
        )

        train_results = analyse_dataset(
            train_df,
            horizon,
            "TRAIN"
        )

        test_results = analyse_dataset(
            test_df,
            horizon,
            "TEST"
        )

        all_results.extend(train_results)
        all_results.extend(test_results)

    # --------------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------------

    report = pd.DataFrame(all_results)

    report_path = (
        REPORT_DIR
        / "price_change_distribution.csv"
    )

    report.to_csv(
        report_path,
        index=False
    )

    # --------------------------------------------------------
    # DISPLAY SUMMARY
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("PRICE CHANGE SUMMARY")
    print("=" * 75)

    columns = [
        "Horizon_Days",
        "Dataset",
        "Commodity",
        "Records",
        "Mean_Price_Change",
        "Mean_Absolute_Change",
        "Mean_Percentage_Change",
        "Increase_Percent",
        "Decrease_Percent",
        "Change_P05",
        "Change_P95",
    ]

    print(
        report[columns]
        .round(2)
        .to_string(index=False)
    )

    print("\nReport saved:")
    print(report_path)

    print("\nPRICE CHANGE ANALYSIS COMPLETED.")


if __name__ == "__main__":
    main()
