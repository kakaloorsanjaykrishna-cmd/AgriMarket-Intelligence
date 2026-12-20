
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

REPORT_DIR = BASE_DIR / "reports" / "model_evaluation"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

HORIZONS = [7, 15, 30]

SERIES_KEYS = [
    "State",
    "District",
    "Market",
    "Commodity_Group"
]

MATCH_KEYS = SERIES_KEYS + [
    "Forecast_Origin_Date",
    "Target_Date"
]

MODEL_FILES = {
    "XGBOOST": {
        "filename": "xgboost_{horizon}_day_predictions.parquet",
        "origin_column": "Forecast_Origin_Date",
        "actual_column": "Actual_Price",
        "prediction_column": "Predicted_Price",
        "baseline_column": "Baseline_Price"
    },
    "PROPHET": {
        "filename": "prophet_{horizon}_day_predictions.parquet",
        "origin_column": "Arrival_Date",
        "actual_column": "Actual_Price",
        "prediction_column": "Predicted_Price",
        "baseline_column": "Baseline_Price"
    },
    "ARIMA": {
        "filename": "arima_{horizon}_day_predictions.parquet",
        "origin_column": "Arrival_Date",
        "actual_column": "Target",
        "prediction_column": "ARIMA_Prediction",
        "baseline_column": "Modal_Price"
    }
}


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
        "MAE": round(float(mae), 4),
        "RMSE": round(float(rmse), 4),
        "MAPE": round(float(mape), 4) if mape is not None else None,
        "sMAPE": round(float(smape), 4) if smape is not None else None,
        "Records": int(len(actual))
    }


# ============================================================
# LOAD AND NORMALIZE PREDICTIONS
# ============================================================

