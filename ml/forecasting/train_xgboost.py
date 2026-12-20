
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd
import xgboost as xgb

from sklearn.metrics import mean_absolute_error, mean_squared_error


# ============================================================
# AGRIMARKET INTELLIGENCE
# XGBOOST TRAINING - NO OUTLIER FLAG EXPERIMENT
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = BASE_DIR / "data" / "processed" / "training"
MODEL_DIR = BASE_DIR / "models" / "xgboost"
REPORT_DIR = BASE_DIR / "reports" / "model_evaluation"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

HORIZONS = [7, 15, 30]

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

# Exclude the outlier flag because its historical values
# were calculated using full-year price distributions.
EXCLUDED_FEATURES = [
    "Is_Potential_Outlier",
]

RANDOM_SEED = 42
VALIDATION_RATIO = 0.10


# ============================================================
# 1. LOAD DATA
# ============================================================

def load_data(horizon):

    folder = DATA_DIR / f"{horizon}_day"

    train_path = folder / "train.parquet"
    test_path = folder / "test.parquet"

    if not train_path.exists() or not test_path.exists():
        raise FileNotFoundError(
            f"Training data not found for {horizon}-day horizon. "
            "Run prepare_training_data.py first."
        )

    train_df = pd.read_parquet(train_path)
    test_df = pd.read_parquet(test_path)

    for df in (train_df, test_df):
        df["Arrival_Date"] = pd.to_datetime(
            df["Arrival_Date"],
            errors="coerce"
        )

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
                f"Missing testing column: {column}"
            )

    if train_df[required_columns].isna().any().any():
        raise ValueError(
            "Training dataset contains missing required values."
        )

    if test_df[required_columns].isna().any().any():
        raise ValueError(
            "Testing dataset contains missing required values."
        )

    print(f"Training records: {len(train_df):,}")
    print(f"Testing records:  {len(test_df):,}")

    print(
        "Training date range:",
        train_df["Arrival_Date"].min(),
        "to",
        train_df["Arrival_Date"].max()
    )

    print(
        "Testing date range:",
        test_df["Arrival_Date"].min(),
        "to",
        test_df["Arrival_Date"].max()
    )

    return train_df, test_df


# ============================================================
# 2. PREPARE FEATURES
# ============================================================

def prepare_features(train_df, other_df):

    excluded_columns = {
        TARGET_COLUMN,
        *DATE_COLUMNS,
        *EXCLUDED_FEATURES,
    }

    feature_columns = [
        column
        for column in train_df.columns
        if column not in excluded_columns
    ]

    if not feature_columns:
        raise ValueError("No model features available.")

    X_train = train_df[feature_columns].copy()
    X_other = other_df[feature_columns].copy()

    # Category vocabulary is learned only from training data.
    # Unseen categories in validation/test become missing values.
    for column in CATEGORICAL_COLUMNS:

        if column not in feature_columns:
            raise ValueError(
                f"Missing categorical feature: {column}"
            )

        categories = pd.Index(
            X_train[column]
            .astype("string")
            .dropna()
            .unique()
        )

        X_train[column] = pd.Categorical(
            X_train[column].astype("string"),
            categories=categories,
        )

        X_other[column] = pd.Categorical(
            X_other[column].astype("string"),
            categories=categories,
        )

    # Convert Boolean features to integers.
    for column in X_train.columns:

        if pd.api.types.is_bool_dtype(X_train[column]):
            X_train[column] = X_train[column].astype("int8")
            X_other[column] = X_other[column].astype("int8")

    # Convert remaining features to numeric.
    for column in X_train.columns:

        if column not in CATEGORICAL_COLUMNS:

            X_train[column] = pd.to_numeric(
                X_train[column],
                errors="coerce"
            )

            X_other[column] = pd.to_numeric(
                X_other[column],
                errors="coerce"
            )

    X_train = X_train.replace(
        [np.inf, -np.inf],
        np.nan
    )

    X_other = X_other.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return X_train, X_other, feature_columns


# ============================================================
# 3. CHRONOLOGICAL VALIDATION SPLIT
# ============================================================

def create_validation_split(train_df, horizon):

    train_df = train_df.sort_values(
        "Arrival_Date"
    ).copy()

    unique_dates = np.sort(
        train_df["Arrival_Date"].dropna().unique()
    )

    if len(unique_dates) < 10:
        raise ValueError(
            "Not enough dates for validation split."
        )

    validation_index = int(
        len(unique_dates) * (1 - VALIDATION_RATIO)
    )

    validation_index = min(
        max(validation_index, 1),
        len(unique_dates) - 1
    )

    validation_start = unique_dates[validation_index]

    target_date_column = (
        f"Target_Date_{horizon}_Day"
    )

    # Keep training targets strictly before validation begins.
    fit_df = train_df[
        (train_df["Arrival_Date"] < validation_start)
        & (train_df[target_date_column] < validation_start)
    ].copy()

    # Validation observations start at the validation boundary.
    val_df = train_df[
        train_df["Arrival_Date"] >= validation_start
    ].copy()

    if fit_df.empty or val_df.empty:
        raise ValueError(
            "Training or validation dataset is empty."
        )

    return fit_df, val_df, validation_start


