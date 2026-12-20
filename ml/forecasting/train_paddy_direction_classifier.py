
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.utils.class_weight import compute_sample_weight

warnings.filterwarnings("ignore", category=FutureWarning)

# ============================================================
# AGRIMARKET INTELLIGENCE
# PADDY 7-DAY THREE-CLASS DIRECTION CLASSIFIER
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
    / "paddy_direction"
)

MODEL_DIR = BASE_DIR / "models" / "xgboost"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = DATA_DIR / "train.parquet"
TEST_PATH = DATA_DIR / "test.parquet"

DATE_COLUMN = "Arrival_Date"
TARGET_COLUMN = "Target_Change"

VALIDATION_DATE = pd.Timestamp("2019-05-21")

# Class mapping:
# 0 = Decrease
# 1 = Unchanged
# 2 = Increase

CLASS_NAMES = [
    "Decrease",
    "Unchanged",
    "Increase",
]

CATEGORICAL_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

EXCLUDED_COLUMNS = {
    TARGET_COLUMN,
    "Target",
    DATE_COLUMN,
    "Target_Date",
    "Target_Date_7_Day",
    "Target_Date_15_Day",
    "Target_Date_30_Day",
    "Forecast_Origin_Date",
    "Is_Potential_Outlier",
}


# ============================================================
# 1. PREPARE CLASS LABELS
# ============================================================