def load_model_predictions(model_name, config, horizon):

    filename = config["filename"].format(
        horizon=horizon
    )

    path = REPORT_DIR / filename

    if not path.exists():
        print(f"{model_name}: prediction file not found")
        return None

    df = pd.read_parquet(path)

    origin_column = config["origin_column"]

    required_columns = (
        SERIES_KEYS
        + [
            origin_column,
            "Target_Date",
            config["actual_column"],
            config["prediction_column"],
            config["baseline_column"]
        ]
    )

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        print(
            f"{model_name}: missing columns {missing}"
        )
        return None

    # Standardize column names.
    df = df.rename(
        columns={
            origin_column: "Forecast_Origin_Date",
            config["actual_column"]: "Actual_Price",
            config["prediction_column"]: "Predicted_Price",
            config["baseline_column"]: "Baseline_Price"
        }
    )

    df["Forecast_Origin_Date"] = pd.to_datetime(
        df["Forecast_Origin_Date"],
        errors="coerce"
    )

    df["Target_Date"] = pd.to_datetime(
        df["Target_Date"],
        errors="coerce"
    )

    for column in [
        "Actual_Price",
        "Predicted_Price",
        "Baseline_Price"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.dropna(
        subset=MATCH_KEYS + [
            "Actual_Price",
            "Predicted_Price",
            "Baseline_Price"
        ]
    )

    # Keep one record per forecast origin and target.
    duplicate_count = int(
        df.duplicated(MATCH_KEYS).sum()
    )

    if duplicate_count:
        print(
            f"{model_name}: resolving {duplicate_count:,} "
            "duplicate forecast keys"
        )

        df = (
            df.groupby(
                MATCH_KEYS,
                as_index=False,
                dropna=False
            )
            .agg({
                "Actual_Price": "mean",
                "Predicted_Price": "mean",
                "Baseline_Price": "mean"
            })
        )

    output = df[
        MATCH_KEYS
        + [
            "Actual_Price",
            "Predicted_Price",
            "Baseline_Price"
        ]
    ].copy()

    print(
        f"{model_name}: loaded {len(output):,} predictions"
    )

    return output


# ============================================================
# ALIGN COMMON RECORDS
# ============================================================

def align_predictions(model_data):

    if len(model_data) < 2:
        print(
            "At least two prediction models are required "
            "for a model comparison."
        )
        return None, None

    model_names = list(model_data.keys())

    # Start with the first model.
    common = model_data[model_names[0]].copy()

    common = common.rename(
        columns={
            "Actual_Price": f"Actual_{model_names[0]}",
            "Baseline_Price": f"Baseline_{model_names[0]}",
            "Predicted_Price": f"Prediction_{model_names[0]}"
        }
    )

    # Inner joins ensure every model uses identical records.
    for model_name in model_names[1:]:

        current = model_data[model_name].rename(
            columns={
                "Actual_Price": f"Actual_{model_name}",
                "Baseline_Price": f"Baseline_{model_name}",
                "Predicted_Price": f"Prediction_{model_name}"
            }
        )

        common = common.merge(
            current,
            on=MATCH_KEYS,
            how="inner",
            validate="one_to_one"
        )

    if common.empty:
        print("No common forecast records across models.")
        return None, None

    # Check that actual and baseline values agree across models.
    actual_columns = [
        f"Actual_{name}" for name in model_names
    ]

    baseline_columns = [
        f"Baseline_{name}" for name in model_names
    ]

    actual_values = common[actual_columns].to_numpy(dtype=float)

    baseline_values = common[baseline_columns].to_numpy(dtype=float)

    actual_consistent = np.all(
        np.isclose(
            actual_values,
            actual_values[:, [0]],
            rtol=1e-6,
            atol=1e-6
        ),
        axis=1
    )

    baseline_consistent = np.all(
        np.isclose(
            baseline_values,
            baseline_values[:, [0]],
            rtol=1e-6,
            atol=1e-6
        ),
        axis=1
    )

    consistent = actual_consistent & baseline_consistent

    removed = int((~consistent).sum())

    if removed:
        print(
            f"Removed {removed:,} records with inconsistent "
            "actual or baseline prices."
        )

    common = common.loc[consistent].copy()

    if common.empty:
        print("No consistent common records remain.")
        return None, None

    actual = common[f"Actual_{model_names[0]}"].to_numpy()

    baseline = common[f"Baseline_{model_names[0]}"].to_numpy()

    return common, {
        "models": model_names,
        "actual": actual,
        "baseline": baseline
    }


# ============================================================
# EVALUATE ONE HORIZON
# ============================================================

def evaluate_horizon(horizon):

    print("\n" + "=" * 65)
    print(f"MODEL COMPARISON - {horizon} DAY FORECAST")
    print("=" * 65)

    model_data = {}

    for model_name, config in MODEL_FILES.items():

        predictions = load_model_predictions(
            model_name,
            config,
            horizon
        )

        if predictions is not None and not predictions.empty:
            model_data[model_name] = predictions

    common, reference = align_predictions(model_data)

    if common is None:
        return []

    print(
        f"\nCommon records used for comparison: "
        f"{len(common):,}"
    )

    actual = reference["actual"]
    baseline = reference["baseline"]

    results = []

    # Evaluate each predictive model on identical records.
    for model_name in reference["models"]:

        prediction = common[
            f"Prediction_{model_name}"
        ].to_numpy()

        metrics = calculate_metrics(
            actual,
            prediction
        )

        if metrics is None:
            continue

        row = {
            "Horizon_Days": horizon,
            "Model": model_name,
            "Evaluation_Type": "Predictive_Model",
            **metrics
        }

        results.append(row)

    # Evaluate persistence baseline on the same records.
    baseline_metrics = calculate_metrics(
        actual,
        baseline
    )

    if baseline_metrics:

        results.append({
            "Horizon_Days": horizon,
            "Model": "PERSISTENCE_BASELINE",
            "Evaluation_Type": "Baseline",
            **baseline_metrics
        })

    result_df = pd.DataFrame(results)

    result_df = result_df.sort_values("MAE")

    print("\nPERFORMANCE RESULTS")
    print("-" * 65)

    print(
        result_df[
            [
                "Model",
                "MAE",
                "RMSE",
                "MAPE",
                "sMAPE",
                "Records"
            ]
        ].to_string(index=False)
    )

    # Save aligned predictions for reproducibility.
    aligned_path = (
        REPORT_DIR
        / f"aligned_predictions_{horizon}_day.parquet"
    )

    common.to_parquet(
        aligned_path,
        index=False
    )

    print(f"\nAligned predictions saved: {aligned_path}")

    return results


# ============================================================
# MAIN COMPARISON
# ============================================================

def evaluate_all():

    all_results = []

    for horizon in HORIZONS:

        try:

            results = evaluate_horizon(horizon)

            all_results.extend(results)

        except Exception as error:

            print(
                f"\nComparison failed for {horizon} days: "
                f"{type(error).__name__}: {error}"
            )

    if not all_results:

        print("\nNo model comparison results generated.")
        return

    comparison_df = pd.DataFrame(all_results)

    # Save CSV.
    csv_path = REPORT_DIR / "model_comparison.csv"

    comparison_df.to_csv(
        csv_path,
        index=False
    )

    # Save JSON.
    json_path = REPORT_DIR / "model_comparison.json"

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            comparison_df.to_dict(orient="records"),
            file,
            indent=4,
            allow_nan=False
        )

    # Find best predictive model per horizon.
    predictive_df = comparison_df[
        comparison_df["Evaluation_Type"] == "Predictive_Model"
    ]

    best_models = []

    for horizon in HORIZONS:

        horizon_df = predictive_df[
            predictive_df["Horizon_Days"] == horizon
        ]

        if horizon_df.empty:
            continue

        best = horizon_df.sort_values("MAE").iloc[0]

        baseline_df = comparison_df[
            (comparison_df["Horizon_Days"] == horizon)
            & (comparison_df["Model"] == "PERSISTENCE_BASELINE")
        ]

        baseline_mae = (
            float(baseline_df.iloc[0]["MAE"])
            if not baseline_df.empty
            else None
        )

        best_models.append({
            "Horizon_Days": int(horizon),
            "Best_Model": best["Model"],
            "Best_MAE": float(best["MAE"]),
            "Best_RMSE": float(best["RMSE"]),
            "Baseline_MAE": baseline_mae,
            "Beats_Baseline": (
                bool(best["MAE"] < baseline_mae)
                if baseline_mae is not None
                else None
            ),
            "Records": int(best["Records"])
        })

    best_path = (
        REPORT_DIR / "best_model_by_horizon.json"
    )

    with open(
        best_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            best_models,
            file,
            indent=4
        )

    print("\n" + "=" * 65)
    print("BEST PREDICTIVE MODEL BY HORIZON")
    print("=" * 65)

    if best_models:
        print(
            pd.DataFrame(best_models).to_string(index=False)
        )

    print("\nCOMPARISON COMPLETED")
    print(f"CSV: {csv_path}")
    print(f"JSON: {json_path}")
    print(f"Best models: {best_path}")


if __name__ == "__main__":
    evaluate_all()