# ============================================================
# 4. EVALUATION METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(
        actual,
        dtype="float64"
    )

    predicted = np.asarray(
        predicted,
        dtype="float64"
    )

    valid = (
        np.isfinite(actual)
        & np.isfinite(predicted)
    )

    actual = actual[valid]
    predicted = predicted[valid]

    if len(actual) == 0:
        raise ValueError(
            "No valid observations available for evaluation."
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
        np.abs(actual)
        + np.abs(predicted)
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
# 6. TRAIN AND EVALUATE ONE HORIZON
# ============================================================

def run_experiment(horizon):

    print("\n" + "=" * 70)
    print(
        f"XGBOOST NO-OUTLIER EXPERIMENT - {horizon}-DAY"
    )
    print("=" * 70)

    start_time = time.time()

    train_df, test_df = load_data(horizon)

    target_date_column = (
        f"Target_Date_{horizon}_Day"
    )

    y_train = train_df[TARGET_COLUMN].astype("float32")
    y_test = test_df[TARGET_COLUMN].astype("float32")

    # Chronological validation.
    fit_df, val_df, validation_start = (
        create_validation_split(
            train_df,
            horizon
        )
    )

    y_fit = fit_df[TARGET_COLUMN].astype("float32")
    y_val = val_df[TARGET_COLUMN].astype("float32")

    print(f"\nModel-fit records: {len(fit_df):,}")
    print(f"Validation records: {len(val_df):,}")
    print(f"Test records: {len(test_df):,}")

    print(
        "Validation start:",
        pd.Timestamp(validation_start)
    )

    # --------------------------------------------------------
    # VALIDATION FEATURE PREPARATION
    # --------------------------------------------------------

    X_fit, X_val, feature_columns = prepare_features(
        fit_df,
        val_df
    )

    print(
        f"\nFeatures used: {len(feature_columns)}"
    )

    print(
        "Excluded features:",
        EXCLUDED_FEATURES
    )

    if "Is_Potential_Outlier" in feature_columns:
        raise RuntimeError(
            "Is_Potential_Outlier must not be used."
        )

    # --------------------------------------------------------
    # TRAIN VALIDATION MODEL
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
        "Best boosting iteration:",
        best_iteration
    )

    print(
        "Selected estimators:",
        selected_estimators
    )

    # --------------------------------------------------------
    # FINAL MODEL TRAINING
    # --------------------------------------------------------

    print(
        "\nTraining final model on all outer training records..."
    )

    X_full_train, X_test, _ = prepare_features(
        train_df,
        test_df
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

    print("\nGenerating test predictions...")

    predictions = final_model.predict(
        X_test
    )

    baseline_predictions = test_df[
        "Modal_Price"
    ].to_numpy(dtype="float32")

    actual_values = y_test.to_numpy()

    # --------------------------------------------------------
    # MODEL EVALUATION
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

    print("\nPERSISTENCE BASELINE PERFORMANCE")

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
    # SAVE MODEL
    # --------------------------------------------------------

    model_path = (
        MODEL_DIR
        / f"xgboost_{horizon}_day_no_outlier.json"
    )

    final_model.save_model(model_path)

    print(f"\nModel saved: {model_path}")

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
        REPORT_DIR
        / f"xgboost_{horizon}_day_no_outlier_feature_importance.csv"
    )

    importance.to_csv(
        importance_path,
        index=False
    )

    # --------------------------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------------------------

    prediction_results = pd.DataFrame({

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
        REPORT_DIR
        / f"xgboost_{horizon}_day_no_outlier_predictions.parquet"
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

        actual = group["Actual_Price"].to_numpy()

        predicted = group["Predicted_Price"].to_numpy()

        baseline = group["Baseline_Price"].to_numpy()

        commodity_model_metrics = calculate_metrics(
            actual,
            predicted
        )

        commodity_baseline_metrics = calculate_metrics(
            actual,
            baseline
        )

        commodity_improvement = (
            1 - (
                commodity_model_metrics["MAE"]
                / commodity_baseline_metrics["MAE"]
            )
        ) * 100

        commodity_results.append({

            "Commodity": commodity,

            "Records": len(group),

            "XGBoost_MAE": (
                commodity_model_metrics["MAE"]
            ),

            "Baseline_MAE": (
                commodity_baseline_metrics["MAE"]
            ),

            "XGBoost_RMSE": (
                commodity_model_metrics["RMSE"]
            ),

            "Improvement_Percent": (
                commodity_improvement
            ),
        })

    commodity_report = pd.DataFrame(
        commodity_results
    )

    commodity_path = (
        REPORT_DIR
        / f"xgboost_{horizon}_day_no_outlier_by_commodity.csv"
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

    results = {

        "experiment": "XGBoost without outlier flag",

        "horizon_days": horizon,

        "excluded_features": EXCLUDED_FEATURES,

        "model_fit_records": len(fit_df),

        "validation_records": len(val_df),

        "training_records": len(train_df),

        "testing_records": len(test_df),

        "validation_start_date": str(
            pd.Timestamp(validation_start)
        ),

        "feature_count": len(feature_columns),

        "feature_columns": feature_columns,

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

    print(
        f"\nTraining time: {elapsed:.2f} seconds"
    )

    print("\nTOP 10 IMPORTANT FEATURES")

    print(
        importance.head(10).to_string(index=False)
    )

    return results


# ============================================================
# 7. MAIN PIPELINE
# ============================================================

def main():

    print("=" * 70)
    print("AGRIMARKET INTELLIGENCE")
    print("XGBOOST - NO OUTLIER FLAG EXPERIMENT")
    print("=" * 70)

    print(
        "XGBoost version:",
        xgb.__version__
    )

    print(
        "Excluded features:",
        EXCLUDED_FEATURES
    )

    all_results = []

    for horizon in HORIZONS:

        result = run_experiment(
            horizon
        )

        all_results.append(result)

    report_path = (
        REPORT_DIR
        / "xgboost_no_outlier_training_report.json"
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

    print("\n" + "=" * 70)
    print("NO-OUTLIER XGBOOST EXPERIMENTS COMPLETED")
    print("=" * 70)

    print(
        f"Report saved: {report_path}"
    )


if __name__ == "__main__":
    main()
