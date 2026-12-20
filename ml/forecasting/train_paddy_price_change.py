
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


warnings.filterwarnings("ignore", category=FutureWarning)

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = (
    BASE_DIR
    / "data"
    / "processed"
    / "experiments"
    / "price_change"
    / "paddy_7_day"
)

OUTPUT_DIR = (
    BASE_DIR
    / "reports"
    / "model_evaluation"
    / "price_change"
    / "paddy_7_day"
)

MODEL_DIR = (
    BASE_DIR
    / "models"
    / "xgboost"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = DATA_DIR / "train.parquet"
TEST_PATH = DATA_DIR / "test.parquet"

VALIDATION_DATE = pd.Timestamp("2019-05-21")

TARGET = "Target_Change"
CURRENT_PRICE = "Modal_Price"
ACTUAL_FUTURE_PRICE = "Target"
DATE_COLUMN = "Arrival_Date"

CATEGORICAL_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

EXCLUDED_COLUMNS = {
    TARGET,
    ACTUAL_FUTURE_PRICE,
    CURRENT_PRICE,
    DATE_COLUMN,
    "Target_Date",
    "Target_Date_7_Day",
    "Target_Date_15_Day",
    "Target_Date_30_Day",
    "Forecast_Origin_Date",
    "Is_Potential_Outlier",
}


# ============================================================
# METRICS
# ============================================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    return {
        "MAE": float(
            mean_absolute_error(actual, predicted)
        ),
        "RMSE": float(
            np.sqrt(mean_squared_error(actual, predicted))
        ),
    }


def direction_accuracy(actual_change, predicted_change):

    actual_sign = np.sign(
        np.asarray(actual_change)
    )

    predicted_sign = np.sign(
        np.asarray(predicted_change)
    )

    return float(
        np.mean(actual_sign == predicted_sign) * 100
    )


# ============================================================
# LOAD DATA
# ============================================================

def load_data():

    print("=" * 75)
    print("PADDY 7-DAY PRICE CHANGE MODEL")
    print("=" * 75)

    if not TRAIN_PATH.exists():
        raise FileNotFoundError(TRAIN_PATH)

    if not TEST_PATH.exists():
        raise FileNotFoundError(TEST_PATH)

    train = pd.read_parquet(TRAIN_PATH)
    test = pd.read_parquet(TEST_PATH)

    required = {
        TARGET,
        ACTUAL_FUTURE_PRICE,
        CURRENT_PRICE,
        DATE_COLUMN,
    }

    for name, df in [
        ("Training", train),
        ("Testing", test),
    ]:

        missing = required - set(df.columns)

        if missing:
            raise ValueError(
                f"{name} dataset missing columns: {missing}"
            )

    train[DATE_COLUMN] = pd.to_datetime(
        train[DATE_COLUMN],
        errors="coerce"
    )

    test[DATE_COLUMN] = pd.to_datetime(
        test[DATE_COLUMN],
        errors="coerce"
    )

    train = train.dropna(
        subset=[
            DATE_COLUMN,
            TARGET,
            CURRENT_PRICE,
            ACTUAL_FUTURE_PRICE,
        ]
    ).copy()

    test = test.dropna(
        subset=[
            DATE_COLUMN,
            TARGET,
            CURRENT_PRICE,
            ACTUAL_FUTURE_PRICE,
        ]
    ).copy()

    print(f"Training records: {len(train):,}")
    print(f"Testing records: {len(test):,}")

    return train, test


# ============================================================
# FEATURE PREPARATION
# ============================================================

