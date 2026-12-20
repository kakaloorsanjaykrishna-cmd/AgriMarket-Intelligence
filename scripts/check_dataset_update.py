from pathlib import Path
from huggingface_hub import HfApi
import pyarrow.parquet as pq

REPO_ID = "DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026"

LOCAL_FILE = Path(
    "data/raw/huggingface/data/mandi_daily_by_year/mandi_daily_2026.parquet"
)

def main():
    print("\n" + "=" * 60)
    print("AGRIMARKET INTELLIGENCE - DATASET UPDATE CHECK")
    print("=" * 60)

    # 1. Check Hugging Face repository information
    print("\n[1] Checking Hugging Face repository...")

    api = HfApi()

    try:
        info = api.repo_info(
            repo_id=REPO_ID,
            repo_type="dataset"
        )

        print(f"Repository: {REPO_ID}")
        print(f"Latest commit: {info.sha}")
        print(f"Last modified: {info.last_modified}")

        files = api.list_repo_files(
            repo_id=REPO_ID,
            repo_type="dataset"
        )

        parquet_files = [
            file for file in files
            if file.endswith(".parquet")
        ]

        print(f"Parquet files available: {len(parquet_files)}")

        print("\nYearly files:")
        for file in parquet_files:
            print(f"  - {file}")

    except Exception as error:
        print(f"Repository check failed: {error}")
        return

    # 2. Check local 2026 dataset
    print("\n[2] Checking downloaded 2026 dataset...")

    if not LOCAL_FILE.exists():
        print(f"File not found: {LOCAL_FILE}")
        print("Check your downloaded dataset folder.")
        return

    try:
        parquet_file = pq.ParquetFile(LOCAL_FILE)

        print(f"Local file: {LOCAL_FILE}")
        print(f"Rows in file: {parquet_file.metadata.num_rows:,}")

        table = pq.read_table(
            LOCAL_FILE,
            columns=["Arrival_Date"]
        )

        dates = table.column("Arrival_Date").to_pylist()
        valid_dates = [date for date in dates if date is not None]

        if valid_dates:
            print(f"Earliest date: {min(valid_dates)}")
            print(f"Latest date:   {max(valid_dates)}")
        else:
            print("No valid dates found.")

    except Exception as error:
        print(f"Local dataset check failed: {error}")
        return

    print("\n" + "=" * 60)
    print("DATASET UPDATE CHECK COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()