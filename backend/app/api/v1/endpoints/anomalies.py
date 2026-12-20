
from functools import lru_cache
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query


# --------------------------------------------------
# Router Configuration
# --------------------------------------------------

router = APIRouter()


# --------------------------------------------------
# Dataset Configuration
# --------------------------------------------------

# anomalies.py:
# parents[5] = agrimarket-intelligence project root

PROJECT_ROOT = Path(__file__).resolve().parents[5]

ANOMALY_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "anomaly_reports"
    / "classified_anomalies.parquet"
)

print("ANOMALY FILE PATH:", ANOMALY_FILE)
print("ANOMALY FILE EXISTS:", ANOMALY_FILE.exists())


# --------------------------------------------------
# Load Classified Anomaly Dataset
# --------------------------------------------------

@lru_cache(maxsize=1)
def load_anomaly_data():

    if not ANOMALY_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail=(
                "Classified anomaly dataset not found. "
                f"Expected location: {ANOMALY_FILE}"
            )
        )

    try:
        df = pd.read_parquet(ANOMALY_FILE)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to load anomaly dataset: {str(exc)}"
        )

    required_columns = [
        "State",
        "District",
        "Market",
        "Commodity_Group",
        "Arrival_Date",
        "Modal_Price",
        "Neighbour_Median",
        "Spike_Ratio",
        "Anomaly_Type",
        "Price_Range_Valid",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Required anomaly columns are missing.",
                "missing_columns": missing_columns,
            }
        )

    return df


# --------------------------------------------------
# Anomaly Summary
# --------------------------------------------------

@router.get("/summary")
def get_anomaly_summary():

    df = load_anomaly_data()

    counts = df["Anomaly_Type"].value_counts().to_dict()

    return {
        "total_records": int(len(df)),
        "extreme_isolated_spikes": int(
            counts.get("Extreme_Isolated_Spike", 0)
        ),
        "moderate_isolated_spikes": int(
            counts.get("Moderate_Isolated_Spike", 0)
        ),
        "other_records": int(
            counts.get("Other", 0)
        ),
        "classification": "Existing isolated price spike analysis",
        "data_source": "classified_anomalies.parquet",
    }


# --------------------------------------------------
# Retrieve Anomaly Records
# --------------------------------------------------

@router.get("/")
def get_anomalies(
    state: str | None = None,
    commodity: str | None = None,
    anomaly_type: str | None = None,
    limit: int = Query(default=200, ge=1, le=1000),
):

    df = load_anomaly_data().copy()

    # State filter
    if state:
        df = df[
            df["State"].str.lower() == state.lower()
        ]

    # Commodity filter
    if commodity:
        df = df[
            df["Commodity_Group"].str.lower()
            == commodity.lower()
        ]

    # Original anomaly classification filter
    if anomaly_type:
        df = df[
            df["Anomaly_Type"].str.lower()
            == anomaly_type.lower()
        ]

    # Highest spike ratios first
    df = df.sort_values(
        by="Spike_Ratio",
        ascending=False
    ).head(limit)

    records = []

    for index, row in df.iterrows():

        actual_price = float(row["Modal_Price"])
        expected_price = float(row["Neighbour_Median"])
        spike_ratio = float(row["Spike_Ratio"])

        if expected_price > 0:
            deviation = (
                (actual_price - expected_price)
                / expected_price
            ) * 100
        else:
            deviation = None

        original_type = str(row["Anomaly_Type"])

        # Display priority mapping.
        # These are UI labels, not new ML predictions.
        if original_type == "Extreme_Isolated_Spike":
            severity = "High"

        elif original_type == "Moderate_Isolated_Spike":
            severity = "Medium"

        else:
            severity = "Low"

        records.append({
            "id": int(index) + 1,
            "state": str(row["State"]),
            "district": str(row["District"]),
            "market": str(row["Market"]),
            "commodity": str(row["Commodity_Group"]),
            "arrival_date": row["Arrival_Date"].date().isoformat(),
            "actual_price": actual_price,
            "expected_price": expected_price,
            "deviation_percentage": (
                round(deviation, 2)
                if deviation is not None
                else None
            ),
            "severity": severity,
            "anomaly_type": original_type,
            "spike_ratio": spike_ratio,
            "price_range_valid": bool(
                row["Price_Range_Valid"]
            ),
            "explanation": (
                f"Observed modal price ₹{actual_price:.2f} "
                f"compared with neighbouring median "
                f"₹{expected_price:.2f}. "
                f"Spike ratio: {spike_ratio:.2f}."
            ),
        })

    return records


# --------------------------------------------------
# Available Anomaly Filters
# --------------------------------------------------

@router.get("/filters")
def get_anomaly_filters():

    df = load_anomaly_data()

    return {
        "states": sorted(
            df["State"].dropna().unique().tolist()
        ),
        "commodities": sorted(
            df["Commodity_Group"].dropna().unique().tolist()
        ),
        "anomaly_types": sorted(
            df["Anomaly_Type"].dropna().unique().tolist()
        ),
    }
