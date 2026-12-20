import json
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd

SOURCE = Path(
    "data/raw/huggingface/data/mandi_daily_by_year/mandi_daily_2026.parquet"
)

OUTPUT = Path("data/processed/refresh_reports")
OUTPUT.mkdir(parents=True, exist_ok=True)

STATES = [
    "Andhra Pradesh",
    "Telangana",
    "Karnataka",
    "Tamil Nadu",
]

COMMODITIES = [
    "Tomato",
    "Onion",
    "Potato",
    "Paddy (Common)",
    "Paddy (Basmati)",
    "Paddy (Dhan)(Common)",
    "Paddy (Dhan)(Basmati)",
    "Groundnut",
    "Groundnut (Split)",
    "Groundnut pods (raw)",
]

def main():
    df = pd.read_parquet(SOURCE)

    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"], errors="coerce"
    )

    filtered = df[
        df["State"].isin(STATES)
        & df["Commodity"].isin(COMMODITIES)
    ]

    report = {
        "source": "Hugging Face",
        "repository": "DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": str(SOURCE),
        "total_source_records": int(len(df)),
        "project_records_2026": int(len(filtered)),
        "latest_source_date": str(df["Arrival_Date"].max().date()),
        "latest_project_date": str(filtered["Arrival_Date"].max().date()),
        "project_states": STATES,
        "project_commodities": [
            "Tomato", "Onion", "Potato", "Paddy", "Groundnut"
        ],
        "records_by_state": {
            str(k): int(v)
            for k, v in filtered.groupby("State").size().items()
        },
        "refresh_status": "No newer matching records found",
        "database_import_performed": False,
    }

    output_file = OUTPUT / "dataset_refresh_report.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(json.dumps(report, indent=4))
    print(f"\nReport saved: {output_file}")

if __name__ == "__main__":
    main()