from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[2]

VALIDATED_FILE = PROJECT_ROOT / "data" / "processed" / "validated_trips.parquet"
QUARANTINE_FILE = PROJECT_ROOT / "data" / "quarantine" / "quarantined_trips.parquet"
OUT_OF_PERIOD_FILE = PROJECT_ROOT / "data" / "quarantine" / "out_of_period_trips.parquet"
OUTPUT_DIR = PROJECT_ROOT / "data" / "powerbi"


def export_query(query, filename):
    output_file = OUTPUT_DIR / filename
    duckdb.sql(query).df().to_csv(output_file, index=False)
    print(f"Created: {output_file.name}")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not VALIDATED_FILE.exists():
        raise FileNotFoundError(f"Validated file not found: {VALIDATED_FILE}")

    print("Starting FleetSense Power BI export...")
    # 1. Daily trip summary
    daily_query = f"""
        SELECT
            CAST(tpep_pickup_datetime AS DATE) AS trip_date,
            COUNT(*) AS total_trips,
            ROUND(SUM(total_amount), 2) AS total_trip_amount,
            ROUND(AVG(fare_amount), 2) AS average_fare,
            ROUND(AVG(trip_distance), 2) AS average_distance
        FROM read_parquet('{VALIDATED_FILE}')
        GROUP BY trip_date
        ORDER BY trip_date
    """
    export_query(daily_query, "daily_trip_summary.csv")

    # 2. Hourly trip summary
    hourly_query = f"""
        SELECT
            EXTRACT(HOUR FROM tpep_pickup_datetime) AS pickup_hour,
            COUNT(*) AS total_trips
        FROM read_parquet('{VALIDATED_FILE}')
        GROUP BY pickup_hour
        ORDER BY pickup_hour
    """
    export_query(hourly_query, "hourly_trip_summary.csv")

    # 3. Payment type summary
    payment_query = f"""
        SELECT
            payment_type,
            COUNT(*) AS total_trips,
            ROUND(SUM(total_amount), 2) AS total_trip_amount
        FROM read_parquet('{VALIDATED_FILE}')
        GROUP BY payment_type
        ORDER BY payment_type
    """
    export_query(payment_query, "payment_summary.csv")
    # 4. Fare distribution
    fare_query = f"""
        SELECT
            CASE
                WHEN fare_amount < 50 THEN 'Below 50'
                WHEN fare_amount < 100 THEN '50-100'
                WHEN fare_amount < 200 THEN '100-200'
                WHEN fare_amount < 500 THEN '200-500'
                ELSE '500 and above'
            END AS fare_range,
            COUNT(*) AS total_trips
        FROM read_parquet('{VALIDATED_FILE}')
        GROUP BY fare_range
        ORDER BY
            CASE fare_range
                WHEN 'Below 50' THEN 1
                WHEN '50-100' THEN 2
                WHEN '100-200' THEN 3
                WHEN '200-500' THEN 4
                ELSE 5
            END
    """
    export_query(fare_query, "fare_distribution.csv")

    # 5. Data quality summary
    quality_query = f"""
        SELECT
            'Missing passenger count' AS issue,
            COUNT(*) AS affected_records
        FROM read_parquet('{VALIDATED_FILE}')
        WHERE missing_passenger_count

        UNION ALL

        SELECT
            'Invalid distance',
            COUNT(*)
        FROM read_parquet('{VALIDATED_FILE}')
        WHERE invalid_distance

        UNION ALL

        SELECT
            'Negative amount',
            COUNT(*)
        FROM read_parquet('{VALIDATED_FILE}')
        WHERE negative_amount

        UNION ALL

        SELECT
            'Unusual duration',
            COUNT(*)
        FROM read_parquet('{VALIDATED_FILE}')
        WHERE unusual_duration
    """
    export_query(quality_query, "quality_summary.csv")
    # 6. Quarantine summary
    quarantine_count = 0
    out_of_period_count = 0

    if QUARANTINE_FILE.exists():
        quarantine_count = duckdb.sql(
            f"SELECT COUNT(*) FROM read_parquet('{QUARANTINE_FILE}')"
        ).fetchall()[0][0]

    if OUT_OF_PERIOD_FILE.exists():
        out_of_period_count = duckdb.sql(
            f"SELECT COUNT(*) FROM read_parquet('{OUT_OF_PERIOD_FILE}')"
        ).fetchall()[0][0]

    quarantine_query = f"""
        SELECT 'Quarantined records' AS category, {quarantine_count} AS total_records
        UNION ALL
        SELECT 'Out-of-period records', {out_of_period_count}
    """
    export_query(quarantine_query, "quarantine_summary.csv")

    print("\nPower BI export completed successfully!")
    print(f"Output folder: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
