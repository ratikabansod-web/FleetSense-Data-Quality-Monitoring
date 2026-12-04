from pathlib import Path
import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "yellow_tripdata_2026-09.parquet"
)


def load_raw_data():
    """Load the source Parquet dataset and return its table."""

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw dataset not found: {RAW_FILE}"
        )

    print("Starting FleetSense data ingestion...")

    table = pq.read_table(RAW_FILE)

    print("\nIngestion completed successfully!")
    print(f"Source file: {RAW_FILE.name}")
    print(f"Total records: {table.num_rows:,}")
    print(f"Total columns: {table.num_columns}")

    return table


if __name__ == "__main__":
    load_raw_data()