def prepare_features(train, test):

    feature_columns = [
        col for col in train.columns
        if col not in EXCLUDED_COLUMNS
        and col != "Commodity_Group"
        and col != "State"
        and col != "District"
        and col != "Market"
    ]

    # Add categorical features explicitly when available.
    for col in CATEGORICAL_COLUMNS:

        if col in train.columns and col not in feature_columns:
            feature_columns.append(col)

    # Keep only columns available in both datasets.
    feature_columns = [
        col for col in feature_columns
        if col in test.columns
    ]

    if not feature_columns:
        raise ValueError("No model features found.")

    X_train = train[feature_columns].copy()
    X_test = test[feature_columns].copy()

    categorical_features = [
        col for col in CATEGORICAL_COLUMNS
        if col in feature_columns
    ]

    numeric_features = [
        col for col in feature_columns
        if col not in categorical_features
    ]

    # Convert numeric columns.
    for col in numeric_features:

        X_train[col] = pd.to_numeric(
            X_train[col],
            errors="coerce"
        )

        X_test[col] = pd.to_numeric(
            X_test[col],
            errors="coerce"
        )

        X_train[col] = X_train[col].replace(
            [np.inf, -np.inf],
            np.nan
        )

        X_test[col] = X_test[col].replace(
            [np.inf, -np.inf],
            np.nan
        )

    # Learn category vocabulary from training data only.
    for col in categorical_features:

        X_train[col] = X_train[col].astype("string")
        X_test[col] = X_test[col].astype("string")

        categories = X_train[col].dropna().unique()

        X_train[col] = pd.Categorical(
            X_train[col],
            categories=categories
        )

        X_test[col] = pd.Categorical(
            X_test[col],
            categories=categories
        )

    print(f"Model features: {len(feature_columns)}")
    print(f"Categorical features: {categorical_features}")

    return (
        X_train,
        X_test,
        feature_columns,
        categorical_features,
    )


# ============================================================
# TRAINING
# ============================================================

def train_model(X_train, y_train, X_validation, y_validation):

    print("\nTraining validation model...")

    validation_model = XGBRegressor(
        objective="reg:squarederror",
        n_estimators=1600,
        learning_rate=0.05,
        max_depth=8,
        min_child_weight=5,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=5,
        tree_method="hist",
        enable_categorical=True,
        eval_metric="mae",
        early_stopping_rounds=100,
        n_jobs=-1,
        random_state=42,
    )

    validation_model.fit(
        X_train,
        y_train,
        eval_set=[
            (X_validation, y_validation)
        ],
        verbose=False,
    )

    best_iteration = validation_model.best_iteration

    if best_iteration is None:
        best_iteration = 1599

    best_estimators = best_iteration + 1

    print(
        f"Best boosting iteration: {best_estimators}"
    )

    return best_estimators


# ============================================================
# MAIN
# ============================================================

