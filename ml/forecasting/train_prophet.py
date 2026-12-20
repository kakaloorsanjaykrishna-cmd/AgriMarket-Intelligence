
from pathlib import Path
import json
import time
import warnings

import numpy as np
import pandas as pd

from prophet import Prophet
from sklearn.metrics import mean_absolute_error, mean_squared_error


# ============================================================
# AGRIMARKET INTELLIGENCE - PROPHET MODEL TRAINING
# ============================================================

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed" / "training"
REPORT_DIR = BASE_DIR / "reports" / "model_evaluation"
MODEL_DIR = BASE_DIR / "models" / "prophet"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

HORIZONS = [7, 15, 30]

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

DATE_COLUMN = "Arrival_Date"
PRICE_COLUMN = "Modal_Price"
TARGET_COLUMN = "Target"

MIN_HISTORY_RECORDS = 30


# ============================================================
# 1. LOAD DATA
# ============================================================

def load_data(horizon):

    folder = DATA_DIR / f"{horizon}_day"

    train_path = folder / "train.parquet"
    test_path = folder / "test.parquet"

    if not train_path.exists() or not test_path.exists():
        raise FileNotFoundError(
            f"Dataset not found for {horizon}-day forecasting. "
            "Run prepare_training_data.py first."
        )

    train_df = pd.read_parquet(train_path)
    test_df = pd.read_parquet(test_path)

    train_df[DATE_COLUMN] = pd.to_datetime(
        train_df[DATE_COLUMN]
    )

    test_df[DATE_COLUMN] = pd.to_datetime(
        test_df[DATE_COLUMN]
    )

    test_df[f"Target_Date_{horizon}_Day"] = pd.to_datetime(
        test_df[f"Target_Date_{horizon}_Day"]
    )

    print(f"Training records: {len(train_df):,}")
    print(f"Testing records: {len(test_df):,}")

    return train_df, test_df


# ============================================================
# 2. EVALUATION METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype="float64")
    predicted = np.asarray(predicted, dtype="float64")

    mae = mean_absolute_error(
        actual,
        predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predicted
        )
    )

    valid = actual != 0

    if valid.any():

        mape = np.mean(
            np.abs(
                (actual[valid] - predicted[valid])
                / actual[valid]
            )
        ) * 100

    else:
        mape = np.nan

    denominator = (
        np.abs(actual) + np.abs(predicted)
    )

    valid_denominator = denominator != 0

    if valid_denominator.any():

        smape = np.mean(
            2 * np.abs(
                actual[valid_denominator]
                - predicted[valid_denominator]
            )
            / denominator[valid_denominator]
        ) * 100

    else:
        smape = np.nan

    return {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "MAPE_Percent": float(mape),
        "sMAPE_Percent": float(smape),
    }


# ============================================================
# 3. BUILD PROPHET MODEL
# ============================================================

def build_prophet_model(history):

    model = Prophet(
        growth="linear",

        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False,

        seasonality_mode="additive",

        changepoint_prior_scale=0.05,

        seasonality_prior_scale=10.0,

        interval_width=0.95,
    )

    model.fit(history)

    return model


# ============================================================
# 4. PREPARE ONE MARKET SERIES
# ============================================================

def prepare_history(group):

    history = group[
        [DATE_COLUMN, PRICE_COLUMN]
    ].copy()

    history = history.rename(
        columns={
            DATE_COLUMN: "ds",
            PRICE_COLUMN: "y",
        }
    )

    history["ds"] = pd.to_datetime(
        history["ds"]
    ).dt.normalize()

    history["y"] = pd.to_numeric(
        history["y"],
        errors="coerce"
    )

    history = history.dropna(
        subset=["ds", "y"]
    )

    history = history[
        history["y"] > 0
    ]

    history = history.sort_values(
        "ds"
    ).reset_index(drop=True)

    return history


# ============================================================
# 5. TRAIN AND FORECAST ONE SERIES
# ============================================================

def forecast_one_series(
    train_group,
    test_group,
    horizon
):

    history = prepare_history(train_group)

    if len(history) < MIN_HISTORY_RECORDS:
        return None, "insufficient_history"

    if history["ds"].nunique() < MIN_HISTORY_RECORDS:
        return None, "insufficient_unique_dates"

    target_date_column = (
        f"Target_Date_{horizon}_Day"
    )

    forecast_dates = pd.to_datetime(
        test_group[target_date_column]
    ).dt.normalize()

    unique_forecast_dates = pd.DataFrame({
        "ds": forecast_dates.dropna().unique()
    })

    if unique_forecast_dates.empty:
        return None, "missing_forecast_dates"

    model = build_prophet_model(history)

    forecast = model.predict(
        unique_forecast_dates
    )

    predictions = forecast[
        ["ds", "yhat"]
    ].copy()

    predictions["ds"] = pd.to_datetime(
        predictions["ds"]
    ).dt.normalize()

    prediction_map = dict(
        zip(
            predictions["ds"],
            predictions["yhat"]
        )
    )

    result = test_group.copy()

    result["Target_Date"] = forecast_dates

    result["Predicted_Price"] = (
        result["Target_Date"].map(prediction_map)
    )

    result["Actual_Price"] = result[
        TARGET_COLUMN
    ]

    result["Baseline_Price"] = result[
        PRICE_COLUMN
    ]

    result = result.dropna(
        subset=[
            "Predicted_Price",
            "Actual_Price",
        ]
    )

    return result, "success"


