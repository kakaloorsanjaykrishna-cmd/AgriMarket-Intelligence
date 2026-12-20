
from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
from sklearn.utils.class_weight import compute_sample_weight

from xgboost import XGBClassifier


warnings.filterwarnings("ignore")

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
    / "direction_feature_comparison"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

VALIDATION_DATE = pd.Timestamp("2019-05-21")

CATEGORICAL_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group",
]

EXCLUDED_COLUMNS = {
    "Target",
    "Target_Change",
    "Target_Date",
    "Forecast_Origin_Date",
    "Direction_Class",
    "Is_Potential_Outlier",
}


def load_data():

    train = pd.read_parquet(DATA_DIR / "train.parquet")
    test = pd.read_parquet(DATA_DIR / "test.parquet")

    train["Arrival_Date"] = pd.to_datetime(train["Arrival_Date"])
    test["Arrival_Date"] = pd.to_datetime(test["Arrival_Date"])

    train["Direction_Class"] = np.where(
        train["Target_Change"] < 0,
        0,
        np.where(train["Target_Change"] == 0, 1, 2)
    )

    test["Direction_Class"] = np.where(
        test["Target_Change"] < 0,
        0,
        np.where(test["Target_Change"] == 0, 1, 2)
    )

    return train, test


def prepare_features(fit_df, other_df, excluded_features):

    feature_columns = [
        col for col in fit_df.columns
        if col not in EXCLUDED_COLUMNS
        and col not in excluded_features
    ]

    feature_columns = [
        col for col in feature_columns
        if col in other_df.columns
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

    for col in categorical:

        train_values = X_fit[col].astype("string")

        categories = sorted(
            train_values.dropna().unique().tolist()
        )

        X_fit[col] = pd.Categorical(
            train_values,
            categories=categories
        )

        X_other[col] = pd.Categorical(
            X_other[col].astype("string"),
            categories=categories
        )

    return X_fit, X_other, feature_columns


def build_model(n_estimators):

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
        n_jobs=-1,
        random_state=42,
    )


def run_experiment(
    name,
    train,
    test,
    excluded_features,
    best_iterations,
):

    print("\n" + "=" * 75)
    print(f"EXPERIMENT: {name}")
    print("=" * 75)

    fit_df = train[
        train["Arrival_Date"] < VALIDATION_DATE
    ].copy()

    val_df = train[
        train["Arrival_Date"] >= VALIDATION_DATE
    ].copy()

    X_fit, X_val, features = prepare_features(
        fit_df,
        val_df,
        excluded_features
    )

    y_fit = fit_df["Direction_Class"].to_numpy()
    y_val = val_df["Direction_Class"].to_numpy()

    weights = compute_sample_weight(
        class_weight="balanced",
        y=y_fit
    )

    model = build_model(best_iterations)

    model.fit(
        X_fit,
        y_fit,
        sample_weight=weights,
        verbose=False
    )

    validation_predictions = model.predict(X_val)

    print("\nVALIDATION RESULTS")
    print(
        "Accuracy:",
        round(accuracy_score(y_val, validation_predictions), 4)
    )
    print(
        "Macro F1:",
        round(
            f1_score(
                y_val,
                validation_predictions,
                average="macro"
            ),
            4
        )
    )

    del model, X_fit, X_val

    X_train, X_test, features = prepare_features(
        train,
        test,
        excluded_features
    )

    y_train = train["Direction_Class"].to_numpy()
    y_test = test["Direction_Class"].to_numpy()

    weights = compute_sample_weight(
        class_weight="balanced",
        y=y_train
    )

    final_model = build_model(best_iterations)

    final_model.fit(
        X_train,
        y_train,
        sample_weight=weights,
        verbose=False
    )

    predictions = final_model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    balanced_accuracy = balanced_accuracy_score(
        y_test, predictions
    )
    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro"
    )
    weighted_f1 = f1_score(
        y_test,
        predictions,
        average="weighted"
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=[0, 1, 2]
    )

    print("\nTEST RESULTS")
    print(f"Features: {len(features)}")
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Balanced accuracy: {balanced_accuracy:.4f}")
    print(f"Macro F1: {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}")

    print("\nCLASSIFICATION REPORT")
    print(
        classification_report(
            y_test,
            predictions,
            labels=[0, 1, 2],
            target_names=[
                "Decrease",
                "Unchanged",
                "Increase"
            ],
            zero_division=0
        )
    )

    print("\nCONFUSION MATRIX")
    print(matrix)

    results = {
        "experiment": name,
        "feature_count": len(features),
        "excluded_features": sorted(excluded_features),
        "accuracy": float(accuracy),
        "balanced_accuracy": float(balanced_accuracy),
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
        "confusion_matrix": matrix.tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            labels=[0, 1, 2],
            target_names=[
                "Decrease",
                "Unchanged",
                "Increase"
            ],
            output_dict=True,
            zero_division=0
        ),
        "features": features,
    }

    with open(
        OUTPUT_DIR / f"{name}_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(results, file, indent=4)

    pd.DataFrame({
        "Actual": y_test,
        "Predicted": predictions
    }).to_parquet(
        OUTPUT_DIR / f"{name}_predictions.parquet",
        index=False
    )

    return results


def main():

    print("=" * 75)
    print("PADDY DIRECTION FEATURE COMPARISON")
    print("=" * 75)

    train, test = load_data()

    print(f"Training records: {len(train):,}")
    print(f"Testing records: {len(test):,}")

    # Original model selected 361 boosting iterations.
    best_iterations = 361

    experiments = [
        (
            "A_all_features",
            set()
        ),
        (
            "B_without_price_change",
            {
                "Price_Change",
                "Price_Change_Percent",
            }
        ),
    ]

    results = []

    for name, excluded in experiments:

        result = run_experiment(
            name=name,
            train=train,
            test=test,
            excluded_features=excluded,
            best_iterations=best_iterations,
        )

        results.append(result)

    comparison = pd.DataFrame([
        {
            "Experiment": r["experiment"],
            "Features": r["feature_count"],
            "Accuracy": r["accuracy"],
            "Balanced_Accuracy": r["balanced_accuracy"],
            "Macro_F1": r["macro_f1"],
            "Weighted_F1": r["weighted_f1"],
        }
        for r in results
    ])

    comparison.to_csv(
        OUTPUT_DIR / "comparison.csv",
        index=False
    )

    print("\n" + "=" * 75)
    print("FINAL EXPERIMENT COMPARISON")
    print("=" * 75)

    print(comparison.to_string(index=False))

    print("\nResults saved to:")
    print(OUTPUT_DIR)


if __name__ == "__main__":
    main()
