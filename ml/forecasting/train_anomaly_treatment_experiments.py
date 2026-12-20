
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd
import xgboost as xgb

from sklearn.metrics import mean_absolute_error, mean_squared_error


# ============================================================
# AGRIMARKET INTELLIGENCE
# ANOMALY TREATMENT - CONTROLLED XGBOOST EXPERIMENT
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

EXPERIMENT_DATA_DIR = (
    BASE_DIR / "data" / "processed" / "experiments"
    / "anomaly_treatment"
)

MODEL_DIR = (
    BASE_DIR / "models" / "xgboost" / "anomaly_treatment"
)

REPORT_DIR = (
    BASE_DIR / "reports" / "model_evaluation"
    / "anomaly_treatment"
)

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

HORIZONS = [7, 15, 30]

EXPERIMENTS = {
    "A_original": "Original training data",
    "B_exclude_36_high": "Exclude 36 high-concern candidates",
    "C_exclude_93_review_high": "Exclude 93 review/high candidates",
}

CATEGORICAL_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

TARGET_COLUMN = "Target"

DATE_COLUMNS = [
    "Arrival_Date",
    "Target_Date_7_Day",
    "Target_Date_15_Day",
    "Target_Date_30_Day",
]

EXCLUDED_FEATURES = [
    "Is_Potential_Outlier",
]

RANDOM_SEED = 42
VALIDATION_RATIO = 0.10


# ============================================================
# 1. LOAD DATA
# ============================================================

