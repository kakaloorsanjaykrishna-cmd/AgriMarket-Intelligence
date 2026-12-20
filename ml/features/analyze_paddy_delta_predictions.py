
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

BASE_DIR = Path(__file__).resolve().parents[2]

PREDICTION_PATH = (
    BASE_DIR
    / "reports"
    / "model_evaluation"
    / "price_change"
    / "paddy_7_day"
    / "predictions.parquet"
)

df = pd.read_parquet(PREDICTION_PATH)

actual = df["Actual_Change"].to_numpy(dtype=float)
predicted = df["Predicted_Change"].to_numpy(dtype=float)

# Classify movements.
actual_direction = np.sign(actual).astype(int)
predicted_direction = np.sign(predicted).astype(int)

labels = [-1, 0, 1]

print("=" * 75)
print("PADDY 7-DAY DELTA MODEL DIAGNOSTICS")
print("=" * 75)

# 1. Actual target distribution.
print("\n1. ACTUAL PRICE CHANGE DISTRIBUTION")

for label, condition in [
    ("Decrease", actual < 0),
    ("Unchanged", actual == 0),
    ("Increase", actual > 0),
]:

    count = int(condition.sum())

    print(
        f"{label:12}: {count:>9,} "
        f"({count / len(df) * 100:.2f}%)"
    )

# 2. Predicted distribution.
print("\n2. PREDICTED PRICE CHANGE DISTRIBUTION")

for label, condition in [
    ("Decrease", predicted < 0),
    ("Unchanged", predicted == 0),
    ("Increase", predicted > 0),
]:

    count = int(condition.sum())

    print(
        f"{label:12}: {count:>9,} "
        f"({count / len(df) * 100:.2f}%)"
    )

# 3. Direction confusion matrix.
print("\n3. DIRECTION CONFUSION MATRIX")

matrix = confusion_matrix(
    actual_direction,
    predicted_direction,
    labels=labels
)

matrix_df = pd.DataFrame(
    matrix,
    index=["Actual Decrease", "Actual Unchanged", "Actual Increase"],
    columns=["Predicted Decrease", "Predicted Unchanged", "Predicted Increase"]
)

print(matrix_df.to_string())

# 4. Direction accuracy.
overall_accuracy = np.mean(
    actual_direction == predicted_direction
) * 100

changed_mask = actual != 0

if changed_mask.any():
    changed_accuracy = np.mean(
        actual_direction[changed_mask]
        == predicted_direction[changed_mask]
    ) * 100
else:
    changed_accuracy = np.nan

# Baseline predicts zero movement.
baseline_accuracy = np.mean(
    actual_direction == 0
) * 100

print("\n4. DIRECTION PERFORMANCE")

print(f"Model overall direction accuracy: {overall_accuracy:.2f}%")
print(f"Model accuracy on changed records: {changed_accuracy:.2f}%")
print(f"Zero-change baseline accuracy: {baseline_accuracy:.2f}%")

# 5. Prediction errors by actual movement.
print("\n5. PRICE CHANGE MAE BY ACTUAL MOVEMENT")

for label, condition in [
    ("Decrease", actual < 0),
    ("Unchanged", actual == 0),
    ("Increase", actual > 0),
]:

    if condition.any():

        mae = np.mean(
            np.abs(actual[condition] - predicted[condition])
        )

        print(
            f"{label:12}: MAE = {mae:.4f}, "
            f"Records = {condition.sum():,}"
        )

# 6. Prediction distribution.
print("\n6. PREDICTED CHANGE STATISTICS")

print(
    pd.Series(predicted).describe(
        percentiles=[0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]
    )
)

# 7. Extreme predictions.
print("\n7. LARGEST ABSOLUTE PREDICTIONS")

df["Absolute_Prediction"] = np.abs(
    df["Predicted_Change"]
)

print(
    df.nlargest(10, "Absolute_Prediction")[
        [
            "State",
            "District",
            "Market",
            "Modal_Price",
            "Actual_Change",
            "Predicted_Change",
        ]
    ].to_string(index=False)
)

print("\nDIAGNOSTICS COMPLETED")
