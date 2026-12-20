
from pathlib import Path
import pandas as pd

DATA_PATH = Path("data/raw/huggingface")


def main():

    files = list(DATA_PATH.rglob("*.parquet"))

    if not files:
        print("No Parquet datasets found!")
        return

    print(f"Found {len(files)} Parquet files")

    for file in files[:3]:

        print("\n" + "=" * 50)
        print("FILE:", file.name)

        df = pd.read_parquet(file)

        print("\nDataset shape:")
        print(df.shape)

        print("\nColumns:")
        print(df.columns.tolist())

        print("\nFirst five records:")
        print(df.head())

        print("\nMissing values:")
        print(df.isnull().sum())

        print("\nData types:")
        print(df.dtypes)


if __name__ == "__main__":
    main()
    