def create_labels(price_changes):

    price_changes = np.asarray(
        price_changes,
        dtype=float
    )

    labels = np.where(
        price_changes < 0,
        0,
        np.where(
            price_changes == 0,
            1,
            2
        )
    )

    return labels.astype(int)


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_data():

    print("=" * 75)
    print("PADDY 7-DAY THREE-CLASS DIRECTION CLASSIFIER")
    print("=" * 75)

    if not TRAIN_PATH.exists():
        raise FileNotFoundError(TRAIN_PATH)

    if not TEST_PATH.exists():
        raise FileNotFoundError(TEST_PATH)

    train = pd.read_parquet(TRAIN_PATH)
    test = pd.read_parquet(TEST_PATH)

    required = {
        DATE_COLUMN,
        TARGET_COLUMN,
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

    for df in [train, test]:

        df[DATE_COLUMN] = pd.to_datetime(
            df[DATE_COLUMN],
            errors="coerce"
        )

        df[TARGET_COLUMN] = pd.to_numeric(
            df[TARGET_COLUMN],
            errors="coerce"
        )

    train = train.dropna(
        subset=[DATE_COLUMN, TARGET_COLUMN]
    ).copy()

    test = test.dropna(
        subset=[DATE_COLUMN, TARGET_COLUMN]
    ).copy()

    train = train.sort_values(DATE_COLUMN)
    test = test.sort_values(DATE_COLUMN)

    train["Direction_Class"] = create_labels(
        train[TARGET_COLUMN]
    )

    test["Direction_Class"] = create_labels(
        test[TARGET_COLUMN]
    )

    print(f"Training records: {len(train):,}")
    print(f"Testing records: {len(test):,}")

    return train, test


# ============================================================
# 3. CLASS DISTRIBUTION
# ============================================================

def print_class_distribution(labels, title):

    print(f"\n{title}")

    counts = pd.Series(labels).value_counts().sort_index()

    for class_id, class_name in enumerate(CLASS_NAMES):

        count = int(counts.get(class_id, 0))

        percentage = (
            count / len(labels) * 100
            if len(labels)
            else 0
        )

        print(
            f"{class_name:12}: "
            f"{count:>10,} ({percentage:.2f}%)"
        )


# ============================================================
# 4. FEATURE PREPARATION
# ============================================================

def prepare_features(
    fit_df,
    other_df,
    feature_columns=None
):

    if feature_columns is None:

        feature_columns = [
            col
            for col in fit_df.columns
            if col not in EXCLUDED_COLUMNS
            and col != "Direction_Class"
        ]

    feature_columns = [
        col for col in feature_columns
        if col in other_df.columns
    ]

    if not feature_columns:
        raise ValueError("No model features found.")

    X_fit = fit_df[feature_columns].copy()
    X_other = other_df[feature_columns].copy()

    categorical = [
        col
        for col in CATEGORICAL_COLUMNS
        if col in feature_columns
    ]

    numeric = [
        col
        for col in feature_columns
        if col not in categorical
    ]

    for col in numeric:

        X_fit[col] = pd.to_numeric(
            X_fit[col],
            errors="coerce"
        )

        X_other[col] = pd.to_numeric(
            X_other[col],
            errors="coerce"
        )

        X_fit[col] = X_fit[col].replace(
            [np.inf, -np.inf],
            np.nan
        )

        X_other[col] = X_other[col].replace(
            [np.inf, -np.inf],
            np.nan
        )

    # Category vocabulary is learned only from fit data.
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
# 5. MODEL
# ============================================================

def build_model(n_estimators, early_stopping=False):

    return XGBClassifier(
        objective="multi:softprob",
        num_class=3,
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
        eval_metric="mlogloss",
        early_stopping_rounds=100 if early_stopping else None,
        n_jobs=-1,
        random_state=42,
    )


# ============================================================
# 6. MAIN TRAINING PIPELINE
# ============================================================

def main():

    train, test = load_data()

    y_train_all = train[
        "Direction_Class"
    ].to_numpy(dtype=int)

    y_test = test[
        "Direction_Class"
    ].to_numpy(dtype=int)

    print_class_distribution(
        y_train_all,
        "TRAINING CLASS DISTRIBUTION"
    )

    print_class_distribution(
        y_test,
        "TEST CLASS DISTRIBUTION"
    )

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
        raise ValueError(
            "Temporal validation split is empty."
        )

    y_fit = fit_df[
        "Direction_Class"
    ].to_numpy(dtype=int)

    y_val = val_df[
        "Direction_Class"
    ].to_numpy(dtype=int)

    print("\nTEMPORAL VALIDATION")
    print(f"Fit records: {len(fit_df):,}")
    print(f"Validation records: {len(val_df):,}")

    X_fit, X_val, feature_columns = prepare_features(
        fit_df,
        val_df,
    )

    # --------------------------------------------------------
    # CLASS-WEIGHTED TRAINING
    # --------------------------------------------------------

    sample_weights = compute_sample_weight(
        class_weight="balanced",
        y=y_fit,
    )

    print("\nCLASSIFIER TRAINING")
    print("Using balanced sample weights.")
    print(f"Number of features: {len(feature_columns)}")

    model = build_model(
        n_estimators=1600,
        early_stopping=True,
    )

    model.fit(
        X_fit,
        y_fit,
        sample_weight=sample_weights,
        eval_set=[
            (X_val, y_val)
        ],
        verbose=False,
    )

    best_iteration = model.best_iteration

    if best_iteration is None:
        best_estimators = 1600
    else:
        best_estimators = best_iteration + 1

    print(
        f"Best boosting iterations: {best_estimators}"
    )

    # --------------------------------------------------------
    # VALIDATION METRICS
    # --------------------------------------------------------

    validation_predictions = model.predict(
        X_val
    ).astype(int)

    validation_accuracy = accuracy_score(
        y_val,
        validation_predictions
    )

    validation_macro_f1 = f1_score(
        y_val,
        validation_predictions,
        average="macro",
        zero_division=0,
    )

    print("\nVALIDATION RESULTS")
    print(
        f"Accuracy: {validation_accuracy:.4f}"
    )
    print(
        f"Macro F1: {validation_macro_f1:.4f}"
    )

    # --------------------------------------------------------
    # REFIT ON COMPLETE TRAINING DATA
    # --------------------------------------------------------

    print("\nREFITTING ON COMPLETE TRAINING DATA")

    X_train, X_test, feature_columns = prepare_features(
        train,
        test,
        feature_columns,
    )

    final_weights = compute_sample_weight(
        class_weight="balanced",
        y=y_train_all,
    )

    final_model = build_model(
        n_estimators=best_estimators,
    )

    final_model.fit(
        X_train,
        y_train_all,
        sample_weight=final_weights,
        verbose=False,
    )

    # --------------------------------------------------------
    # TEST PREDICTIONS
    # --------------------------------------------------------

    print("\nGENERATING TEST PREDICTIONS")

    probabilities = final_model.predict_proba(
        X_test
    )

    predictions = np.argmax(
        probabilities,
        axis=1
    )

    # --------------------------------------------------------
    # TEST METRICS
    # --------------------------------------------------------

    test_accuracy = accuracy_score(
        y_test,
        predictions
    )

    test_balanced_accuracy = balanced_accuracy_score(
        y_test,
        predictions
    )

    test_macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro",
        zero_division=0,
    )

    test_weighted_f1 = f1_score(
        y_test,
        predictions,
        average="weighted",
        zero_division=0,
    )

    # Majority baseline: always predict unchanged.
    majority_predictions = np.ones(
        len(y_test),
        dtype=int
    )

    majority_accuracy = accuracy_score(
        y_test,
        majority_predictions
    )

    majority_macro_f1 = f1_score(
        y_test,
        majority_predictions,
        average="macro",
        zero_division=0,
    )

    # Exact direction accuracy across all observations.
    direction_accuracy = np.mean(
        predictions == y_test
    ) * 100

    # Direction accuracy among records that actually changed.
    changed_mask = y_test != 1

    changed_direction_accuracy = np.mean(
        predictions[changed_mask] == y_test[changed_mask]
    ) * 100

    # --------------------------------------------------------
    # CONFUSION MATRIX AND CLASSIFICATION REPORT
    # --------------------------------------------------------

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1, 2],
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=[
            "Actual Decrease",
            "Actual Unchanged",
            "Actual Increase",
        ],
        columns=[
            "Predicted Decrease",
            "Predicted Unchanged",
            "Predicted Increase",
        ],
    )

    report_dict = classification_report(
        y_test,
        predictions,
        labels=[0, 1, 2],
        target_names=CLASS_NAMES,
        output_dict=True,
        zero_division=0,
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
            "Modal_Price",
            TARGET_COLUMN,
            "Direction_Class",
        ]
    ].copy()

    results["Actual_Direction"] = [
        CLASS_NAMES[i] for i in y_test
    ]

    results["Predicted_Class"] = predictions

    results["Predicted_Direction"] = [
        CLASS_NAMES[i] for i in predictions
    ]

    results["Probability_Decrease"] = probabilities[:, 0]
    results["Probability_Unchanged"] = probabilities[:, 1]
    results["Probability_Increase"] = probabilities[:, 2]

    prediction_path = (
        OUTPUT_DIR / "predictions.parquet"
    )

    results.to_parquet(
        prediction_path,
        index=False,
    )

    # --------------------------------------------------------
    # FEATURE IMPORTANCE
    # --------------------------------------------------------

    importance = pd.DataFrame({
        "Feature": feature_columns,
        "Importance": final_model.feature_importances_,
    })

    importance = importance.sort_values(
        "Importance",
        ascending=False,
    )

    importance_path = (
        OUTPUT_DIR / "feature_importance.csv"
    )

    importance.to_csv(
        importance_path,
        index=False,
    )

    # --------------------------------------------------------
    # SAVE MODEL
    # --------------------------------------------------------

    model_path = (
        MODEL_DIR / "paddy_7_day_direction_classifier.json"
    )

    final_model.save_model(model_path)

    # --------------------------------------------------------
    # SAVE REPORT
    # --------------------------------------------------------

    report = {
        "experiment": "Paddy 7-day three-class direction classification",

        "class_mapping": {
            "0": "Decrease",
            "1": "Unchanged",
            "2": "Increase",
        },

        "training_records": len(train),
        "testing_records": len(test),

        "validation_boundary": str(
            VALIDATION_DATE.date()
        ),

        "best_estimators": best_estimators,

        "class_weighting": "balanced",

        "test_accuracy": float(test_accuracy),

        "test_balanced_accuracy": float(
            test_balanced_accuracy
        ),

        "test_macro_f1": float(test_macro_f1),

        "test_weighted_f1": float(test_weighted_f1),

        "majority_baseline_accuracy": float(
            majority_accuracy
        ),

        "majority_baseline_macro_f1": float(
            majority_macro_f1
        ),

        "direction_accuracy_on_changed_records": float(
            changed_direction_accuracy
        ),

        "classification_report": report_dict,

        "confusion_matrix": matrix.tolist(),

        "features": feature_columns,

        "model_path": str(model_path),

        "prediction_path": str(prediction_path),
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

    # --------------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("PADDY DIRECTION CLASSIFIER RESULTS")
    print("=" * 75)

    print(f"\nTest accuracy: {test_accuracy:.4f}")

    print(
        f"Balanced accuracy: "
        f"{test_balanced_accuracy:.4f}"
    )

    print(f"Macro F1: {test_macro_f1:.4f}")
    print(f"Weighted F1: {test_weighted_f1:.4f}")

    print("\nBASELINE COMPARISON")

    print(
        f"Model accuracy: {test_accuracy * 100:.2f}%"
    )

    print(
        f"Always-unchanged accuracy: "
        f"{majority_accuracy * 100:.2f}%"
    )

    print(
        f"Model macro F1: {test_macro_f1:.4f}"
    )

    print(
        f"Baseline macro F1: {majority_macro_f1:.4f}"
    )

    print(
        f"\nExact direction accuracy on changed records: "
        f"{changed_direction_accuracy:.2f}%"
    )

    print("\nCONFUSION MATRIX")
    print(matrix_df.to_string())

    print("\nCLASSIFICATION REPORT")

    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1, 2],
            target_names=CLASS_NAMES,
            zero_division=0,
        )
    )

    print("\nTOP 10 FEATURES")

    print(
        importance.head(10).to_string(index=False)
    )

    print("\nSAVED MODEL:", model_path)
    print("SAVED PREDICTIONS:", prediction_path)
    print(
        "SAVED REPORT:",
        OUTPUT_DIR / "training_report.json"
    )

    print("\nDIRECTION CLASSIFICATION COMPLETED")


if __name__ == "__main__":
    main()
