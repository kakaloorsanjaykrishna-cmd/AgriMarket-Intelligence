
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

from xgboost import XGBClassifier, XGBRegressor
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
)

warnings.filterwarnings("ignore", category=FutureWarning)

# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_DIR = (
    BASE_DIR / "data" / "processed"
    / "experiments" / "price_change" / "paddy_7_day"
)

OUTPUT_DIR = (
    BASE_DIR / "reports" / "model_evaluation"
    / "price_change" / "paddy_two_stage"
)

MODEL_DIR = BASE_DIR / "models" / "xgboost"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = DATA_DIR / "train.parquet"
TEST_PATH = DATA_DIR / "test.parquet"

DATE_COLUMN = "Arrival_Date"
TARGET = "Target_Change"
CURRENT_PRICE = "Modal_Price"
FUTURE_PRICE = "Target"

VALIDATION_DATE = pd.Timestamp("2019-05-21")

CATEGORICAL_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

EXCLUDED_COLUMNS = {
    TARGET,
    FUTURE_PRICE,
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

def regression_metrics(actual, predicted):

    return {
        "MAE": float(
            mean_absolute_error(actual, predicted)
        ),
        "RMSE": float(
            np.sqrt(mean_squared_error(actual, predicted))
        ),
    }


def prepare_features(fit_df, other_df, feature_columns=None):

    if feature_columns is None:
        feature_columns = [
            col for col in fit_df.columns
            if col not in EXCLUDED_COLUMNS
        ]

    X_fit = fit_df[feature_columns].copy()
    X_other = other_df[feature_columns].copy()

    categorical = [
        col for col in CATEGORICAL_COLUMNS
        if col in feature_columns
    ]

    numeric = [
        col for col in feature_columns
        if col not in categorical
    ]

    for col in numeric:

        X_fit[col] = pd.to_numeric(
            X_fit[col], errors="coerce"
        )

        X_other[col] = pd.to_numeric(
            X_other[col], errors="coerce"
        )

        X_fit[col] = X_fit[col].replace(
            [np.inf, -np.inf], np.nan
        )

        X_other[col] = X_other[col].replace(
            [np.inf, -np.inf], np.nan
        )

    # Learn categorical vocabulary from fit data only.
    for col in categorical:

        fit_values = X_fit[col].astype("string")
        other_values = X_other[col].astype("string")

        categories = fit_values.dropna().unique()

        other_values = other_values.where(
            other_values.isin(categories),
            pd.NA
        )

        X_fit[col] = pd.Categorical(
            fit_values,
            categories=categories
        )

        X_other[col] = pd.Categorical(
            other_values,
            categories=categories
        )

    return X_fit, X_other, feature_columns


# ============================================================
# MODEL BUILDERS
# ============================================================

def build_classifier(n_estimators, early_stopping=False):

    return XGBClassifier(
        objective="binary:logistic",
        n_estimators=n_estimators,
        learning_rate=0.05,
        max_depth=8,
        min_child_weight=5,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=5,
        tree_method="hist",
        enable_categorical=True,
        eval_metric="logloss",
        early_stopping_rounds=80 if early_stopping else None,
        n_jobs=-1,
        random_state=42,
    )


def build_regressor(n_estimators, early_stopping=False):

    return XGBRegressor(
        objective="reg:squarederror",
        n_estimators=n_estimators,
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
        early_stopping_rounds=80 if early_stopping else None,
        n_jobs=-1,
        random_state=42,
    )


def best_iteration(model, default):

    value = getattr(model, "best_iteration", None)

    if value is None:
        return default

    return int(value) + 1


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 75)
    print("PADDY 7-DAY TWO-STAGE FORECASTING")
    print("=" * 75)

    train = pd.read_parquet(TRAIN_PATH)
    test = pd.read_parquet(TEST_PATH)

    for df in [train, test]:

        df[DATE_COLUMN] = pd.to_datetime(
            df[DATE_COLUMN],
            errors="coerce"
        )

    required = [
        DATE_COLUMN,
        TARGET,
        CURRENT_PRICE,
        FUTURE_PRICE,
    ]

    train = train.dropna(subset=required).copy()
    test = test.dropna(subset=required).copy()

    train = train.sort_values(DATE_COLUMN)
    test = test.sort_values(DATE_COLUMN)

    print(f"Training records: {len(train):,}")
    print(f"Testing records: {len(test):,}")

    # --------------------------------------------------------
    # TEMPORAL VALIDATION SPLIT
    # --------------------------------------------------------

    fit_df = train[
        train[DATE_COLUMN] < VALIDATION_DATE
    ].copy()

    val_df = train[
        train[DATE_COLUMN] >= VALIDATION_DATE
    ].copy()

    if fit_df.empty or val_df.empty:
        raise ValueError("Temporal validation split is empty.")

    y_fit_change = fit_df[TARGET].to_numpy(dtype=float)
    y_val_change = val_df[TARGET].to_numpy(dtype=float)

    # Classifier target: 1 means changed, 0 means unchanged.
    y_fit_class = (y_fit_change != 0).astype(int)
    y_val_class = (y_val_change != 0).astype(int)

    print("\nVALIDATION SPLIT")
    print(f"Fit records: {len(fit_df):,}")
    print(f"Validation records: {len(val_df):,}")
    print(f"Fit changed records: {y_fit_class.sum():,}")
    print(f"Fit unchanged records: {(y_fit_class == 0).sum():,}")

    X_fit, X_val, feature_columns = prepare_features(
        fit_df,
        val_df,
    )

    # --------------------------------------------------------
    # STAGE 1: CLASSIFICATION
    # --------------------------------------------------------

    print("\nSTAGE 1: TRAINING CHANGE CLASSIFIER")

    classifier = build_classifier(
        n_estimators=1200,
        early_stopping=True,
    )

    classifier.fit(
        X_fit,
        y_fit_class,
        eval_set=[(X_val, y_val_class)],
        verbose=False,
    )

    classifier_estimators = best_iteration(
        classifier,
        1200,
    )

    print(
        f"Classifier best iterations: "
        f"{classifier_estimators}"
    )

    # --------------------------------------------------------
    # STAGE 2: CONDITIONAL REGRESSION
    # --------------------------------------------------------

    print("\nSTAGE 2: TRAINING CHANGE REGRESSOR")

    fit_changed_mask = y_fit_change != 0
    val_changed_mask = y_val_change != 0

    if not fit_changed_mask.any():
        raise ValueError("No changed observations in training.")

    if not val_changed_mask.any():
        raise ValueError("No changed observations in validation.")

    X_fit_changed = X_fit.loc[fit_changed_mask]
    X_val_changed = X_val.loc[val_changed_mask]

    y_fit_changed = y_fit_change[fit_changed_mask]
    y_val_changed = y_val_change[val_changed_mask]

    regressor = build_regressor(
        n_estimators=1600,
        early_stopping=True,
    )

    regressor.fit(
        X_fit_changed,
        y_fit_changed,
        eval_set=[
            (X_val_changed, y_val_changed)
        ],
        verbose=False,
    )

    regressor_estimators = best_iteration(
        regressor,
        1600,
    )

    print(
        f"Regressor best iterations: "
        f"{regressor_estimators}"
    )

    # --------------------------------------------------------
    # THRESHOLD SELECTION ON VALIDATION DATA
    # --------------------------------------------------------

    print("\nSELECTING CLASSIFICATION THRESHOLD")

    val_probabilities = classifier.predict_proba(
        X_val
    )[:, 1]

    val_regression_predictions = regressor.predict(
        X_val
    )

    best_threshold = 0.50
    best_validation_mae = float("inf")

    for threshold in np.arange(0.05, 0.96, 0.01):

        predicted_change = np.where(
            val_probabilities >= threshold,
            val_regression_predictions,
            0.0,
        )

        predicted_price = (
            val_df[CURRENT_PRICE].to_numpy(dtype=float)
            + predicted_change
        )

        actual_price = val_df[
            FUTURE_PRICE
        ].to_numpy(dtype=float)

        mae = mean_absolute_error(
            actual_price,
            predicted_price,
        )

        if mae < best_validation_mae:

            best_validation_mae = float(mae)
            best_threshold = float(threshold)

    print(f"Selected threshold: {best_threshold:.2f}")
    print(
        f"Validation price MAE: "
        f"{best_validation_mae:.4f}"
    )

    # --------------------------------------------------------
    # REFIT BOTH MODELS ON ALL TRAINING DATA
    # --------------------------------------------------------

    print("\nREFITTING MODELS ON COMPLETE TRAINING DATA")

    X_train, X_test, feature_columns = prepare_features(
        train,
        test,
        feature_columns,
    )

    y_train_change = train[TARGET].to_numpy(dtype=float)
    y_train_class = (y_train_change != 0).astype(int)

    final_classifier = build_classifier(
        n_estimators=classifier_estimators,
    )

    final_classifier.fit(
        X_train,
        y_train_class,
        verbose=False,
    )

    changed_mask = y_train_change != 0

    final_regressor = build_regressor(
        n_estimators=regressor_estimators,
    )

    final_regressor.fit(
        X_train.loc[changed_mask],
        y_train_change[changed_mask],
        verbose=False,
    )

    # --------------------------------------------------------
    # TEST PREDICTIONS
    # --------------------------------------------------------

    print("\nGENERATING TEST PREDICTIONS")

    probabilities = final_classifier.predict_proba(
        X_test
    )[:, 1]

    raw_change_predictions = final_regressor.predict(
        X_test
    )

    predicted_changed = (
        probabilities >= best_threshold
    )

    predicted_change = np.where(
        predicted_changed,
        raw_change_predictions,
        0.0,
    )

    actual_change = test[TARGET].to_numpy(dtype=float)

    current_price = test[
        CURRENT_PRICE
    ].to_numpy(dtype=float)

    actual_future_price = test[
        FUTURE_PRICE
    ].to_numpy(dtype=float)

    predicted_future_price = (
        current_price + predicted_change
    )

    baseline_price = current_price

    # --------------------------------------------------------
    # METRICS
    # --------------------------------------------------------

    price_metrics = regression_metrics(
        actual_future_price,
        predicted_future_price,
    )

    baseline_metrics = regression_metrics(
        actual_future_price,
        baseline_price,
    )

    change_metrics = regression_metrics(
        actual_change,
        predicted_change,
    )

    baseline_change_metrics = regression_metrics(
        actual_change,
        np.zeros(len(actual_change)),
    )

    actual_class = (actual_change != 0).astype(int)
    predicted_class = predicted_changed.astype(int)

    classification_metrics = {
        "accuracy": float(
            accuracy_score(actual_class, predicted_class)
        ),
        "precision": float(
            precision_score(
                actual_class,
                predicted_class,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                actual_class,
                predicted_class,
                zero_division=0,
            )
        ),
        "f1": float(
            f1_score(
                actual_class,
                predicted_class,
                zero_division=0,
            )
        ),
    }

    actual_direction = np.sign(actual_change)
    predicted_direction = np.sign(predicted_change)

    direction_accuracy = float(
        np.mean(
            actual_direction == predicted_direction
        ) * 100
    )

    changed_actual_mask = actual_change != 0

    changed_direction_accuracy = float(
        np.mean(
            actual_direction[changed_actual_mask]
            == predicted_direction[changed_actual_mask]
        ) * 100
    )

    # --------------------------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------------------------

    results = test[
        [
            DATE_COLUMN,
            "State",
            "District",
            "Market",
            "Commodity_Group",
            CURRENT_PRICE,
            FUTURE_PRICE,
            TARGET,
        ]
    ].copy()

    results["Change_Probability"] = probabilities
    results["Predicted_Changed"] = predicted_changed
    results["Raw_Regression_Change"] = raw_change_predictions
    results["Predicted_Change"] = predicted_change
    results["Predicted_Future_Price"] = predicted_future_price
    results["Persistence_Prediction"] = baseline_price

    results.to_parquet(
        OUTPUT_DIR / "predictions.parquet",
        index=False,
    )

    # --------------------------------------------------------
    # SAVE FEATURE IMPORTANCE
    # --------------------------------------------------------

    importance = pd.DataFrame({
        "Feature": feature_columns,
        "Classifier_Importance": final_classifier.feature_importances_,
        "Regressor_Importance": final_regressor.feature_importances_,
    })

    importance.to_csv(
        OUTPUT_DIR / "feature_importance.csv",
        index=False,
    )

    # --------------------------------------------------------
    # SAVE MODELS
    # --------------------------------------------------------

    classifier_path = (
        MODEL_DIR / "paddy_7_day_change_classifier.json"
    )

    regressor_path = (
        MODEL_DIR / "paddy_7_day_conditional_regressor.json"
    )

    final_classifier.save_model(classifier_path)
    final_regressor.save_model(regressor_path)

    # --------------------------------------------------------
    # REPORT
    # --------------------------------------------------------

    report = {
        "experiment": "Paddy 7-day two-stage forecasting",

        "training_records": len(train),
        "testing_records": len(test),

        "validation_boundary": str(
            VALIDATION_DATE.date()
        ),

        "classifier_estimators": classifier_estimators,
        "regressor_estimators": regressor_estimators,

        "classification_threshold": best_threshold,

        "classification_metrics": classification_metrics,

        "price_change_metrics": change_metrics,

        "zero_change_baseline_metrics": baseline_change_metrics,

        "future_price_metrics": price_metrics,

        "persistence_baseline_metrics": baseline_metrics,

        "direction_accuracy_percent": direction_accuracy,

        "direction_accuracy_on_changed_records_percent":
            changed_direction_accuracy,

        "actual_unchanged_percentage": float(
            np.mean(actual_change == 0) * 100
        ),

        "predicted_unchanged_percentage": float(
            np.mean(~predicted_changed) * 100
        ),

        "validation_price_mae": best_validation_mae,

        "features": feature_columns,
    }

    with open(
        OUTPUT_DIR / "training_report.json",
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(report, file, indent=4)

    # --------------------------------------------------------
    # PRINT RESULTS
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("PADDY TWO-STAGE MODEL RESULTS")
    print("=" * 75)

    print("\nCLASSIFICATION")
    for key, value in classification_metrics.items():
        print(f"{key.upper():12}: {value:.4f}")

    print("\nPRICE CHANGE")
    print(
        f"Two-stage MAE: "
        f"{change_metrics['MAE']:.4f}"
    )
    print(
        f"Zero-change MAE: "
        f"{baseline_change_metrics['MAE']:.4f}"
    )

    print("\nRECONSTRUCTED FUTURE PRICE")
    print(
        f"Two-stage MAE: "
        f"{price_metrics['MAE']:.4f}"
    )
    print(
        f"Persistence MAE: "
        f"{baseline_metrics['MAE']:.4f}"
    )

    print(
        f"Two-stage RMSE: "
        f"{price_metrics['RMSE']:.4f}"
    )
    print(
        f"Persistence RMSE: "
        f"{baseline_metrics['RMSE']:.4f}"
    )

    print("\nDIRECTION")
    print(
        f"Overall direction accuracy: "
        f"{direction_accuracy:.2f}%"
    )
    print(
        f"Accuracy on changed records: "
        f"{changed_direction_accuracy:.2f}%"
    )

    print("\nUNCHANGED PRICE")
    print(
        f"Actual unchanged: "
        f"{report['actual_unchanged_percentage']:.2f}%"
    )
    print(
        f"Predicted unchanged: "
        f"{report['predicted_unchanged_percentage']:.2f}%"
    )

    if price_metrics["MAE"] < baseline_metrics["MAE"]:
        print("\nRESULT: TWO-STAGE MODEL BEAT PERSISTENCE.")
    else:
        print("\nRESULT: PERSISTENCE BASELINE STILL WINS.")

    print("\nSaved predictions:", OUTPUT_DIR / "predictions.parquet")
    print("\nSaved report:", OUTPUT_DIR / "training_report.json")
    print("\nTWO-STAGE TRAINING COMPLETED")


if __name__ == "__main__":
    main()
