from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "validated_trips.parquet"
)

QUARANTINE_FILE = (
    PROJECT_ROOT
    / "data"
    / "quarantine"
    / "quarantined_trips.parquet"
)

st.set_page_config(
    page_title="FleetSense | Data Quality Monitor",
    page_icon="🚕",
    layout="wide",
)


# --------------------------------------------------
# Database connection and cached queries
# --------------------------------------------------

@st.cache_data(ttl=600)
def run_query(query):
    con = duckdb.connect()
    result = con.execute(query).df()
    con.close()
    return result


def get_data_path(path):
    return str(path).replace("\\", "/")


# --------------------------------------------------
# Check data availability
# --------------------------------------------------

if not DATA_FILE.exists():
    st.error("Validated dataset not found. Run the validation pipeline first.")
    st.stop()

DATA = get_data_path(DATA_FILE)
QUARANTINE = get_data_path(QUARANTINE_FILE)


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

st.sidebar.title("🚕 FleetSense")
st.sidebar.caption("Data Quality Monitoring & Analytics")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Data Quality",
        "Trip Analytics",
        "Fare Analysis",
        "Data Explorer",
    ],
)

st.sidebar.divider()
st.sidebar.caption("Dataset: NYC Yellow Taxi")
st.sidebar.caption("Reporting period: September 2026")
st.sidebar.caption("Storage: Parquet | Engine: DuckDB")


# --------------------------------------------------
# Header
# --------------------------------------------------

st.title("🚕 FleetSense")
st.subheader("Taxi Trip Data Quality & Analytics Platform")

st.caption(
    "Monitor data quality, explore taxi trip patterns, "
    "and analyze fare and transportation trends."
)


# --------------------------------------------------
# Overview metrics
# --------------------------------------------------

@st.cache_data(ttl=600)
def get_overview():
    query = f"""
        SELECT
            COUNT(*) AS total_trips,
            ROUND(AVG(total_amount), 2) AS average_fare,
            ROUND(AVG(trip_distance), 2) AS average_distance,
            ROUND(AVG(duration_minutes), 2) AS average_duration,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM read_parquet('{DATA}')
    """
    return run_query(query)


@st.cache_data(ttl=600)
def get_quality_metrics():
    query = f"""
        SELECT
            COUNT(*) AS total_records,

            COUNT(*) FILTER (
                WHERE passenger_count IS NULL
            ) AS missing_passenger,

            COUNT(*) FILTER (
                WHERE request_source IS NULL
            ) AS missing_request_source,

            COUNT(*) FILTER (
                WHERE trip_distance <= 0
            ) AS invalid_distance,

            COUNT(*) FILTER (
                WHERE fare_amount < 0 OR total_amount < 0
            ) AS negative_amount,

            COUNT(*) FILTER (
                WHERE unusual_duration
            ) AS unusual_duration,

            COUNT(*) FILTER (
                WHERE duration_minutes < 1
            ) AS under_one_minute,

            COUNT(*) FILTER (
                WHERE duration_minutes > 120
            ) AS over_two_hours

        FROM read_parquet('{DATA}')
    """
    return run_query(query)


overview = get_overview()
quality = get_quality_metrics()

m = overview.iloc[0]
q = quality.iloc[0]


if page == "Overview":

    st.header("Business Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Trips", f"{int(m.total_trips):,}")
    col2.metric("Average Fare", f"${m.average_fare:,.2f}")
    col3.metric("Average Distance", f"{m.average_distance:,.2f} miles")
    col4.metric("Average Duration", f"{m.average_duration:,.1f} min")

    col1, col2 = st.columns(2)

    col1.metric("Total Fare Amount", f"${m.total_revenue:,.2f}")
    col2.metric(
        "Records with Quality Warnings",
        f"{int(
            q.missing_passenger
            + q.invalid_distance
            + q.negative_amount
            + q.unusual_duration
        ):,}",
    )

    st.divider()

    daily = run_query(f"""
        SELECT
            CAST(tpep_pickup_datetime AS DATE) AS trip_date,
            COUNT(*) AS total_trips
        FROM read_parquet('{DATA}')
        GROUP BY trip_date
        ORDER BY trip_date
    """)

    st.subheader("Daily Trip Volume")

    fig = px.line(
        daily,
        x="trip_date",
        y="total_trips",
        markers=True,
        title="Number of Trips per Day",
        labels={
            "trip_date": "Date",
            "total_trips": "Number of Trips",
        },
    )

    st.plotly_chart(fig, use_container_width=True)

    st.info(
        "The overview displays business KPIs calculated from "
        "the validated September dataset."
    )


# --------------------------------------------------
# Data Quality page
# --------------------------------------------------