def main():

    train, test = load_data()

    # Chronological validation split.
    fit_data = train[
        train[DATE_COLUMN] < VALIDATION_DATE
    ].copy()

    validation_data = train[
        train[DATE_COLUMN] >= VALIDATION_DATE
    ].copy()

    if fit_data.empty or validation_data.empty:
        raise ValueError(
            "Training/validation split is empty. "
            "Check the validation date."
        )

    print("\nTemporal validation split")
    print(
        f"Fit records: {len(fit_data):,}"
    )
    print(
        f"Validation records: {len(validation_data):,}"
    )

    X_fit, X_validation, features, categorical = (
        prepare_features(fit_data, validation_data)
    )

    y_fit = fit_data[TARGET].astype(float)
    y_validation = validation_data[TARGET].astype(float)

    best_estimators = train_model(
        X_fit,
        y_fit,
        X_validation,
        y_validation,
    )

    # Refit on the complete training dataset.
    print("\nRefitting model on all training records...")

    X_full, X_test, features, categorical = (
        prepare_features(train, test)
    )

    y_full = train[TARGET].astype(float)

    model = XGBRegressor(
        objective="reg:squarederror",
        n_estimators=best_estimators,
        learning_rate=0.05,
        max_depth=8,
        min_child_weight=5,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=5,
        tree_method="hist",
        enable_categorical=True,
        n_jobs=-1,
        random_state=42,
    )

    model.fit(
        X_full,
        y_full,
        verbose=False,
    )

    # Predict price change.
    predicted_change = model.predict(X_test)

    actual_change = test[TARGET].to_numpy(dtype=float)

    # Reconstruct future price.
    current_price = test[CURRENT_PRICE].to_numpy(dtype=float)

    actual_future_price = test[
        ACTUAL_FUTURE_PRICE
    ].to_numpy(dtype=float)

    predicted_future_price = (
        current_price + predicted_change
    )

    # Persistence baseline: no predicted change.
    baseline_future_price = current_price

    # Metrics.
    delta_model_metrics = calculate_metrics(
        actual_change,
        predicted_change,
    )

    delta_baseline_metrics = calculate_metrics(
        actual_change,
        np.zeros(len(actual_change)),
    )

    future_model_metrics = calculate_metrics(
        actual_future_price,
        predicted_future_price,
    )

    persistence_metrics = calculate_metrics(
        actual_future_price,
        baseline_future_price,
    )

    direction_score = direction_accuracy(
        actual_change,
        predicted_change,
    )

    # Results table.
    results = test[
        [
            DATE_COLUMN,
            "State",
            "District",
            "Market",
            "Commodity_Group",
            CURRENT_PRICE,
            ACTUAL_FUTURE_PRICE,
            TARGET,
        ]
    ].copy()

    results["Predicted_Change"] = predicted_change

    results["Predicted_Future_Price"] = (
        predicted_future_price
    )

    results["Persistence_Prediction"] = (
        baseline_future_price
    )

    results["Actual_Change"] = actual_change

    results.to_parquet(
        OUTPUT_DIR / "predictions.parquet",
        index=False,
    )

    # Feature importance.
    importance = pd.DataFrame({
        "Feature": features,
        "Importance": model.feature_importances_,
    })

    importance = importance.sort_values(
        "Importance",
        ascending=False,
    )

    importance.to_csv(
        OUTPUT_DIR / "feature_importance.csv",
        index=False,
    )

    model_path = (
        MODEL_DIR / "paddy_7_day_price_change.json"
    )

    model.save_model(model_path)

    report = {
        "experiment": "Paddy 7-day price change",

        "target": TARGET,

        "training_records": len(train),

        "testing_records": len(test),

        "fit_records": len(fit_data),

        "validation_records": len(validation_data),

        "validation_boundary": str(
            VALIDATION_DATE.date()
        ),

        "best_estimators": best_estimators,

        "features": features,

        "delta_model": delta_model_metrics,

        "zero_change_baseline": delta_baseline_metrics,

        "reconstructed_future_price_model": future_model_metrics,

        "persistence_baseline": persistence_metrics,

        "direction_accuracy_percent": direction_score,

        "model_path": str(model_path),

        "prediction_path": str(
            OUTPUT_DIR / "predictions.parquet"
        ),
    }

    with open(
        OUTPUT_DIR / "training_report.json",
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
        )

    print("\n" + "=" * 75)
    print("PADDY 7-DAY MODEL RESULTS")
    print("=" * 75)

    print("\nPRICE CHANGE METRICS")
    print(
        f"Model MAE: "
        f"{delta_model_metrics['MAE']:.4f}"
    )
    print(
        f"Zero-change baseline MAE: "
        f"{delta_baseline_metrics['MAE']:.4f}"
    )

    print("\nRECONSTRUCTED FUTURE PRICE METRICS")
    print(
        f"Model MAE: "
        f"{future_model_metrics['MAE']:.4f}"
    )
    print(
        f"Persistence MAE: "
        f"{persistence_metrics['MAE']:.4f}"
    )

    print(
        f"\nModel RMSE: "
        f"{future_model_metrics['RMSE']:.4f}"
    )

    print(
        f"Persistence RMSE: "
        f"{persistence_metrics['RMSE']:.4f}"
    )

    print(
        f"\nDirection accuracy: "
        f"{direction_score:.2f}%"
    )

    print("\nTOP 10 FEATURES")

    print(
        importance.head(10).to_string(index=False)
    )

    if (
        future_model_metrics["MAE"]
        < persistence_metrics["MAE"]
    ):
        print(
            "\nRESULT: Delta model outperformed "
            "the persistence baseline."
        )
    else:
        print(
            "\nRESULT: Delta model did not outperform "
            "the persistence baseline."
        )

    print("\nSaved model:", model_path)
    print(
        "Saved report:",
        OUTPUT_DIR / "training_report.json"
    )

    print("\nTRAINING COMPLETED")


if __name__ == "__main__":
    main()
