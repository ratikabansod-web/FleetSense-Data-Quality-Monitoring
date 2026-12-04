from pathlib import Path
import duckdb


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = PROJECT_ROOT / "data/raw/yellow_tripdata_2026-09.parquet"
PROCESSED_DIR = PROJECT_ROOT / "data/processed"
QUARANTINE_DIR = PROJECT_ROOT / "data/quarantine"

PROCESSED_FILE = PROCESSED_DIR / "validated_trips.parquet"
QUARANTINE_FILE = QUARANTINE_DIR / "quarantined_trips.parquet"
OUT_OF_PERIOD_FILE = QUARANTINE_DIR / "out_of_period_trips.parquet"


def validate_data():
    """Validate taxi trip records and separate quality categories."""

    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {RAW_FILE}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()

    source = f"read_parquet('{RAW_FILE}')"

    print("Starting FleetSense data validation...")

    # 1. Check required columns.
    columns = con.execute(
        f"DESCRIBE SELECT * FROM {source}"
    ).fetchdf()["column_name"].tolist()

    required_columns = [
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "trip_distance",
        "passenger_count",
        "fare_amount",
        "total_amount",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in columns
    ]

    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    # 2. Identify records outside the September reporting period.
    out_of_period_query = f"""
        SELECT *
        FROM {source}
        WHERE tpep_pickup_datetime < TIMESTAMP '2026-09-01'
           OR tpep_pickup_datetime >= TIMESTAMP '2026-10-01'
    """

    con.execute(f"""
        COPY ({out_of_period_query})
        TO '{OUT_OF_PERIOD_FILE}' (FORMAT PARQUET)
    """)

    # 3. Build quality flags for September records.
    base_query = f"""
        WITH september_trips AS (
            SELECT *,
                DATE_DIFF(
                    'second',
                    tpep_pickup_datetime,
                    tpep_dropoff_datetime
                ) / 60.0 AS duration_minutes
            FROM {source}
            WHERE tpep_pickup_datetime >= TIMESTAMP '2026-09-01'
              AND tpep_pickup_datetime < TIMESTAMP '2026-10-01'
        ),
        flagged_trips AS (
            SELECT *,
                CASE
                    WHEN tpep_dropoff_datetime < tpep_pickup_datetime
                    THEN TRUE ELSE FALSE
                END AS invalid_timestamp,

                CASE
                    WHEN duration_minutes > 1440
                    THEN TRUE ELSE FALSE
                END AS excessive_duration,

                CASE
                    WHEN passenger_count IS NULL
                    THEN TRUE ELSE FALSE
                END AS missing_passenger_count,

                CASE
                    WHEN trip_distance <= 0
                    THEN TRUE ELSE FALSE
                END AS invalid_distance,

                CASE
                    WHEN fare_amount < 0 OR total_amount < 0
                    THEN TRUE ELSE FALSE
                END AS negative_amount,

                CASE
                    WHEN duration_minutes < 1 OR duration_minutes > 120
                    THEN TRUE ELSE FALSE
                END AS unusual_duration

            FROM september_trips
        )
        SELECT *
        FROM flagged_trips
    """

    # 4. Quarantine records with hard validation failures.
    quarantine_query = f"""
        SELECT *,
            'INVALID_TIMESTAMP_OR_DURATION' AS quarantine_reason
        FROM ({base_query})
        WHERE invalid_timestamp OR excessive_duration
    """

    con.execute(f"""
        COPY ({quarantine_query})
        TO '{QUARANTINE_FILE}' (FORMAT PARQUET)
    """)

    # 5. Keep other September records and their quality flags.
    valid_query = f"""
        SELECT *
        FROM ({base_query})
        WHERE NOT invalid_timestamp
          AND NOT excessive_duration
    """

    con.execute(f"""
        COPY ({valid_query})
        TO '{PROCESSED_FILE}' (FORMAT PARQUET)
    """)

    # 6. Print processing summary.
    total = con.execute(
        f"SELECT COUNT(*) FROM {source}"
    ).fetchone()[0]

    september_total = con.execute(
        f"SELECT COUNT(*) FROM ({base_query})"
    ).fetchone()[0]

    valid_total = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{PROCESSED_FILE}')"
    ).fetchone()[0]

    quarantine_total = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{QUARANTINE_FILE}')"
    ).fetchone()[0]

    out_of_period_total = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{OUT_OF_PERIOD_FILE}')"
    ).fetchone()[0]

    print("\nFleetSense validation completed!")
    print(f"Total source records: {total:,}")
    print(f"September records: {september_total:,}")
    print(f"Validated records: {valid_total:,}")
    print(f"Quarantined records: {quarantine_total:,}")
    print(f"Out-of-period records: {out_of_period_total:,}")

    con.close()


if __name__ == "__main__":
    validate_data()
