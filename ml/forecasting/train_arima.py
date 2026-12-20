
from pathlib import Path
import json
import time
import warnings

import numpy as np
import pandas as pd

from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import mean_absolute_error, mean_squared_error

warnings.filterwarnings("ignore")

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed" / "training"

REPORT_DIR = BASE_DIR / "reports" / "model_evaluation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

HORIZONS = [7, 15, 30]

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group"
]

MIN_HISTORY_RECORDS = 50

ARIMA_ORDER = (5, 1, 0)


# ============================================================
# METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    valid = np.isfinite(actual) & np.isfinite(predicted)

    actual = actual[valid]
    predicted = predicted[valid]

    if len(actual) == 0:
        return None

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    nonzero = actual != 0

    mape = None

    if nonzero.any():
        mape = np.mean(
            np.abs(
                (actual[nonzero] - predicted[nonzero])
                / actual[nonzero]
            )
        ) * 100

    denominator = np.abs(actual) + np.abs(predicted)

    valid_denominator = denominator != 0

    smape = None

    if valid_denominator.any():
        smape = np.mean(
            2 * np.abs(
                actual[valid_denominator]
                - predicted[valid_denominator]
            ) / denominator[valid_denominator]
        ) * 100

    return {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "MAPE": float(mape) if mape is not None else None,
        "sMAPE": float(smape) if smape is not None else None,
        "records_evaluated": int(len(actual))
    }


# ============================================================
# LOAD DATA
# ============================================================

def load_data(horizon):

    train_path = (
        DATA_DIR
        / f"{horizon}_day"
        / "train.parquet"
    )

    test_path = (
        DATA_DIR
        / f"{horizon}_day"
        / "test.parquet"
    )

    if not train_path.exists():
        raise FileNotFoundError(train_path)

    if not test_path.exists():
        raise FileNotFoundError(test_path)

    train_df = pd.read_parquet(train_path)
    test_df = pd.read_parquet(test_path)

    return train_df, test_df


# ============================================================
# ARIMA FORECASTING
# ============================================================

def forecast_series(history, forecast_dates):

    history = history.copy()

    history["Arrival_Date"] = pd.to_datetime(
        history["Arrival_Date"],
        errors="coerce"
    )

    history["Modal_Price"] = pd.to_numeric(
        history["Modal_Price"],
        errors="coerce"
    )

    history = history.dropna(
        subset=["Arrival_Date", "Modal_Price"]
    )

    # Aggregate observations for the same market date.
    series = (
        history.groupby("Arrival_Date")["Modal_Price"]
        .median()
        .sort_index()
        .astype(float)
    )

    if len(series) < MIN_HISTORY_RECORDS:
        return None

    if series.nunique() < 2:
        return None

    # Use an integer index because mandi observations
    # do not necessarily have a regular daily frequency.
    series = pd.Series(
        series.to_numpy(),
        index=pd.RangeIndex(len(series))
    )

    try:

        model = ARIMA(
            series,
            order=ARIMA_ORDER,
            enforce_stationarity=False,
            enforce_invertibility=False
        )

        fitted_model = model.fit()

        forecast_dates = pd.to_datetime(
            pd.Series(forecast_dates)
        )

        # Estimate historical observation frequency.
        historical_dates = (
            history.groupby("Arrival_Date")["Modal_Price"]
            .median()
            .sort_index()
            .index
        )

        date_differences = (
            historical_dates.to_series()
            .diff()
            .dt.days
            .dropna()
        )

        if date_differences.empty:
            return None

        average_gap = max(
            1,
            int(round(date_differences.median()))
        )

        last_date = historical_dates.max()

        calendar_days = (
            forecast_dates - last_date
        ).dt.days

        if (calendar_days <= 0).any():
            return None

        # Approximate future market-observation steps.
        forecast_steps = np.maximum(
            1,
            np.rint(
                calendar_days.to_numpy() / average_gap
            ).astype(int)
        )

        max_steps = int(forecast_steps.max())

        forecast_values = fitted_model.forecast(
            steps=max_steps
        )

        forecast_values = np.asarray(
            forecast_values,
            dtype=float
        )

        forecast_values = np.maximum(
            forecast_values,
            0
        )

        positions = forecast_steps - 1

        predictions = forecast_values[positions]

        return predictions

    except Exception as error:

        print(
            f"ARIMA error: {type(error).__name__}: {error}"
        )

        return None


# ============================================================
# RUN ONE FORECAST HORIZON
# ============================================================