# ============================================================
# 6. TRAIN PROPHET FOR ONE HORIZON
# ============================================================

def run_experiment(horizon):

    print("\n" + "=" * 65)
    print(f"PROPHET - {horizon}-DAY FORECAST")
    print("=" * 65)

    start_time = time.time()

    train_df, test_df = load_data(horizon)

    # Group training data by market and commodity.
    train_groups = {
        key: group
        for key, group in train_df.groupby(
            SERIES_KEYS,
            observed=True,
            sort=False
        )
    }

    test_groups = test_df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False
    )

    print(
        f"\nTraining market series: {len(train_groups):,}"
    )

    predictions_list = []

    successful_series = 0
    skipped_series = 0
    failed_series = 0

    skip_reasons = {}

    # --------------------------------------------------------
    # FIT INDIVIDUAL SERIES
    # --------------------------------------------------------

    for index, (key, test_group) in enumerate(
        test_groups,
        start=1
    ):

        train_group = train_groups.get(key)

        if train_group is None:

            skipped_series += 1

            skip_reasons["missing_training_series"] = (
                skip_reasons.get(
                    "missing_training_series", 0
                ) + 1
            )

            continue

        try:

            result, status = forecast_one_series(
                train_group,
                test_group,
                horizon
            )

            if status == "success" and result is not None:

                predictions_list.append(result)
                successful_series += 1

            else:

                skipped_series += 1

                skip_reasons[status] = (
                    skip_reasons.get(status, 0) + 1
                )

        except Exception as error:

            failed_series += 1

            skip_reasons["model_error"] = (
                skip_reasons.get("model_error", 0) + 1
            )

            if failed_series <= 5:
                print(
                    f"Series error {key}: {error}"
                )

        if index % 100 == 0:

            print(
                f"Processed {index:,} series | "
                f"Successful: {successful_series:,} | "
                f"Skipped: {skipped_series:,} | "
                f"Failed: {failed_series:,}"
            )

    if not predictions_list:

        raise ValueError(
            "No Prophet predictions were generated. "
            "Check historical data coverage and series lengths."
        )

    # --------------------------------------------------------
    # COMBINE PREDICTIONS
    # --------------------------------------------------------

    prediction_df = pd.concat(
        predictions_list,
        ignore_index=True
    )

    actual = prediction_df[
        "Actual_Price"
    ].to_numpy(dtype="float64")

    predicted = prediction_df[
        "Predicted_Price"
    ].to_numpy(dtype="float64")

    baseline = prediction_df[
        "Baseline_Price"
    ].to_numpy(dtype="float64")

    # Prices cannot be negative.
    predicted = np.maximum(
        predicted,
        0
    )

    prediction_df["Predicted_Price"] = predicted

    # --------------------------------------------------------
    # EVALUATION
    # --------------------------------------------------------

    prophet_metrics = calculate_metrics(
        actual,
        predicted
    )

    baseline_metrics = calculate_metrics(
        actual,
        baseline
    )

    # --------------------------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------------------------

    output_columns = [
        DATE_COLUMN,
        "Target_Date",
        *SERIES_KEYS,
        "Actual_Price",
        "Predicted_Price",
        "Baseline_Price",
    ]

    output_columns = [
        column
        for column in output_columns
        if column in prediction_df.columns
    ]

    prediction_path = (
        REPORT_DIR
        / f"prophet_{horizon}_day_predictions.parquet"
    )

    prediction_df[output_columns].to_parquet(
        prediction_path,
        index=False
    )

    # --------------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------------

    elapsed = time.time() - start_time

    results = {

        "model": "Prophet",

        "horizon_days": horizon,

        "training_series": len(train_groups),

        "successful_series": successful_series,

        "skipped_series": skipped_series,

        "failed_series": failed_series,

        "prediction_records": len(prediction_df),

        "minimum_history_records": MIN_HISTORY_RECORDS,

        "skip_reasons": skip_reasons,

        "prophet_metrics": prophet_metrics,

        "baseline_metrics": baseline_metrics,

        "training_time_seconds": round(
            elapsed,
            2
        ),

        "prediction_file": str(
            prediction_path
        ),
    }

    print("\n" + "-" * 55)
    print("PROPHET TEST PERFORMANCE")
    print("-" * 55)

    for metric, value in prophet_metrics.items():
        print(f"{metric}: {value:.4f}")

    print("\nNAIVE BASELINE PERFORMANCE")

    for metric, value in baseline_metrics.items():
        print(f"{metric}: {value:.4f}")

    print("\nSERIES SUMMARY")

    print(f"Successful: {successful_series:,}")
    print(f"Skipped: {skipped_series:,}")
    print(f"Failed: {failed_series:,}")

    print(
        f"\nPrediction records: {len(prediction_df):,}"
    )

    print(
        f"Training time: {elapsed:.2f} seconds"
    )

    print(
        f"Predictions saved: {prediction_path}"
    )

    return results


# ============================================================
# 7. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 65)
    print("AGRIMARKET INTELLIGENCE")
    print("PROPHET MODEL TRAINING")
    print("=" * 65)

    all_results = []

    for horizon in HORIZONS:

        result = run_experiment(horizon)

        all_results.append(result)

    report_path = (
        REPORT_DIR / "prophet_training_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_results,
            file,
            indent=4,
            allow_nan=True
        )

    print("\n" + "=" * 65)
    print("ALL PROPHET EXPERIMENTS COMPLETED")
    print("=" * 65)

    print(
        f"Report saved: {report_path}"
    )


if __name__ == "__main__":
    main()
