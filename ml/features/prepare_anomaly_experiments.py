
import json
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# PATHS
# --------------------------------------------------

TRAINING_DIR = Path("data/processed/training")

TREATMENT_FILE = Path(
    "data/processed/anomaly_reports/anomaly_treatment_report.parquet"
)

OUTPUT_DIR = Path(
    "data/processed/experiments/anomaly_treatment"
)

HORIZONS = [7, 15, 30]

GROUP_COLUMNS = [
    "State",
    "District",
    "Market",
    "Commodity_Group"
]

# --------------------------------------------------
# LOAD ANOMALY TREATMENT REPORT
# --------------------------------------------------

print("\nLoading anomaly treatment report...")

anomalies = pd.read_parquet(TREATMENT_FILE)

anomalies["Arrival_Date"] = pd.to_datetime(
    anomalies["Arrival_Date"]
).dt.normalize()

high_concern = anomalies[
    anomalies["Treatment_Category"] == "High_Concern"
].copy()

review_and_high = anomalies[
    anomalies["Treatment_Category"].isin(
        ["High_Concern", "Review_Required"]
    )
].copy()

print("High-concern candidates:", len(high_concern))
print("Review + high-concern candidates:", len(review_and_high))


def create_anomaly_index(data):
    """Create market-day keys for anomaly matching."""

    return pd.MultiIndex.from_frame(
        data[GROUP_COLUMNS + ["Arrival_Date"]].drop_duplicates()
    )


HIGH_INDEX = create_anomaly_index(high_concern)
REVIEW_HIGH_INDEX = create_anomaly_index(review_and_high)


# --------------------------------------------------
# FILTER TRAINING OR TEST DATA
# --------------------------------------------------

def remove_anomaly_samples(data, anomaly_index, target_date_column):
    """
    Exclude a sample if either its forecast origin
    or its target observation is a flagged market-day.
    """

    data = data.copy()

    origin_dates = pd.to_datetime(
        data["Arrival_Date"]
    ).dt.normalize()

    target_dates = pd.to_datetime(
        data[target_date_column]
    ).dt.normalize()

    origin_index = pd.MultiIndex.from_frame(
        data[GROUP_COLUMNS].assign(
            Arrival_Date=origin_dates
        )
    )

    target_index = pd.MultiIndex.from_frame(
        data[GROUP_COLUMNS].assign(
            Arrival_Date=target_dates
        )
    )

    origin_flagged = origin_index.isin(anomaly_index)
    target_flagged = target_index.isin(anomaly_index)

    remove_mask = origin_flagged | target_flagged

    filtered = data.loc[~remove_mask].copy()

    return filtered, int(remove_mask.sum())


# --------------------------------------------------
# EXPERIMENT DEFINITIONS
# --------------------------------------------------

EXPERIMENTS = {
    "A_original": None,
    "B_exclude_36_high": HIGH_INDEX,
    "C_exclude_93_review_high": REVIEW_HIGH_INDEX
}

summary = {
    "experiment_description": (
        "Retrospective anomaly-treatment sensitivity experiment. "
        "Samples are excluded when their forecast origin or target "
        "market-day matches an anomaly candidate."
    ),
    "anomaly_candidates": {
        "high_concern": len(high_concern),
        "review_and_high": len(review_and_high)
    },
    "results": []
}


# --------------------------------------------------
# PREPARE ALL EXPERIMENTS
# --------------------------------------------------

for experiment_name, anomaly_index in EXPERIMENTS.items():

    print("\n" + "=" * 80)
    print("EXPERIMENT:", experiment_name)
    print("=" * 80)

    for horizon in HORIZONS:

        source_dir = TRAINING_DIR / f"{horizon}_day"

        target_column = f"Target_Date_{horizon}_Day"

        for split in ["train", "test"]:

            source_file = source_dir / f"{split}.parquet"

            print(f"\nLoading {horizon}-day {split} dataset...")

            data = pd.read_parquet(source_file)

            original_count = len(data)

            if anomaly_index is None:
                filtered = data.copy()
                removed_count = 0
            else:
                filtered, removed_count = remove_anomaly_samples(
                    data,
                    anomaly_index,
                    target_column
                )

            destination_dir = (
                OUTPUT_DIR /
                experiment_name /
                f"{horizon}_day"
            )

            destination_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            destination_file = (
                destination_dir / f"{split}.parquet"
            )

            filtered.to_parquet(
                destination_file,
                index=False
            )

            remaining_count = len(filtered)

            print("Original rows:", original_count)
            print("Removed rows:", removed_count)
            print("Remaining rows:", remaining_count)
            print("Saved:", destination_file)

            summary["results"].append({
                "experiment": experiment_name,
                "horizon": horizon,
                "split": split,
                "original_rows": original_count,
                "removed_rows": removed_count,
                "remaining_rows": remaining_count,
                "output_file": str(destination_file)
            })


# --------------------------------------------------
# SAVE EXPERIMENT REPORT
# --------------------------------------------------

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

report_file = OUTPUT_DIR / "experiment_dataset_report.json"

with open(report_file, "w", encoding="utf-8") as file:
    json.dump(summary, file, indent=4)

print("\n" + "=" * 80)
print("ALL EXPERIMENT DATASETS CREATED")
print("=" * 80)

print("Report:", report_file)

print("\nOriginal training datasets were not modified.")