def run_horizon(horizon):

    print("\n" + "=" * 60)
    print(f"ARIMA - {horizon} DAY FORECAST")
    print("=" * 60)

    start_time = time.time()

    train_df, test_df = load_data(horizon)

    print(f"Training records: {len(train_df):,}")
    print(f"Testing records: {len(test_df):,}")

    train_df["Arrival_Date"] = pd.to_datetime(
        train_df["Arrival_Date"]
    )

    test_df["Arrival_Date"] = pd.to_datetime(
        test_df["Arrival_Date"]
    )

    target_date_column = f"Target_Date_{horizon}_Day"

    if target_date_column not in test_df.columns:
        raise ValueError(
            f"Missing column: {target_date_column}"
        )

    test_df["Target_Date"] = pd.to_datetime(
        test_df[target_date_column],
        errors="coerce"
    )

    test_df["Target"] = pd.to_numeric(
        test_df["Target"],
        errors="coerce"
    )

    test_df["Modal_Price"] = pd.to_numeric(
        test_df["Modal_Price"],
        errors="coerce"
    )

    # Group training records once.
    grouped_train = {
        key: group
        for key, group in train_df.groupby(
            SERIES_KEYS,
            observed=True,
            sort=False
        )
    }

    grouped_test = test_df.groupby(
        SERIES_KEYS,
        observed=True,
        sort=False
    )

    total_series = len(grouped_test)

    print(f"Testing market series: {total_series:,}")

    predictions = []

    successful = 0
    skipped = 0
    failed = 0

    for index, (key, group) in enumerate(
        grouped_test,
        start=1
    ):

        history = grouped_train.get(key)

        if history is None:
            skipped += 1
            continue

        if len(history) < MIN_HISTORY_RECORDS:
            skipped += 1
            continue

        valid_group = group.dropna(
            subset=["Target_Date", "Target"]
        ).copy()

        if valid_group.empty:
            skipped += 1
            continue

        # Predict once per unique target date.
        unique_dates = (
            valid_group["Target_Date"]
            .drop_duplicates()
            .sort_values()
        )

        predicted = forecast_series(
            history,
            unique_dates
        )

        if predicted is None:
            failed += 1
            continue

        date_predictions = pd.DataFrame({
            "Target_Date": unique_dates.to_numpy(),
            "ARIMA_Prediction": predicted
        })

        valid_group = valid_group.merge(
            date_predictions,
            on="Target_Date",
            how="left"
        )

        valid_group = valid_group.dropna(
            subset=["ARIMA_Prediction", "Target"]
        )

        if not valid_group.empty:

            predictions.append(
                valid_group[
                    SERIES_KEYS
                    + [
                        "Arrival_Date",
                        "Target_Date",
                        "Target",
                        "Modal_Price",
                        "ARIMA_Prediction"
                    ]
                ]
            )

            successful += 1

        else:
            skipped += 1

        if index % 100 == 0:

            print(
                f"Processed {index:,}/{total_series:,} "
                f"| Successful: {successful:,} "
                f"| Skipped: {skipped:,} "
                f"| Failed: {failed:,}"
            )

    # ========================================================
    # SAVE PREDICTIONS
    # ========================================================

    if not predictions:

        print("\nNo valid ARIMA predictions generated.")

        print(f"Successful: {successful}")
        print(f"Skipped: {skipped}")
        print(f"Failed: {failed}")

        return None

    results = pd.concat(
        predictions,
        ignore_index=True
    )

    metrics = calculate_metrics(
        results["Target"],
        results["ARIMA_Prediction"]
    )

    baseline_metrics = calculate_metrics(
        results["Target"],
        results["Modal_Price"]
    )

    output_path = (
        REPORT_DIR
        / f"arima_{horizon}_day_predictions.parquet"
    )

    results.to_parquet(
        output_path,
        index=False
    )

    elapsed_time = time.time() - start_time

    report = {
        "model": "ARIMA",
        "horizon_days": horizon,
        "prediction_records": len(results),
        "successful_series": successful,
        "skipped_series": skipped,
        "failed_series": failed,
        "training_time_seconds": round(elapsed_time, 2),
        "metrics": metrics,
        "persistence_baseline": baseline_metrics,
        "configuration": {
            "order": list(ARIMA_ORDER),
            "minimum_history_records": MIN_HISTORY_RECORDS
        }
    }

    report_path = (
        REPORT_DIR
        / f"arima_{horizon}_day_report.json"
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

    # ========================================================
    # PRINT RESULTS
    # ========================================================

    print("\nARIMA TEST PERFORMANCE")
    print("-" * 45)

    for metric, value in metrics.items():
        print(f"{metric}: {value}")

    print("\nPERSISTENCE BASELINE")
    print("-" * 45)

    for metric, value in baseline_metrics.items():
        print(f"{metric}: {value}")

    print("\nSERIES SUMMARY")
    print(f"Successful: {successful}")
    print(f"Skipped: {skipped}")
    print(f"Failed: {failed}")

    print(f"\nPrediction records: {len(results):,}")
    print(f"Training time: {elapsed_time:.2f} seconds")

    print(f"Predictions saved: {output_path}")
    print(f"Report saved: {report_path}")

    return report


# ============================================================
# MAIN
# ============================================================

def main():

    all_reports = []

    for horizon in HORIZONS:

        try:

            report = run_horizon(horizon)

            if report is not None:
                all_reports.append(report)

        except Exception as error:

            print(
                f"\nHorizon {horizon} failed: "
                f"{type(error).__name__}: {error}"
            )

    summary_path = REPORT_DIR / "arima_summary.json"

    with open(
        summary_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_reports,
            file,
            indent=4
        )

    print("\n" + "=" * 60)
    print("ARIMA TRAINING PROCESS FINISHED")
    print("=" * 60)

    print(f"Successful horizons: {len(all_reports)}")
    print(f"Summary saved: {summary_path}")


if __name__ == "__main__":
    main()