def load_experiment_data(experiment, horizon):

    folder = (
        EXPERIMENT_DATA_DIR
        / experiment
        / f"{horizon}_day"
    )

    train_path = folder / "train.parquet"

    test_path = (
        folder / "evaluation" / "test_common.parquet"
    )

    if not train_path.exists():
        raise FileNotFoundError(train_path)

    if not test_path.exists():
        raise FileNotFoundError(test_path)

    train_df = pd.read_parquet(train_path)
    test_df = pd.read_parquet(test_path)

    target_date_column = f"Target_Date_{horizon}_Day"

    required_columns = [
        "Arrival_Date",
        target_date_column,
        TARGET_COLUMN,
        "Modal_Price",
        *CATEGORICAL_COLUMNS,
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

    for df in (train_df, test_df):

        df["Arrival_Date"] = pd.to_datetime(
            df["Arrival_Date"],
            errors="coerce"
        )

        df[target_date_column] = pd.to_datetime(
            df[target_date_column],
            errors="coerce"
        )

    if train_df[required_columns].isna().any().any():
        raise ValueError(
            f"{experiment}: missing required training values."
        )

    if test_df[required_columns].isna().any().any():
        raise ValueError(
            f"{experiment}: missing required test values."
        )

    print(f"Training records: {len(train_df):,}")
    print(f"Common test records: {len(test_df):,}")

    return train_df, test_df


# ============================================================
# 2. COMMON CHRONOLOGICAL VALIDATION BOUNDARY
# ============================================================

def get_common_validation_boundary(horizon):

    original_path = (
        EXPERIMENT_DATA_DIR
        / "A_original"
        / f"{horizon}_day"
        / "train.parquet"
    )

    original_df = pd.read_parquet(
        original_path,
        columns=["Arrival_Date"]
    )

    dates = pd.to_datetime(
        original_df["Arrival_Date"],
        errors="coerce"
    ).dropna().drop_duplicates().sort_values()

    if len(dates) < 10:
        raise ValueError(
            f"Not enough dates for {horizon}-day validation."
        )

    validation_index = int(
        len(dates) * (1 - VALIDATION_RATIO)
    )

    validation_index = min(
        max(validation_index, 1),
        len(dates) - 1
    )

    boundary = pd.Timestamp(
        dates.iloc[validation_index]
    )

    return boundary


def create_validation_split(
    train_df,
    horizon,
    validation_start
):

    target_date_column = f"Target_Date_{horizon}_Day"

    train_df = train_df.sort_values(
        "Arrival_Date"
    ).copy()

    fit_df = train_df[
        (train_df["Arrival_Date"] < validation_start)
        & (train_df[target_date_column] < validation_start)
    ].copy()

    val_df = train_df[
        train_df["Arrival_Date"] >= validation_start
    ].copy()

    if fit_df.empty or val_df.empty:
        raise ValueError(
            "Training or validation dataset is empty. "
            f"Boundary: {validation_start}"
        )

    return fit_df, val_df


# ============================================================
# 3. PREPARE FEATURES
# ============================================================

def prepare_features(
    reference_df,
    other_df,
    feature_columns=None
):

    excluded_columns = {
        TARGET_COLUMN,
        *DATE_COLUMNS,
        *EXCLUDED_FEATURES,
    }

    if feature_columns is None:

        feature_columns = [
            column
            for column in reference_df.columns
            if column not in excluded_columns
        ]

    missing_columns = [
        column
        for column in feature_columns
        if column not in other_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing feature columns: {missing_columns}"
        )

    X_reference = reference_df[
        feature_columns
    ].copy()

    X_other = other_df[
        feature_columns
    ].copy()

    # Learn categorical vocabulary only from reference data.
    for column in CATEGORICAL_COLUMNS:

        if column not in feature_columns:
            raise ValueError(
                f"Missing categorical feature: {column}"
            )

        categories = pd.Index(
            X_reference[column]
            .astype("string")
            .dropna()
            .unique()
        )

        X_reference[column] = pd.Categorical(
            X_reference[column].astype("string"),
            categories=categories
        )

        X_other[column] = pd.Categorical(
            X_other[column].astype("string"),
            categories=categories
        )

    # Convert Boolean columns to integers.
    for column in X_reference.columns:

        if pd.api.types.is_bool_dtype(
            X_reference[column]
        ):

            X_reference[column] = (
                X_reference[column].astype("int8")
            )

            X_other[column] = (
                X_other[column].astype("int8")
            )

    # Convert other features to numeric.
    for column in X_reference.columns:

        if column not in CATEGORICAL_COLUMNS:

            X_reference[column] = pd.to_numeric(
                X_reference[column],
                errors="coerce"
            )

            X_other[column] = pd.to_numeric(
                X_other[column],
                errors="coerce"
            )

    X_reference = X_reference.replace(
        [np.inf, -np.inf],
        np.nan
    )

    X_other = X_other.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return X_reference, X_other, feature_columns


# ============================================================
# 4. EVALUATION METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype="float64")
    predicted = np.asarray(predicted, dtype="float64")

    valid = (
        np.isfinite(actual)
        & np.isfinite(predicted)
    )

    actual = actual[valid]
    predicted = predicted[valid]

    if len(actual) == 0:
        raise ValueError(
            "No valid observations for evaluation."
        )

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

    nonzero_actual = actual != 0

    if nonzero_actual.any():

        mape = np.mean(
            np.abs(
                (
                    actual[nonzero_actual]
                    - predicted[nonzero_actual]
                )
                / actual[nonzero_actual]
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
        "Records": int(len(actual)),
    }


# ============================================================
# 5. BUILD XGBOOST MODEL
# ============================================================

def build_model(
    n_estimators=500,
    early_stopping=False
):

    parameters = {
        "objective": "reg:squarederror",
        "n_estimators": n_estimators,
        "learning_rate": 0.05,
        "max_depth": 8,
        "min_child_weight": 5,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "reg_alpha": 0.1,
        "reg_lambda": 1.0,
        "tree_method": "hist",
        "enable_categorical": True,
        "n_jobs": -1,
        "random_state": RANDOM_SEED,
        "eval_metric": "rmse",
    }

    if early_stopping:
        parameters["early_stopping_rounds"] = 30

    return xgb.XGBRegressor(**parameters)


# ============================================================
# 6. VERIFY COMMON TEST SET
# ============================================================

def verify_common_test_sets(horizon, test_dfs):

    keys = [
        "State",
        "District",
        "Market",
        "Commodity_Group",
        "Arrival_Date",
    ]

    reference = test_dfs["A_original"].copy()

    reference["Arrival_Date"] = pd.to_datetime(
        reference["Arrival_Date"]
    ).dt.normalize()

    if reference.duplicated(keys).any():
        raise ValueError(
            "Duplicate keys found in A common test set."
        )

    reference_index = pd.MultiIndex.from_frame(
        reference[keys]
    )

    for experiment in [
        "B_exclude_36_high",
        "C_exclude_93_review_high",
    ]:

        current = test_dfs[experiment].copy()

        current["Arrival_Date"] = pd.to_datetime(
            current["Arrival_Date"]
        ).dt.normalize()

        current_index = pd.MultiIndex.from_frame(
            current[keys]
        )

        if not reference_index.difference(
            current_index
        ).empty:

            raise ValueError(
                f"{experiment} does not have the same "
                f"common test records for {horizon}-day."
            )

        if not current_index.difference(
            reference_index
        ).empty:

            raise ValueError(
                f"{experiment} contains additional "
                f"test records for {horizon}-day."
            )

    print("Common test-set verification: PASSED")


# ============================================================
# 7. TRAIN ONE EXPERIMENT
# ============================================================

def run_experiment(
    experiment,
    experiment_description,
    horizon,
    train_df,
    test_df,
    validation_start
):

    print("\n" + "=" * 75)
    print(
        f"{experiment} | {horizon}-DAY XGBOOST"
    )
    print("=" * 75)

    start_time = time.time()

    target_date_column = (
        f"Target_Date_{horizon}_Day"
    )

    y_train = train_df[
        TARGET_COLUMN
    ].astype("float32")

    y_test = test_df[
        TARGET_COLUMN
    ].astype("float32")

    # Shared validation boundary across A, B and C.
    fit_df, val_df = create_validation_split(
        train_df,
        horizon,
        validation_start
    )

    y_fit = fit_df[
        TARGET_COLUMN
    ].astype("float32")

    y_val = val_df[
        TARGET_COLUMN
    ].astype("float32")

    print(f"\nTraining records: {len(train_df):,}")
    print(f"Model-fit records: {len(fit_df):,}")
    print(f"Validation records: {len(val_df):,}")
    print(f"Common test records: {len(test_df):,}")
    print(f"Validation boundary: {validation_start.date()}")

    # --------------------------------------------------------
    # VALIDATION FEATURES
    # --------------------------------------------------------

    X_fit, X_val, feature_columns = prepare_features(
        fit_df,
        val_df
    )

    if "Is_Potential_Outlier" in feature_columns:
        raise RuntimeError(
            "Is_Potential_Outlier must not be used."
        )

    # --------------------------------------------------------
    # VALIDATION TRAINING
    # --------------------------------------------------------

    print("\nTraining validation model...")

    validation_model = build_model(
        n_estimators=500,
        early_stopping=True
    )

    validation_model.fit(
        X_fit,
        y_fit,
        eval_set=[
            (X_val, y_val)
        ],
        verbose=False
    )

    best_iteration = getattr(
        validation_model,
        "best_iteration",
        499
    )

    selected_estimators = (
        int(best_iteration) + 1
    )

    print(
        f"Best iteration: {best_iteration}"
    )

    print(
        f"Selected estimators: {selected_estimators}"
    )

    # --------------------------------------------------------
    # FINAL MODEL TRAINING
    # --------------------------------------------------------

    print(
        "\nTraining final model on all experiment "
        "training records..."
    )

    X_full_train, X_test, _ = prepare_features(
        train_df,
        test_df,
        feature_columns
    )

    final_model = build_model(
        n_estimators=selected_estimators,
        early_stopping=False
    )

    final_model.fit(
        X_full_train,
        y_train,
        verbose=False
    )

    print("Final model trained successfully.")

    # --------------------------------------------------------
    # PREDICTIONS
    # --------------------------------------------------------

    predictions = final_model.predict(X_test)

    baseline_predictions = test_df[
        "Modal_Price"
    ].to_numpy(dtype="float32")

    actual_values = y_test.to_numpy()

    # --------------------------------------------------------
    # METRICS
    # --------------------------------------------------------

    model_metrics = calculate_metrics(
        actual_values,
        predictions
    )

    baseline_metrics = calculate_metrics(
        actual_values,
        baseline_predictions
    )

    improvement_percent = (
        1 - (
            model_metrics["MAE"]
            / baseline_metrics["MAE"]
        )
    ) * 100

    print("\nXGBOOST PERFORMANCE")

    for metric, value in model_metrics.items():
        print(f"{metric}: {value:.4f}")

    print("\nPERSISTENCE BASELINE")

    for metric, value in baseline_metrics.items():
        print(f"{metric}: {value:.4f}")

    print(
        f"\nMAE improvement over baseline: "
        f"{improvement_percent:.2f}%"
    )

    if improvement_percent > 0:
        print("XGBOOST BEATS BASELINE.")
    else:
        print("XGBOOST DOES NOT BEAT BASELINE.")

    # --------------------------------------------------------
    # OUTPUT DIRECTORIES
    # --------------------------------------------------------

    model_output_dir = (
        MODEL_DIR / experiment / f"{horizon}_day"
    )

    report_output_dir = (
        REPORT_DIR / experiment / f"{horizon}_day"
    )

    model_output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    report_output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # SAVE MODEL
    # --------------------------------------------------------

    model_path = (
        model_output_dir / "model.json"
    )

    final_model.save_model(model_path)

    # --------------------------------------------------------
    # FEATURE IMPORTANCE
    # --------------------------------------------------------

    importance = pd.DataFrame({
        "Feature": feature_columns,
        "Importance": final_model.feature_importances_,
    }).sort_values(
        "Importance",
        ascending=False
    )

    importance_path = (
        report_output_dir / "feature_importance.csv"
    )

    importance.to_csv(
        importance_path,
        index=False
    )

    # --------------------------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------------------------

    prediction_results = pd.DataFrame({

        "Experiment": experiment,

        "Horizon_Days": horizon,

        "Forecast_Origin_Date": (
            test_df["Arrival_Date"].to_numpy()
        ),

        "Target_Date": (
            test_df[target_date_column].to_numpy()
        ),

        "State": test_df["State"].to_numpy(),

        "District": test_df["District"].to_numpy(),

        "Market": test_df["Market"].to_numpy(),

        "Commodity_Group": (
            test_df["Commodity_Group"].to_numpy()
        ),

        "Actual_Price": actual_values,

        "Predicted_Price": predictions,

        "Baseline_Price": baseline_predictions,
    })

    prediction_path = (
        report_output_dir / "predictions.parquet"
    )

    prediction_results.to_parquet(
        prediction_path,
        index=False
    )

    # --------------------------------------------------------
    # COMMODITY-LEVEL EVALUATION
    # --------------------------------------------------------

    commodity_results = []

    for commodity, group in prediction_results.groupby(
        "Commodity_Group"
    ):

        actual = group[
            "Actual_Price"
        ].to_numpy()

        predicted = group[
            "Predicted_Price"
        ].to_numpy()

        baseline = group[
            "Baseline_Price"
        ].to_numpy()

        model_result = calculate_metrics(
            actual,
            predicted
        )

        baseline_result = calculate_metrics(
            actual,
            baseline
        )

        commodity_improvement = (
            1 - (
                model_result["MAE"]
                / baseline_result["MAE"]
            )
        ) * 100

        commodity_results.append({

            "Commodity": commodity,

            "Records": len(group),

            "XGBoost_MAE": model_result["MAE"],

            "Baseline_MAE": baseline_result["MAE"],

            "XGBoost_RMSE": model_result["RMSE"],

            "Baseline_RMSE": baseline_result["RMSE"],

            "Improvement_Percent": commodity_improvement,
        })

    commodity_report = pd.DataFrame(
        commodity_results
    )

    commodity_path = (
        report_output_dir / "by_commodity.csv"
    )

    commodity_report.to_csv(
        commodity_path,
        index=False
    )

    print("\nCOMMODITY-LEVEL RESULTS")

    print(
        commodity_report.round(2).to_string(index=False)
    )

    # --------------------------------------------------------
    # SAVE EXPERIMENT REPORT
    # --------------------------------------------------------

    elapsed = time.time() - start_time

    result = {

        "experiment": experiment,

        "description": experiment_description,

        "horizon_days": horizon,

        "training_records": len(train_df),

        "model_fit_records": len(fit_df),

        "validation_records": len(val_df),

        "testing_records": len(test_df),

        "validation_start_date": str(
            validation_start.date()
        ),

        "feature_count": len(feature_columns),

        "feature_columns": feature_columns,

        "excluded_features": EXCLUDED_FEATURES,

        "best_iteration": int(best_iteration),

        "selected_estimators": selected_estimators,

        "xgboost_metrics": model_metrics,

        "baseline_metrics": baseline_metrics,

        "improvement_over_baseline_percent": float(
            improvement_percent
        ),

        "beats_baseline": bool(
            improvement_percent > 0
        ),

        "training_time_seconds": round(
            elapsed,
            2
        ),

        "model_path": str(model_path),

        "prediction_path": str(prediction_path),

        "feature_importance_path": str(
            importance_path
        ),

        "commodity_report_path": str(
            commodity_path
        ),
    }

    report_path = (
        report_output_dir / "training_report.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            allow_nan=True
        )

    print(f"\nTraining time: {elapsed:.2f} seconds")

    print("\nTOP 10 IMPORTANT FEATURES")

    print(
        importance.head(10).to_string(index=False)
    )

    return result


# ============================================================
# 8. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 75)
    print("AGRIMARKET INTELLIGENCE")
    print("CONTROLLED ANOMALY TREATMENT EXPERIMENT")
    print("=" * 75)

    print(f"XGBoost version: {xgb.__version__}")

    print("\nExperiments:")

    for name, description in EXPERIMENTS.items():
        print(f"{name}: {description}")

    all_results = []

    # One shared validation boundary per horizon.
    validation_boundaries = {}

    for horizon in HORIZONS:

        print("\n" + "#" * 75)
        print(f"PREPARING {horizon}-DAY EXPERIMENTS")
        print("#" * 75)

        validation_start = get_common_validation_boundary(
            horizon
        )

        validation_boundaries[horizon] = str(
            validation_start.date()
        )

        print(
            f"Shared validation boundary: "
            f"{validation_start.date()}"
        )

        # Load all three datasets first.
        loaded_data = {}
        test_dfs = {}

        for experiment in EXPERIMENTS:

            train_df, test_df = load_experiment_data(
                experiment,
                horizon
            )

            loaded_data[experiment] = (
                train_df,
                test_df
            )

            test_dfs[experiment] = test_df

        # Verify identical evaluation populations.
        verify_common_test_sets(
            horizon,
            test_dfs
        )

        # Train all three models.
        for experiment, description in EXPERIMENTS.items():

            train_df, test_df = loaded_data[experiment]

            result = run_experiment(
                experiment=experiment,
                experiment_description=description,
                horizon=horizon,
                train_df=train_df,
                test_df=test_df,
                validation_start=validation_start
            )

            all_results.append(result)

    # --------------------------------------------------------
    # FINAL COMPARISON
    # --------------------------------------------------------

    comparison_rows = []

    for result in all_results:

        comparison_rows.append({

            "Experiment": result["experiment"],

            "Horizon_Days": result["horizon_days"],

            "Training_Records": result["training_records"],

            "Testing_Records": result["testing_records"],

            "XGBoost_MAE": result[
                "xgboost_metrics"
            ]["MAE"],

            "Baseline_MAE": result[
                "baseline_metrics"
            ]["MAE"],

            "XGBoost_RMSE": result[
                "xgboost_metrics"
            ]["RMSE"],

            "Baseline_RMSE": result[
                "baseline_metrics"
            ]["RMSE"],

            "XGBoost_MAPE": result[
                "xgboost_metrics"
            ]["MAPE_Percent"],

            "Baseline_MAPE": result[
                "baseline_metrics"
            ]["MAPE_Percent"],

            "XGBoost_sMAPE": result[
                "xgboost_metrics"
            ]["sMAPE_Percent"],

            "Baseline_sMAPE": result[
                "baseline_metrics"
            ]["sMAPE_Percent"],

            "Improvement_Percent": result[
                "improvement_over_baseline_percent"
            ],

            "Beats_Baseline": result[
                "beats_baseline"
            ],

            "Training_Time_Seconds": result[
                "training_time_seconds"
            ],
        })

    comparison_df = pd.DataFrame(
        comparison_rows
    )

    comparison_path = (
        REPORT_DIR / "anomaly_treatment_comparison.csv"
    )

    comparison_df.to_csv(
        comparison_path,
        index=False
    )

    json_path = (
        REPORT_DIR / "anomaly_treatment_comparison.json"
    )

    final_report = {
        "experiment": "Controlled anomaly treatment",
        "xgboost_version": xgb.__version__,
        "validation_boundaries": validation_boundaries,
        "experiments": all_results,
    }

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_report,
            file,
            indent=4,
            allow_nan=True
        )

    # --------------------------------------------------------
    # DISPLAY COMPARISON
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("FINAL ANOMALY TREATMENT COMPARISON")
    print("=" * 75)

    print(
        comparison_df.round(3).to_string(index=False)
    )

    print("\nReports saved:")
    print(comparison_path)
    print(json_path)

    print("\n" + "=" * 75)
    print("ALL 9 ANOMALY TREATMENT MODELS COMPLETED")
    print("=" * 75)


if __name__ == "__main__":
    main()