elif page == "Data Quality":

    st.header("Data Quality Monitoring")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Validated Records", f"{int(q.total_records):,}")
    col2.metric("Missing Passenger Count", f"{int(q.missing_passenger):,}")
    col3.metric("Missing Request Source", f"{int(q.missing_request_source):,}")

    col1, col2, col3 = st.columns(3)

    col1.metric("Invalid Distance", f"{int(q.invalid_distance):,}")
    col2.metric("Negative Amount", f"{int(q.negative_amount):,}")
    col3.metric("Unusual Duration", f"{int(q.unusual_duration):,}")

    st.divider()

    st.subheader("Data Quality Issue Distribution")

    quality_data = pd.DataFrame({
        "Issue": [
            "Missing Passenger Count",
            "Missing Request Source",
            "Invalid Distance",
            "Negative Amount",
            "Unusual Duration",
        ],
        "Records": [
            int(q.missing_passenger),
            int(q.missing_request_source),
            int(q.invalid_distance),
            int(q.negative_amount),
            int(q.unusual_duration),
        ],
    })

    fig = px.bar(
        quality_data,
        x="Issue",
        y="Records",
        color="Issue",
        title="Records with Quality Issues",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Issue counts can overlap. A single trip may have multiple "
        "quality issues, so these counts should not be added together "
        "to calculate unique affected records."
    )

    st.subheader("Duration Warning Analysis")

    c1, c2 = st.columns(2)
    c1.metric("Trips Under 1 Minute", f"{int(q.under_one_minute):,}")
    c2.metric("Trips Over 2 Hours", f"{int(q.over_two_hours):,}")

    if QUARANTINE_FILE.exists():
        quarantine_summary = run_query(f"""
            SELECT
                COUNT(*) AS quarantined_records,
                COUNT(*) FILTER (WHERE invalid_timestamp)
                    AS invalid_timestamps,
                COUNT(*) FILTER (WHERE excessive_duration)
                    AS excessive_durations
            FROM read_parquet('{QUARANTINE}')
        """)

        st.subheader("Quarantine Summary")
        st.dataframe(quarantine_summary, use_container_width=True)


# --------------------------------------------------
# Trip Analytics page
# --------------------------------------------------

elif page == "Trip Analytics":

    st.header("Trip Analytics")

    daily = run_query(f"""
        SELECT
            CAST(tpep_pickup_datetime AS DATE) AS trip_date,
            COUNT(*) AS total_trips,
            ROUND(AVG(duration_minutes), 2) AS average_duration
        FROM read_parquet('{DATA}')
        GROUP BY trip_date
        ORDER BY trip_date
    """)

    fig = px.bar(
        daily,
        x="trip_date",
        y="total_trips",
        title="Daily Trip Volume",
        labels={
            "trip_date": "Date",
            "total_trips": "Trips",
        },
    )

    st.plotly_chart(fig, use_container_width=True)

    hourly = run_query(f"""
        SELECT
            EXTRACT(HOUR FROM tpep_pickup_datetime) AS pickup_hour,
            COUNT(*) AS total_trips
        FROM read_parquet('{DATA}')
        GROUP BY pickup_hour
        ORDER BY pickup_hour
    """)

    fig = px.line(
        hourly,
        x="pickup_hour",
        y="total_trips",
        markers=True,
        title="Trips by Hour of Day",
        labels={
            "pickup_hour": "Pickup Hour",
            "total_trips": "Trips",
        },
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Daily Analytics Data")
    st.dataframe(daily, use_container_width=True)


# --------------------------------------------------
# Fare Analysis page
# --------------------------------------------------

elif page == "Fare Analysis":

    st.header("Fare Analysis")

    fare_data = run_query(f"""
        SELECT
            CASE
                WHEN total_amount < 0 THEN 'Negative'
                WHEN total_amount < 10 THEN '$0 - $10'
                WHEN total_amount < 20 THEN '$10 - $20'
                WHEN total_amount < 40 THEN '$20 - $40'
                WHEN total_amount < 60 THEN '$40 - $60'
                WHEN total_amount < 100 THEN '$60 - $100'
                ELSE '$100+'
            END AS fare_range,
            COUNT(*) AS trip_count
        FROM read_parquet('{DATA}')
        GROUP BY fare_range
        ORDER BY
            CASE fare_range
                WHEN 'Negative' THEN 0
                WHEN '$0 - $10' THEN 1
                WHEN '$10 - $20' THEN 2
                WHEN '$20 - $40' THEN 3
                WHEN '$40 - $60' THEN 4
                WHEN '$60 - $100' THEN 5
                ELSE 6
            END
    """)

    fig = px.bar(
        fare_data,
        x="fare_range",
        y="trip_count",
        title="Trip Distribution by Total Fare",
        labels={
            "fare_range": "Fare Range (USD)",
            "trip_count": "Number of Trips",
        },
    )

    st.plotly_chart(fig, use_container_width=True)

    payment_data = run_query(f"""
        SELECT
            payment_type,
            COUNT(*) AS total_trips
        FROM read_parquet('{DATA}')
        GROUP BY payment_type
        ORDER BY payment_type
    """)

    fig = px.pie(
        payment_data,
        names="payment_type",
        values="total_trips",
        title="Trips by Payment Type",
        hole=0.4,
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Fare Distribution Data")
    st.dataframe(fare_data, use_container_width=True)


# --------------------------------------------------
# Data Explorer page
# --------------------------------------------------

elif page == "Data Explorer":

    st.header("Data Explorer")

    passenger_filter = st.selectbox(
        "Passenger Count",
        ["All", "1", "2", "3", "4", "5", "6", "Missing"],
    )

    if passenger_filter == "All":
        condition = "TRUE"
    elif passenger_filter == "Missing":
        condition = "passenger_count IS NULL"
    else:
        condition = f"passenger_count = {int(passenger_filter)}"

    records = run_query(f"""
        SELECT
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            passenger_count,
            trip_distance,
            fare_amount,
            tip_amount,
            total_amount,
            duration_minutes,
            unusual_duration,
            invalid_distance,
            negative_amount
        FROM read_parquet('{DATA}')
        WHERE {condition}
        ORDER BY tpep_pickup_datetime DESC
        LIMIT 1000
    """)

    st.write(f"Showing {len(records):,} records (maximum 1,000).")

    st.dataframe(
        records,
        use_container_width=True,
        height=450,
    )

    csv = records.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download displayed records as CSV",
        data=csv,
        file_name="fleetsense_records.csv",
        mime="text/csv",
    )


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()
st.caption(
    "FleetSense | Built with Python, DuckDB, Pandas, "
    "PyArrow, Streamlit and Plotly"
)
